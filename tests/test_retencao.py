"""Retenção de dados (LGPD): só atendimentos encerrados e avaliações vencidos são apagados."""

from datetime import datetime, timezone

from app.db.retencao import aplicar_retencao, excluir_conversa

AGORA = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


def _inserir(con):
    with con:
        for ref, status, data in [
            ("velho-fechado", "encerrado", "2026-01-10T10:00:00Z"),
            ("velho-aberto", "aberto", "2026-01-10T10:00:00Z"),
            ("novo-fechado", "encerrado", "2026-11-29T10:00:00Z"),
        ]:
            con.execute("INSERT INTO atendimentos_humanos (conversa_ref, resumo, status, consentimento, criado_em) "
                        "VALUES (?, 'resumo', ?, 1, ?)", (ref, status, data))
        con.execute("INSERT INTO avaliacoes (conversa_ref, util, criado_em) VALUES ('velho-fechado', 1, '2026-01-10T10:00:00Z')")
        con.execute("INSERT INTO avaliacoes (conversa_ref, util, criado_em) VALUES ('novo-fechado', 0, '2026-11-29T10:00:00Z')")


def _refs(con, tabela):
    return sorted(r[0] for r in con.execute(f"SELECT conversa_ref FROM {tabela}"))


def test_simular_nao_apaga(con):
    _inserir(con)
    r = aplicar_retencao(con, 90, simular=True, agora=AGORA)
    assert (r.atendimentos, r.avaliacoes) == (1, 1)
    assert len(_refs(con, "atendimentos_humanos")) == 3


def test_aplicar_apaga_so_vencidos_e_encerrados(con):
    _inserir(con)
    aplicar_retencao(con, 90, agora=AGORA)
    assert _refs(con, "atendimentos_humanos") == ["novo-fechado", "velho-aberto"]
    assert _refs(con, "avaliacoes") == ["novo-fechado"]


def test_excluir_conversa_apaga_tudo_dela(con):
    _inserir(con)
    r = excluir_conversa(con, "velho-fechado")
    assert (r.atendimentos, r.avaliacoes) == (1, 1)
    assert "velho-fechado" not in _refs(con, "atendimentos_humanos") + _refs(con, "avaliacoes")


def test_prazo_vem_da_configuracao(con, monkeypatch):
    _inserir(con)
    monkeypatch.setenv("TORK_RETENCAO_DIAS", "400")
    assert aplicar_retencao(con, simular=True, agora=AGORA).atendimentos == 0
