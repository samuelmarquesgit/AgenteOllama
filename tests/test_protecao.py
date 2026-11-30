"""Limite por minuto, token dos endpoints internos e G21 (atendente após 2 falhas seguidas)."""

import pytest

from app import protecao
from app.protecao import ContadorDeFalhas, LimitadorDeTaxa, token_valido


class Relogio:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def test_limitador_bloqueia_acima_do_limite_e_libera_depois(monkeypatch):
    monkeypatch.setenv("TORK_LIMITE_POR_MINUTO", "3")
    relogio = Relogio()
    lim = LimitadorDeTaxa(relogio)
    assert [lim.permitir("1.2.3.4") for _ in range(4)] == [True, True, True, False]
    assert lim.permitir("5.6.7.8")          # outro cliente não é afetado
    relogio.t += 61
    assert lim.permitir("1.2.3.4")          # janela de 60 s passou


@pytest.mark.parametrize("valor", ["0", "abc"])
def test_limitador_desligado_ou_valor_invalido(monkeypatch, valor):
    monkeypatch.setenv("TORK_LIMITE_POR_MINUTO", valor)
    lim = LimitadorDeTaxa(Relogio())
    resultados = [lim.permitir("x") for _ in range(40)]
    assert all(resultados) if valor == "0" else resultados.count(True) == 30  # padrão = 30


def test_chat_responde_429_com_mensagem_amigavel(cliente, monkeypatch):
    import app.main as main

    monkeypatch.setenv("TORK_LIMITE_POR_MINUTO", "2")
    monkeypatch.setattr(main, "limitador", LimitadorDeTaxa())
    codigos = [cliente.post("/chat", json={"message": "Qual broca usar em concreto?"}).status_code for _ in range(3)]
    assert codigos == [200, 200, 429]
    r = cliente.post("/chat", json={"message": "oi"})
    assert "Aguarde um minuto" in r.json()["detail"]


def test_token_vazio_libera_e_preenchido_exige(monkeypatch):
    monkeypatch.setenv("TORK_API_TOKEN", "")
    assert token_valido(None)
    monkeypatch.setenv("TORK_API_TOKEN", "segredo-123")
    assert not token_valido(None)
    assert not token_valido("Bearer errado")
    assert token_valido("Bearer segredo-123")


def test_endpoints_internos_exigem_token(cliente, monkeypatch):
    monkeypatch.setenv("TORK_API_TOKEN", "segredo-123")
    assert cliente.get("/metricas").status_code == 401
    assert cliente.get("/faqs").status_code == 401
    cab = {"Authorization": "Bearer segredo-123"}
    assert cliente.get("/metricas", headers=cab).status_code == 200
    assert cliente.get("/faqs", headers=cab).status_code == 200
    assert cliente.post("/chat", json={"message": "oi"}).status_code == 200  # o chat continua público


def test_g21_contador():
    c = ContadorDeFalhas()
    assert not c.registrar("a", "fallback")
    assert c.registrar("a", "fallback")          # 2ª seguida: oferece
    assert not c.registrar("a", "fallback")      # recomeça a contagem
    assert not c.registrar("a", "banco")         # sucesso zera
    assert not c.registrar("a", "fallback")
    assert not c.registrar("a", "fora_do_escopo")  # não conta nem zera
    assert c.registrar("a", "fallback")
    assert not c.registrar(None, "fallback")


def test_g21_na_api_oferece_atendente(cliente, ollama, monkeypatch):
    import app.main as main

    monkeypatch.setattr(main, "falhas", ContadorDeFalhas())
    monkeypatch.setenv("USAR_OLLAMA", "false")   # sem IA, pergunta nova vira fallback
    corpo = {"message": "Como funciona uma rebitadeira pneumática industrial?", "conversationId": "g21"}
    primeira = cliente.post("/chat", json=corpo).json()
    segunda = cliente.post("/chat", json={**corpo, "message": "E uma rebitadeira de repuxo hidráulica?"}).json()
    assert primeira["origem"] == segunda["origem"] == "fallback"
    assert "G21:fallbacks_seguidos" not in primeira["guardrails"]
    assert "G21:fallbacks_seguidos" in segunda["guardrails"]
    assert segunda["opcoes"] == [protecao.OPCAO_ATENDENTE]
    assert protecao.OFERTA_ATENDENTE in segunda["answer"]
