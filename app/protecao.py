"""Proteções da API e do atendimento que não dependem do texto da mensagem.

- LimitadorDeTaxa: no máximo N mensagens por minuto por cliente (TORK_LIMITE_POR_MINUTO; 0 desliga).
  Evita que um robô ou um clique repetido derrube o Ollama ou encha o banco.
- token_valido: compara o cabeçalho Authorization com TORK_API_TOKEN, em tempo constante.
  Protege os endpoints internos (/metricas e /faqs) quando a API for exposta fora da máquina.
- ContadorDeFalhas (G21): duas respostas sem sucesso seguidas na mesma conversa fazem o Tork
  oferecer um atendente, em vez de deixar o cliente insistindo.

Tudo fica em memória, com trava para acesso concorrente e limite de tamanho (como app/memoria.py).
"""

import hmac
import threading
import time
from collections import OrderedDict, deque
from collections.abc import Callable

from app import config

MAX_CHAVES = 5000          # clientes/conversas acompanhados ao mesmo tempo (os mais antigos saem)
JANELA_SEGUNDOS = 60.0
FALHAS_PARA_OFERECER_ATENDENTE = 2  # G21
ORIGENS_DE_FALHA = {"fallback"}
ORIGENS_DE_SUCESSO = {"banco", "catalogo", "loja", "agente", "sugestao", "fluxo", "saudacao"}
OFERTA_ATENDENTE = ("Parece que não estou conseguindo te ajudar com isso. "
                    "Quer falar com um atendente da loja? É só responder \"quero falar com um atendente\".")
OPCAO_ATENDENTE = "Falar com um atendente"


def limite_por_minuto() -> int:
    try:
        return max(0, int(config.texto("TORK_LIMITE_POR_MINUTO")))
    except ValueError:
        return int(config.VARIAVEIS["TORK_LIMITE_POR_MINUTO"].padrao)


class LimitadorDeTaxa:
    """Janela deslizante de 60 s por chave (IP do cliente)."""

    def __init__(self, relogio: Callable[[], float] = time.monotonic):
        self._relogio = relogio
        self._chamadas: OrderedDict[str, deque[float]] = OrderedDict()
        self._trava = threading.Lock()

    def permitir(self, chave: str) -> bool:
        limite = limite_por_minuto()
        if limite == 0:
            return True
        agora = self._relogio()
        with self._trava:
            fila = self._chamadas.setdefault(chave, deque())
            while fila and agora - fila[0] >= JANELA_SEGUNDOS:
                fila.popleft()
            self._chamadas.move_to_end(chave)
            while len(self._chamadas) > MAX_CHAVES:
                self._chamadas.popitem(last=False)
            if len(fila) >= limite:
                return False
            fila.append(agora)
            return True

    def limpar(self) -> None:
        with self._trava:
            self._chamadas.clear()


def token_valido(cabecalho_authorization: str | None) -> bool:
    """True se não há token configurado (uso local) ou se o cabeçalho traz `Bearer <token>` correto."""
    esperado = config.texto("TORK_API_TOKEN").strip()
    if not esperado:
        return True
    recebido = (cabecalho_authorization or "").removeprefix("Bearer ").strip()
    return hmac.compare_digest(recebido.encode(), esperado.encode())


class ContadorDeFalhas:
    """G21: conta respostas sem sucesso seguidas por conversa."""

    def __init__(self):
        self._falhas: OrderedDict[str, int] = OrderedDict()
        self._trava = threading.Lock()

    def registrar(self, conversa_id: str | None, origem: str) -> bool:
        """Registra a origem da resposta; devolve True quando é hora de oferecer um atendente."""
        if not conversa_id:
            return False
        with self._trava:
            if origem in ORIGENS_DE_SUCESSO:
                self._falhas.pop(conversa_id, None)
                return False
            if origem not in ORIGENS_DE_FALHA:
                return False
            n = self._falhas.get(conversa_id, 0) + 1
            self._falhas[conversa_id] = n
            self._falhas.move_to_end(conversa_id)
            while len(self._falhas) > MAX_CHAVES:
                self._falhas.popitem(last=False)
            if n >= FALHAS_PARA_OFERECER_ATENDENTE:
                self._falhas.pop(conversa_id, None)  # oferece uma vez e recomeça a contagem
                return True
            return False

    def esquecer(self, conversa_id: str) -> None:
        with self._trava:
            self._falhas.pop(conversa_id, None)
