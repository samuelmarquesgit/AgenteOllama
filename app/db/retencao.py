"""Retenção e exclusão de dados de atendimento (LGPD).

O Tork guarda poucos dados ligados a clientes: pedidos de atendimento humano (resumo já mascarado,
com consentimento) e avaliações 👍/👎. Este módulo define por quanto tempo eles ficam no banco e
atende pedidos de exclusão.

- Retenção: atendimentos ENCERRADOS e avaliações mais antigos que TORK_RETENCAO_DIAS (padrão 90)
  são apagados. Atendimentos abertos ou em andamento nunca são apagados automaticamente.
- Exclusão a pedido: apaga tudo de uma conversa (o código aparece no protocolo do atendimento).

Uso:
    python -m app.db.retencao simular            # mostra o que seria apagado
    python -m app.db.retencao aplicar            # apaga
    python -m app.db.retencao aplicar --dias 30  # outro prazo
    python -m app.db.retencao excluir <conversa> # direito de exclusão do titular
"""

import sqlite3
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from app import config

FORMATO = "%Y-%m-%dT%H:%M:%SZ"  # mesmo formato do DEFAULT de criado_em nas migrações


def dias_de_retencao() -> int:
    try:
        return max(1, int(config.texto("TORK_RETENCAO_DIAS")))
    except ValueError:
        return int(config.VARIAVEIS["TORK_RETENCAO_DIAS"].padrao)


@dataclass
class Relatorio:
    atendimentos: int
    avaliacoes: int
    limite: str  # data de corte (UTC)


def _limite(dias: int, agora: datetime | None = None) -> str:
    agora = agora or datetime.now(timezone.utc)
    return (agora - timedelta(days=dias)).strftime(FORMATO)


def aplicar_retencao(con: sqlite3.Connection, dias: int | None = None, simular: bool = False,
                     agora: datetime | None = None) -> Relatorio:
    """Apaga (ou só conta, com simular=True) os registros vencidos."""
    limite = _limite(dias or dias_de_retencao(), agora)
    filtro_at = "FROM atendimentos_humanos WHERE status = 'encerrado' AND criado_em < ?"
    filtro_av = "FROM avaliacoes WHERE criado_em < ?"
    n_at = con.execute(f"SELECT count(*) {filtro_at}", (limite,)).fetchone()[0]
    n_av = con.execute(f"SELECT count(*) {filtro_av}", (limite,)).fetchone()[0]
    if not simular:
        with con:
            con.execute(f"DELETE {filtro_at}", (limite,))
            con.execute(f"DELETE {filtro_av}", (limite,))
    return Relatorio(n_at, n_av, limite)


def excluir_conversa(con: sqlite3.Connection, conversa_ref: str) -> Relatorio:
    """Direito de exclusão: apaga atendimentos e avaliações de uma conversa, em qualquer status."""
    with con:
        n_at = con.execute("DELETE FROM atendimentos_humanos WHERE conversa_ref = ?", (conversa_ref,)).rowcount
        n_av = con.execute("DELETE FROM avaliacoes WHERE conversa_ref = ?", (conversa_ref,)).rowcount
    return Relatorio(n_at, n_av, "")


def main(argv: list[str]) -> int:
    from app import banco

    config.carregar_env()
    if not argv or argv[0] not in {"simular", "aplicar", "excluir"}:
        print(__doc__)
        return 2
    con = banco.conectar(config.caminho("BANCO_SQLITE"))
    try:
        if argv[0] == "excluir":
            if len(argv) < 2:
                print("Informe o código da conversa: python -m app.db.retencao excluir <conversa>")
                return 2
            r = excluir_conversa(con, argv[1])
            print(f"Excluídos: {r.atendimentos} atendimento(s) e {r.avaliacoes} avaliação(ões).")
            return 0
        dias = int(argv[argv.index("--dias") + 1]) if "--dias" in argv else None
        r = aplicar_retencao(con, dias, simular=argv[0] == "simular")
        verbo = "Seriam apagados" if argv[0] == "simular" else "Apagados"
        print(f"{verbo}: {r.atendimentos} atendimento(s) encerrado(s) e {r.avaliacoes} avaliação(ões) "
              f"anteriores a {r.limite} (UTC).")
        return 0
    finally:
        con.close()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
