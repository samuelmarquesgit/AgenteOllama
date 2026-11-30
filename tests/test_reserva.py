"""F-RESERVA (entrega SCTEC, docs/0022): extração do horário, ferramenta, validação, confirmação S/N,
3 tentativas e gravação em agendamentos.txt. O LLM é sempre falso aqui."""

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

from app import reserva
from app.reserva import (
    MAX_TENTATIVAS, AtendimentoReserva, eh_pedido_de_reserva, extrair_horario, horario_livre,
    normalizar_horario, ver_horarios_livres,
)

RAIZ = Path(__file__).resolve().parent.parent
AGORA = datetime(2026, 11, 30, 9, 15)


# ---- ferramenta e normalização ---------------------------------------------------------------
def test_ferramenta_devolve_lista_fixa_e_copia():
    livres = ver_horarios_livres()
    assert livres == ["08h", "10h", "14h", "16h"]
    livres.append("23h")
    assert "23h" not in ver_horarios_livres()


@pytest.mark.parametrize("texto, esperado", [
    ("14h", "14h"), ("14 h", "14h"), ("14:00", "14h"), ("14h30", "14h"), ("8h", "08h"), ("08h", "08h"),
    ("às 10", "10h"), ("as 16 horas", "16h"), ("2 da tarde", "14h"), ("duas da tarde", "14h"),
    ("10 da manhã", "10h"), ("meio-dia", "12h"), ("meio dia", "12h"), ("16", "16h"),
    ("NENHUM", None), ("", None), (None, None), ("27h", None), ("amanhã cedo", None),
])
def test_normalizar_horario(texto, esperado):
    assert normalizar_horario(texto) == esperado


@pytest.mark.parametrize("mensagem", [
    "Quero reservar uma furadeira para retirar às 14h",
    "Posso agendar a retirada para amanhã?",
    "quero marcar um horário para retirada",
    "dá pra retirar na loja às 10?",
    "Reserva para as 16h",
])
def test_detecta_pedido_de_reserva(mensagem):
    assert eh_pedido_de_reserva(mensagem)


@pytest.mark.parametrize("mensagem", [
    "Qual broca usar em concreto?", "Qual o horário da loja?", "quanto custa a parafusadeira?",
    "quero trocar o produto",
])
def test_nao_confunde_outras_perguntas_com_reserva(mensagem):
    assert not eh_pedido_de_reserva(mensagem)


# ---- extração com o LLM ----------------------------------------------------------------------
def test_extrai_horario_pela_resposta_do_llm():
    chamadas = []

    def llm(msg):
        chamadas.append(msg)
        return "14:00"

    e = extrair_horario("Quero reservar a furadeira às 2 da tarde", llm)
    assert (e.horario, e.fonte) == ("14h", "llm")
    assert chamadas == ["Quero reservar a furadeira às 2 da tarde"]


def test_llm_responde_nenhum():
    assert extrair_horario("quero reservar uma serra", lambda m: "NENHUM").horario is None


def test_ignora_horario_inventado_pelo_llm():
    # a mensagem não tem número nem palavra de horário: o "10h" do modelo é alucinação
    e = extrair_horario("quero reservar uma serra circular", lambda m: "10h")
    assert e.horario is None


def test_llm_fora_do_ar_usa_regra():
    e = extrair_horario("reservar para as 16h", lambda m: None)
    assert (e.horario, e.fonte) == ("16h", "regra")
    assert extrair_horario("reservar", lambda m: None).fonte == "nenhum"


def test_chamada_real_falha_vira_none(monkeypatch):
    import ollama

    class Quebrado:
        def __init__(self, *a, **k):
            pass

        def chat(self, *a, **k):
            raise ConnectionError("sem ollama")

    monkeypatch.setattr(ollama, "Client", Quebrado)
    assert reserva._chamar_ollama("às 14h") is None


def test_chamada_real_usa_modelo_de_extracao(monkeypatch):
    import ollama

    usados = {}

    class Falso:
        def __init__(self, *a, **k):
            pass

        def chat(self, model, messages, options, keep_alive):
            usados.update(model=model, options=options, keep_alive=keep_alive)
            return {"message": {"content": " 14h \n"}}

    monkeypatch.setattr(ollama, "Client", Falso)
    monkeypatch.setenv("OLLAMA_MODELO_EXTRACAO", "qwen2.5:1.5b")
    assert reserva._chamar_ollama("às 14h") == "14h"
    assert usados["model"] == "qwen2.5:1.5b"
    assert usados["options"]["temperature"] == 0


def test_validacao():
    assert horario_livre("14h", ["08h", "14h"])
    assert not horario_livre("15h", ["08h", "14h"])
    assert not horario_livre(None, ["08h"])


# ---- fluxo completo ---------------------------------------------------------------------------
class Roteiro:
    """Simula o terminal: respostas do cliente e da equipe, e guarda tudo o que foi mostrado."""

    def __init__(self, cliente=(), equipe=()):
        self.cliente, self.equipe, self.tela = list(cliente), list(equipe), []

    def ler_cliente(self, _prompt):
        if not self.cliente:
            raise EOFError
        return self.cliente.pop(0)

    def ler_equipe(self, prompt):
        self.tela.append(prompt)
        if not self.equipe:
            raise EOFError
        return self.equipe.pop(0)

    @property
    def texto(self):
        return "\n".join(self.tela)


def _llm_por_regra(msg):
    """LLM falso: devolve o horário que a regra acharia, ou NENHUM."""
    return normalizar_horario(msg) or "NENHUM"


def _atendimento(roteiro, arquivo, llm=_llm_por_regra):
    return AtendimentoReserva(ler_cliente=roteiro.ler_cliente, ler_equipe=roteiro.ler_equipe,
                              mostrar=roteiro.tela.append, chamar_llm=llm, agora=lambda: AGORA,
                              arquivo=arquivo)


def test_teste1_confirmado_com_s_salva(tmp_path):
    arquivo = tmp_path / "agendamentos.txt"
    roteiro = Roteiro(equipe=["S"])
    r = _atendimento(roteiro, arquivo).executar("Quero reservar a furadeira para retirar às 14h")
    assert (r.status, r.horario, r.tentativas) == ("salvo", "14h", 1)
    assert "Resumo do agendamento" in roteiro.texto and "Retirada na loja às 14h" in roteiro.texto
    assert "Confirmar agendamento? (S/N)" in roteiro.texto
    assert arquivo.read_text(encoding="utf-8") == (
        "2026-11-30 09:15 | retirada 14h | Quero reservar a furadeira para retirar às 14h\n")


def test_teste2_horario_ocupado_mostra_livres_e_aceita_nova_tentativa(tmp_path):
    arquivo = tmp_path / "agendamentos.txt"
    roteiro = Roteiro(cliente=["então às 10h"], equipe=["s"])
    r = _atendimento(roteiro, arquivo).executar("Quero reservar para as 15h")
    assert "O horário 15h não está disponível" in roteiro.texto
    assert "08h, 10h, 14h, 16h" in roteiro.texto
    assert (r.status, r.horario, r.tentativas) == ("salvo", "10h", 2)
    # o resumo e o arquivo guardam o pedido original, com o horário que foi aceito
    assert arquivo.read_text(encoding="utf-8").endswith("retirada 10h | Quero reservar para as 15h\n")


def test_teste2b_sem_horario_mostra_livres(tmp_path):
    roteiro = Roteiro(cliente=["às 16h"], equipe=["S"])
    r = _atendimento(roteiro, tmp_path / "a.txt").executar("quero reservar uma serra")
    assert "Não consegui identificar o horário" in roteiro.texto
    assert r.horario == "16h"


def test_teste3_cancelado_com_n_nao_salva(tmp_path):
    arquivo = tmp_path / "agendamentos.txt"
    roteiro = Roteiro(equipe=["N"])
    r = _atendimento(roteiro, arquivo).executar("Reservar para as 08h")
    assert r.status == "cancelado"
    assert not arquivo.exists()
    assert "nada foi salvo" in roteiro.texto


def test_resposta_invalida_da_equipe_pergunta_de_novo(tmp_path):
    roteiro = Roteiro(equipe=["talvez", "sim"])
    r = _atendimento(roteiro, tmp_path / "a.txt").executar("Reservar às 16h")
    assert r.status == "salvo"
    assert "Responda apenas S (sim) ou N (não)." in roteiro.texto


def test_equipe_sem_resposta_nao_salva(tmp_path):
    arquivo = tmp_path / "a.txt"
    r = _atendimento(Roteiro(), arquivo).executar("Reservar às 16h")
    assert r.status == "cancelado" and not arquivo.exists()


def test_tres_tentativas_e_encerra_com_educacao(tmp_path):
    arquivo = tmp_path / "a.txt"
    roteiro = Roteiro(cliente=["às 11h", "às 23h", "nenhum desses"], equipe=["S"])
    r = _atendimento(roteiro, arquivo).executar("Reservar às 9h")
    assert r.status == "esgotado" and r.tentativas == MAX_TENTATIVAS == 3
    assert "tentativa 2 de 3" in roteiro.texto and "tentativa 3 de 3" in roteiro.texto
    assert "depois de 3 tentativas" in roteiro.texto and "Desculpe" in roteiro.texto
    assert roteiro.cliente == ["nenhum desses"]  # a 4ª mensagem nunca é pedida
    assert not arquivo.exists()


def test_dados_pessoais_sao_mascarados_antes_do_llm_e_do_arquivo(tmp_path):
    arquivo = tmp_path / "a.txt"
    vistos = []

    def llm(msg):
        vistos.append(msg)
        return "14h"

    _atendimento(Roteiro(equipe=["S"]), arquivo, llm).executar("Reservar às 14h, meu cpf é 123.456.789-09")
    assert "123.456.789-09" not in vistos[0]
    assert "123.456.789-09" not in arquivo.read_text(encoding="utf-8")


def test_arquivo_padrao_vem_da_configuracao(tmp_path, monkeypatch):
    monkeypatch.setenv("TORK_ARQUIVO_AGENDAMENTOS", str(tmp_path / "x" / "ag.txt"))
    destino = reserva.salvar_agendamento("08h", "teste", AGORA)
    assert destino == tmp_path / "x" / "ag.txt" and destino.exists()


# ---- terminal (agente.py) ---------------------------------------------------------------------
def _rodar_cli(entrada, tmp_path):
    env = {**os.environ, "BANCO_SQLITE": str(tmp_path / "cli.db"), "USAR_OLLAMA": "false",
           "OLLAMA_HOST": "http://127.0.0.1:9", "OLLAMA_TIMEOUT": "1",
           "TORK_ARQUIVO_AGENDAMENTOS": str(tmp_path / "agendamentos.txt"), "PYTHONIOENCODING": "utf-8"}
    return subprocess.run([sys.executable, "agente.py"], input=entrada, capture_output=True, text=True,
                          encoding="utf-8", cwd=RAIZ, env=env, timeout=60)


def test_cli_reserva_confirmada(tmp_path):
    r = _rodar_cli("Quero reservar a furadeira para retirar às 14h\nS\nsair\n", tmp_path)
    assert r.returncode == 0, r.stderr
    assert "Confirmar agendamento? (S/N)" in r.stdout
    assert "Reserva confirmada para as 14h" in r.stdout
    assert "retirada 14h" in (tmp_path / "agendamentos.txt").read_text(encoding="utf-8")


def test_cli_reserva_cancelada_e_atendimento_continua(tmp_path):
    r = _rodar_cli("reservar\nàs 10h\nN\nQual broca usar em concreto?\nsair\n", tmp_path)
    assert r.returncode == 0, r.stderr
    assert "nada foi salvo" in r.stdout and "📚 banco" in r.stdout
    assert not (tmp_path / "agendamentos.txt").exists()


def test_cli_encerra_sem_erro_no_fim_da_entrada(tmp_path):
    r = _rodar_cli("Qual broca usar em concreto?\n", tmp_path)  # sem "sair"
    assert r.returncode == 0, r.stderr
    assert "Até logo!" in r.stdout


# ---- script do teste com o modelo real (SC-11) -------------------------------------------------
def test_script_modelo_real_com_llm_falso(monkeypatch, capsys):
    from tests.eval import reserva_modelo_real as script

    monkeypatch.setattr(reserva, "_chamar_ollama", lambda msg: normalizar_horario(msg) or "NENHUM")
    assert script.main([]) == 0
    saida = capsys.readouterr().out
    assert "Acertos: 12/12" in saida


def test_script_modelo_real_sem_ollama(monkeypatch, capsys):
    from tests.eval import reserva_modelo_real as script

    monkeypatch.setattr(reserva, "_chamar_ollama", lambda msg: None)
    assert script.main([]) == 1
    assert "ollama pull" in capsys.readouterr().out
