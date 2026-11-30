"""API do agente.

GET    /                       -> página de chat
GET    /health                 -> status e quantidade de perguntas no banco
POST   /chat                   -> {"message": "...", "conversationId": "..."} -> resposta
DELETE /conversas/{id}         -> esquece o histórico de uma conversa
GET    /metricas               -> métricas anônimas: origens, fallback, guardrails, latência (RT-011)
GET    /faqs                   -> perguntas cadastradas (para mostrar a base crescendo na demo)
GET    /produtos               -> catálogo fictício (filtros: categoria, alimentacao, marca, preco_max, limite)
GET    /produtos/{sku}         -> detalhes, especificações e estoque por unidade
GET    /loja                   -> unidades, horários, formas de pagamento e políticas
"""

import logging
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import config
from app.agente import Agente
from app.fluxos import Fluxos
from app.guardrails import LIMITE_CARACTERES, mascarar_dados_pessoais
from app.db.repositorios import AtendimentoRepository, CatalogoRepository, FiltroProdutos, LojaRepository
from app.intencoes import produto_publico
from app.memoria import Memoria
from app.metricas import metricas
from app.protecao import OFERTA_ATENDENTE, OPCAO_ATENDENTE, ContadorDeFalhas, LimitadorDeTaxa, token_valido

PASTA_STATIC = Path(__file__).resolve().parent.parent / "static"
ORIGENS_COM_CONTEXTO = {"banco", "agente", "catalogo", "loja"}

config.carregar_env()  # .env opcional (RT-012); não sobrescreve o ambiente
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("agente")
app = FastAPI(title="Agente da loja de ferramentas", version="0.7.0")
agente = Agente()
memoria = Memoria()
fluxos = Fluxos(lambda: agente.con)  # F-TROCA e F-HUMANO (P1.4)
limitador = LimitadorDeTaxa()        # TORK_LIMITE_POR_MINUTO mensagens por minuto por IP
falhas = ContadorDeFalhas()          # G21: 2 respostas sem sucesso seguidas -> oferece atendente
MSG_LIMITE = "Muitas mensagens em pouco tempo. Aguarde um minuto e tente de novo."
app.mount("/static", StaticFiles(directory=PASTA_STATIC), name="static")


class Pergunta(BaseModel):
    message: str = Field(min_length=1, max_length=LIMITE_CARACTERES)
    conversationId: str | None = Field(default=None, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


class RespostaChat(BaseModel):
    answer: str
    matchedFaqId: str | None
    confidence: float
    origem: str
    perguntaInterpretada: str | None = None
    guardrails: list[str] = []
    produtos: list[dict] = []
    statusConteudo: str | None = None
    opcoes: list[str] = []  # respostas rápidas sugeridas pelos fluxos guiados
    fluxoAberto: bool = False  # True enquanto um fluxo guiado espera a próxima resposta


@app.exception_handler(Exception)
async def erro_generico(request: Request, exc: Exception):
    # Não expõe detalhes internos para o cliente.
    # Registra a rota (modelo fixo), nunca o caminho bruto enviado pelo cliente (evita log injection).
    rota = getattr(request.scope.get("route"), "path", "desconhecida")
    log.exception("Erro inesperado em %s %s", request.method, rota)
    return JSONResponse(status_code=500, content={"detail": "Erro interno. Tente novamente."})


@app.get("/health")
def health():
    total = len(agente.faqs)
    aprendidas = sum(1 for f in agente.faqs if f.categoria == "aprendida")
    return {"status": "ok", "faqs": total, "aprendidas": aprendidas}


def _exigir_token(authorization: str | None) -> None:
    """Endpoints internos exigem `Authorization: Bearer <TORK_API_TOKEN>` quando o token está configurado."""
    if not token_valido(authorization):
        raise HTTPException(status_code=401, detail="Token ausente ou inválido.")


@app.post("/chat", response_model=RespostaChat, responses={429: {"description": "Limite de mensagens por minuto."}})
def chat(pergunta: Pergunta, request: Request):
    cliente = request.client.host if request.client else "desconhecido"
    if not limitador.permitir(cliente):
        metricas.registrar_resposta("limite", None, ["limite_por_minuto"])
        return JSONResponse(status_code=429, content={"detail": MSG_LIMITE})
    if not pergunta.message.strip():
        return JSONResponse(status_code=422, content={"detail": "Mensagem vazia."})

    with metricas.cronometro("chat"):
        dados = _responder(pergunta)
    metricas.registrar_resposta(dados["origem"], dados["statusConteudo"], dados["guardrails"])
    return dados


def _responder(pergunta: Pergunta) -> dict:
    # Fluxos guiados (troca, atendente) têm prioridade enquanto estiverem abertos na conversa.
    fluxo = fluxos.tratar(pergunta.conversationId, pergunta.message)
    if fluxo:
        log.info("chat origem=fluxo passo=%s encerrado=%s", fluxo.passo, fluxo.encerrado)
        falhas.registrar(pergunta.conversationId, "fluxo")
        return fluxo.para_dict()

    historico = memoria.historico(pergunta.conversationId)
    resposta = agente.responder(pergunta.message, historico)

    # Só respostas úteis entram no contexto; nunca com dados pessoais.
    if resposta.origem in ORIGENS_COM_CONTEXTO:
        pergunta_segura = resposta.perguntaInterpretada or mascarar_dados_pessoais(pergunta.message.strip())[0]
        memoria.registrar(pergunta.conversationId, pergunta_segura, resposta.answer)

    # Métrica técnica sem guardar o texto do cliente no log.
    log.info(
        "chat faq=%s nota=%.2f origem=%s conteudo=%s contexto=%d reescrita=%s guardrails=%s",
        resposta.matchedFaqId, resposta.confidence, resposta.origem, resposta.statusConteudo, len(historico),
        resposta.perguntaInterpretada is not None, ",".join(resposta.guardrails) or "-",
    )
    dados = {**resposta.para_dict(), "opcoes": [], "fluxoAberto": False}
    if falhas.registrar(pergunta.conversationId, resposta.origem):  # G21
        dados["answer"] = f"{dados['answer']}\n\n{OFERTA_ATENDENTE}"
        dados["guardrails"] = [*dados["guardrails"], "G21:fallbacks_seguidos"]
        dados["opcoes"] = [OPCAO_ATENDENTE]
    return dados


class Avaliacao(BaseModel):
    conversationId: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    util: bool


@app.post("/avaliacoes", status_code=204)
def avaliar(avaliacao: Avaliacao):
    """Registra o 👍/👎 do cliente (CSAT). Não guarda texto nem dados pessoais."""
    AtendimentoRepository(agente.con).avaliar(avaliacao.conversationId, avaliacao.util)


@app.get("/metricas", responses={401: {"description": "Token ausente ou inválido."}})
def ver_metricas(authorization: str | None = Header(default=None)):
    """RT-011: agregados anônimos (origens, status do conteúdo, guardrails, IA e latência por etapa)."""
    _exigir_token(authorization)
    return metricas.resumo()


@app.delete("/conversas/{conversa_id}", status_code=204)
def esquecer_conversa(conversa_id: str):
    memoria.esquecer(conversa_id)
    fluxos.esquecer(conversa_id)
    falhas.esquecer(conversa_id)


@app.get("/faqs", responses={401: {"description": "Token ausente ou inválido."}})
def faqs(authorization: str | None = Header(default=None)):
    _exigir_token(authorization)
    return [
        {"id": f.id, "categoria": f.categoria, "pergunta": f.pergunta, "status": f.status}
        for f in agente.faqs
    ]


@app.get("/produtos")
def produtos(
    categoria: list[str] = Query(default=[]),
    alimentacao: list[str] = Query(default=[]),
    marca: str | None = None,
    preco_max: float | None = Query(default=None, ge=0),
    limite: int = Query(default=20, ge=1, le=100),
):
    filtro = FiltroProdutos(categorias=categoria, alimentacao=alimentacao, marca=marca,
                            preco_max_centavos=int(preco_max * 100) if preco_max is not None else None, limite=limite)
    return [produto_publico(p) for p in CatalogoRepository(agente.con).buscar(filtro)]


@app.get("/produtos/{sku}", responses={404: {"description": "Produto não encontrado."}})
def produto(sku: str):
    p = CatalogoRepository(agente.con).obter(sku)
    if not p:
        raise HTTPException(status_code=404, detail="Produto não encontrado.")
    return p


@app.get("/loja")
def loja():
    repo = LojaRepository(agente.con)
    return {
        "aviso": "Dados fictícios de demonstração.",
        "unidades": repo.unidades(),
        "formas_pagamento": repo.formas_pagamento(),
        "politicas": [repo.politica(c) for c in ("pagamento", "troca", "garantia", "frete", "retirada", "atendimento_humano")],
    }


@app.get("/")
def pagina():
    return FileResponse(PASTA_STATIC / "index.html")
