"""F-RESERVA: reserva de produto para retirada na loja (entrega SCTEC — docs/0022).

O fluxo segue o desafio do projeto avaliativo, passo a passo:

    mensagem do cliente
      -> LLM (Ollama, modelo pequeno e livre: qwen2.5:1.5b) descobre QUAL horário foi pedido
      -> ferramenta simulada ver_horarios_livres() devolve a lista de horários
      -> validação: o horário está na lista? se não, avisa e mostra os livres
      -> resumo + confirmação da EQUIPE: "Confirmar agendamento? (S/N)"
      -> só com "S" grava uma linha em agendamentos.txt
      -> controle de execução: no máximo 3 tentativas do cliente

Tudo o que fala com o mundo de fora (o LLM, o teclado, a tela e o arquivo) entra por parâmetro.
Assim os testes trocam essas peças por versões falsas e o fluxo é testado sem Ollama.
"""

import logging
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from app import config
from app.busca import normalizar
from app.guardrails import mascarar_dados_pessoais

log = logging.getLogger("reserva")

# ---------------------------------------------------------------------------------------------
# 1. Constantes do fluxo
# ---------------------------------------------------------------------------------------------
MAX_TENTATIVAS = 3  # RQ05: o cliente tem no máximo 3 tentativas para informar um horário válido
HORARIOS_FIXOS = ["08h", "10h", "14h", "16h"]  # lista fixa da ferramenta simulada (RQ02)

# Palavras que indicam pedido de reserva/agendamento ("quero reservar...", "agendar a retirada...").
PEDIDO_RESERVA = re.compile(
    r"\b(reserv\w*|agend\w*|marcar (um |uma |o |a )?(horario|retirada|reserva)"
    r"|(retirar|buscar|pegar) (na|em) loja|horario (para|pra) (retirar|retirada|buscar))\b")

# Respostas aceitas da equipe na confirmação (RQ04).
SIM = {"s", "sim"}
NAO = {"n", "nao", "não"}

# Instrução enviada ao LLM: ele deve devolver SÓ o horário, sem frase nenhuma.
INSTRUCAO_EXTRACAO = (
    "Você extrai horários de mensagens de clientes de uma loja de ferramentas.\n"
    "Responda SOMENTE com o horário pedido no formato HHh, com dois dígitos (exemplos: 08h, 14h, 16h).\n"
    "Converta: '2 da tarde' = 14h; '10 da manhã' = 10h; 'meio-dia' = 12h; '14:00' = 14h; '8h30' = 08h.\n"
    "Se a mensagem não citar nenhum horário, responda exatamente: NENHUM.\n"
    "Não escreva explicações, frases ou pontuação."
)

# Palavras que podem indicar um horário escrito por extenso (usadas para detectar alucinação do LLM).
PALAVRAS_DE_HORARIO = re.compile(
    r"\d|meio[ -]?dia|manha|tarde|noite|duas|tres|quatro|cinco|seis|sete|oito|nove|dez|onze|doze")


# ---------------------------------------------------------------------------------------------
# 2. Ferramenta simulada (RQ02)
# ---------------------------------------------------------------------------------------------
def ver_horarios_livres() -> list[str]:
    """Ferramenta simulada: devolve os horários livres para retirada na loja.

    Num sistema real, consultaria a agenda da loja. Aqui é uma lista fixa, como pede o desafio.
    Devolve uma cópia para que ninguém altere a lista original sem querer.
    """
    return list(HORARIOS_FIXOS)


# ---------------------------------------------------------------------------------------------
# 3. Entender o pedido
# ---------------------------------------------------------------------------------------------
def eh_pedido_de_reserva(mensagem: str) -> bool:
    """True quando a mensagem pede reserva ou agendamento de retirada."""
    return bool(PEDIDO_RESERVA.search(normalizar(mensagem)))


NUMEROS_POR_EXTENSO = {
    "uma": 1, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7, "oito": 8,
    "nove": 9, "dez": 10, "onze": 11, "doze": 12,
}


def normalizar_horario(texto: str | None) -> str | None:
    """Converte qualquer jeito de escrever uma hora para o formato da lista ("14h").

    Aceita "14h", "14 h", "14:00", "14h30", "às 8", "2 da tarde", "duas da tarde", "meio-dia".
    Devolve None se não houver horário ou se a hora for impossível (ex.: 27h).
    Minutos são descartados: a agenda da loja trabalha com horas cheias.
    """
    if not texto:
        return None
    t = normalizar(texto.replace(":", "h"))  # "14:00" -> "14h00" (normalizar remove pontuação)
    if re.search(r"\bmeio ?dia\b", t):
        return "12h"
    # número seguido de h, hmm, "hora(s)" ou de período ("2 da tarde"); ou "as 8" / "às 8"
    achado = re.search(r"\b(\d{1,2})\s*(?:h\b|h\d{2}\b|horas?\b|(?=\s+da\s+(manha|tarde|noite)))", t) \
        or re.search(r"\bas (\d{1,2})\b", t) \
        or re.fullmatch(r"\s*(\d{1,2})\s*", t)
    if achado:
        hora = int(achado.group(1))
    else:
        por_extenso = re.search(r"\b(" + "|".join(NUMEROS_POR_EXTENSO) + r")\s+(?:horas?\s+)?da\s+(manha|tarde|noite)\b", t)
        if not por_extenso:
            return None
        hora = NUMEROS_POR_EXTENSO[por_extenso.group(1)]
    if re.search(r"\bda (tarde|noite)\b", t) and hora < 12:
        hora += 12  # "2 da tarde" -> 14h
    if not 0 <= hora <= 23:
        return None
    return f"{hora:02d}h"


def _chamar_ollama(mensagem: str) -> str | None:
    """Pergunta ao Ollama qual é o horário. Devolve o texto cru do modelo, ou None se falhar.

    Usa o modelo de extração (OLLAMA_MODELO_EXTRACAO, padrão qwen2.5:1.5b, licença Apache 2.0),
    temperatura 0 (sempre a mesma resposta) e limite de tempo. Qualquer erro vira None.
    """
    try:
        import ollama

        cliente = ollama.Client(host=config.texto("OLLAMA_HOST") or None,
                                timeout=config.segundos("OLLAMA_TIMEOUT"))
        r = cliente.chat(model=config.texto("OLLAMA_MODELO_EXTRACAO"),
                         messages=[{"role": "system", "content": INSTRUCAO_EXTRACAO},
                                   {"role": "user", "content": mensagem}],
                         options={"temperature": 0, "num_predict": 8},
                         keep_alive=config.texto("OLLAMA_KEEP_ALIVE"))
        return r["message"]["content"].strip() or None
    except Exception as erro:  # noqa: BLE001 - Ollama fora do ar, modelo não baixado, timeout...
        log.info("Extração de horário pelo LLM falhou: %s", type(erro).__name__)  # o terminal já mostra "IA indisponível"
        return None


@dataclass
class Extracao:
    horario: str | None   # "14h" ou None
    fonte: str            # "llm" | "regra" (LLM indisponível) | "nenhum"


def extrair_horario(mensagem: str, chamar_llm: Callable[[str], str | None] = _chamar_ollama) -> Extracao:
    """RQ01: usa o LLM para descobrir o horário pedido.

    1. Pergunta ao LLM e normaliza a resposta ("14:00" -> "14h").
    2. Proteção contra alucinação: se a mensagem não tem nenhum número nem palavra de horário,
       ignoramos o horário que o LLM "inventou".
    3. Se o LLM estiver fora do ar, uma regra simples tenta achar o horário, para o atendimento
       não parar. A fonte fica registrada ("regra") e aparece no terminal.
    """
    texto_llm = chamar_llm(mensagem)
    if texto_llm is not None:
        if "NENHUM" in texto_llm.upper() or not PALAVRAS_DE_HORARIO.search(normalizar(mensagem)):
            return Extracao(None, "llm")
        return Extracao(normalizar_horario(texto_llm), "llm")
    horario = normalizar_horario(mensagem)
    return Extracao(horario, "regra" if horario else "nenhum")


# ---------------------------------------------------------------------------------------------
# 4. Validar (RQ03)
# ---------------------------------------------------------------------------------------------
def horario_livre(horario: str | None, livres: list[str]) -> bool:
    """True se o horário pedido está na lista de livres devolvida pela ferramenta."""
    return horario is not None and horario in livres


# ---------------------------------------------------------------------------------------------
# 5. Resumo e gravação
# ---------------------------------------------------------------------------------------------
def montar_resumo(horario: str, pedido: str, agora: datetime) -> str:
    """Texto mostrado à equipe antes da confirmação. Dados pessoais já chegam mascarados."""
    return (f"Retirada na loja às {horario}\n"
            f"  Pedido do cliente: \"{pedido}\"\n"
            f"  Registrado em: {agora:%d/%m/%Y %H:%M}")


def arquivo_agendamentos() -> Path:
    return config.caminho("TORK_ARQUIVO_AGENDAMENTOS")


def salvar_agendamento(horario: str, pedido: str, agora: datetime, arquivo: Path | None = None) -> Path:
    """Acrescenta uma linha em agendamentos.txt (cria o arquivo se não existir).

    Formato: data e hora do registro | horário da retirada | pedido do cliente (mascarado).
    """
    destino = arquivo or arquivo_agendamentos()
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("a", encoding="utf-8") as f:
        f.write(f"{agora:%Y-%m-%d %H:%M} | retirada {horario} | {pedido}\n")
    return destino


# ---------------------------------------------------------------------------------------------
# 6. O fluxo completo no terminal
# ---------------------------------------------------------------------------------------------
TEXTO = {
    "inicio": "Vou te ajudar com a reserva para retirada na loja.",
    "sem_horario": "Não consegui identificar o horário. Os horários livres para retirada são: {livres}.",
    "ocupado": "O horário {horario} não está disponível. Os horários livres para retirada são: {livres}.",
    "nova_tentativa": "Qual horário você prefere? (tentativa {n} de {total})",
    "esgotado": ("Não consegui encontrar um horário válido depois de {total} tentativas. "
                 "Desculpe o transtorno! Você pode tentar de novo mais tarde ou falar com um atendente."),
    "livre": "Ótimo, o horário {horario} está livre! Vou pedir a confirmação da equipe.",
    "confirmado": "Reserva confirmada para as {horario}. Te esperamos na loja!",
    "cancelado": "A equipe não confirmou a reserva, então nada foi salvo. Quer tentar outro horário? É só pedir.",
    "resposta_invalida": "Responda apenas S (sim) ou N (não).",
}
PERGUNTA_EQUIPE = "Confirmar agendamento? (S/N) "


@dataclass
class ResultadoReserva:
    status: str                 # "salvo" | "cancelado" | "esgotado"
    horario: str | None = None
    tentativas: int = 0
    arquivo: Path | None = None


class AtendimentoReserva:
    """Executa o F-RESERVA de ponta a ponta.

    ler_cliente / ler_equipe: funções que leem uma linha (no terminal, `input`).
    mostrar: função que escreve na tela (no terminal, `print`).
    chamar_llm, ferramenta, agora, arquivo: substituíveis nos testes.
    """

    def __init__(self, ler_cliente: Callable[[str], str] = input, ler_equipe: Callable[[str], str] = input,
                 mostrar: Callable[[str], None] = print,
                 chamar_llm: Callable[[str], str | None] = _chamar_ollama,
                 ferramenta: Callable[[], list[str]] = ver_horarios_livres,
                 agora: Callable[[], datetime] = datetime.now, arquivo: Path | None = None):
        self.ler_cliente, self.ler_equipe, self.mostrar = ler_cliente, ler_equipe, mostrar
        self.chamar_llm, self.ferramenta, self.agora, self.arquivo = chamar_llm, ferramenta, agora, arquivo

    def executar(self, primeira_mensagem: str) -> ResultadoReserva:
        self.mostrar(f"Agente [📅 reserva]: {TEXTO['inicio']}")
        mensagem = primeira_mensagem
        # O pedido original ("reservar a furadeira...") vai para o resumo e o arquivo, mesmo que o
        # horário só seja acertado numa tentativa seguinte ("então às 14h").
        pedido_original, _ = mascarar_dados_pessoais(" ".join(primeira_mensagem.split()))

        # --- Controle de execução: até 3 tentativas para chegar a um horário livre (RQ05) ---
        for tentativa in range(1, MAX_TENTATIVAS + 1):
            pedido, _ = mascarar_dados_pessoais(" ".join(mensagem.split()))  # G02: CPF, telefone... mascarados
            extracao = extrair_horario(pedido, self.chamar_llm)              # RQ01: LLM descobre o horário
            livres = self.ferramenta()                                       # RQ02: consulta a ferramenta
            fonte = "IA" if extracao.fonte == "llm" else "regra (IA indisponível)"
            self.mostrar(f"  (horário entendido: {extracao.horario or 'nenhum'} · fonte: {fonte})")

            if horario_livre(extracao.horario, livres):                      # RQ03: valida na lista
                self.mostrar(f"Agente [📅 reserva]: {TEXTO['livre'].format(horario=extracao.horario)}")
                return self._confirmar_com_equipe(extracao.horario, pedido_original or pedido, tentativa)

            # Horário inexistente ou ocupado: avisa e mostra os livres
            chave = "sem_horario" if extracao.horario is None else "ocupado"
            self.mostrar("Agente [📅 reserva]: " + TEXTO[chave].format(horario=extracao.horario,
                                                                        livres=", ".join(livres)))
            if tentativa == MAX_TENTATIVAS:
                break
            mensagem = self._ler_cliente_seguro(TEXTO["nova_tentativa"].format(n=tentativa + 1,
                                                                                 total=MAX_TENTATIVAS))

        # Esgotou as tentativas: encerra com mensagem educada
        self.mostrar(f"Agente [📅 reserva]: {TEXTO['esgotado'].format(total=MAX_TENTATIVAS)}")
        return ResultadoReserva("esgotado", tentativas=MAX_TENTATIVAS)

    def _ler_cliente_seguro(self, pergunta: str) -> str:
        """Lê a próxima mensagem do cliente; Ctrl+C/Ctrl+Z vira mensagem vazia (conta como tentativa)."""
        self.mostrar(f"Agente [📅 reserva]: {pergunta}")
        try:
            return self.ler_cliente("Você: ")
        except (EOFError, KeyboardInterrupt):
            return ""

    def _confirmar_com_equipe(self, horario: str, pedido: str, tentativas: int) -> ResultadoReserva:
        """RQ04: mostra o resumo e só salva se a pessoa da equipe responder S."""
        agora = self.agora()
        self.mostrar("\n=== [EQUIPE] Resumo do agendamento ===")
        self.mostrar("  " + montar_resumo(horario, pedido, agora))
        while True:
            try:
                resposta = normalizar(self.ler_equipe(PERGUNTA_EQUIPE))
            except (EOFError, KeyboardInterrupt):
                resposta = "n"  # sem resposta da equipe = não salva (falha segura)
            if resposta in SIM:
                destino = salvar_agendamento(horario, pedido, agora, self.arquivo)
                self.mostrar(f"  (salvo em {destino.name})")
                self.mostrar(f"Agente [📅 reserva]: {TEXTO['confirmado'].format(horario=horario)}")
                return ResultadoReserva("salvo", horario, tentativas, destino)
            if resposta in NAO:
                self.mostrar(f"Agente [📅 reserva]: {TEXTO['cancelado']}")
                return ResultadoReserva("cancelado", horario, tentativas)
            self.mostrar(TEXTO["resposta_invalida"])
