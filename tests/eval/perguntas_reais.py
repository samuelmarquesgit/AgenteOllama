"""Perguntas reais de clientes: para onde cada uma vai no Tork e o que falta na base.

Coloque as perguntas coletadas (WhatsApp, balcão, telefone) em `docs/revisao/perguntas_reais.csv`,
separado por ponto e vírgula, com o cabeçalho de `perguntas_reais.exemplo.csv`. Também serve um .txt
com uma pergunta por linha.

O script:
1. mascara dados pessoais (CPF, telefone, e-mail...) ANTES de qualquer outra coisa (G02);
2. passa cada pergunta pelo Tork com a IA substituída por um marcador (resultado determinístico, sem Ollama);
3. classifica: respondida pela FAQ, catálogo, loja, fluxo guiado, reserva, IA (= lacuna da base),
   sem resposta, fora do assunto ou bloqueada;
4. grava um relatório em `docs/eval/perguntas-reais.md` e uma planilha de revisão em
   `docs/revisao/perguntas_reais_resultado.csv` com a ação sugerida para cada pergunta.

Uso:
    python -m tests.eval.perguntas_reais                         # lê docs/revisao/perguntas_reais.csv
    python -m tests.eval.perguntas_reais caminho/arquivo.csv     # outro arquivo (.csv ou .txt)
    python -m tests.eval.perguntas_reais --sem-gravar            # só imprime o resumo

O arquivo de entrada fica fora do git (.gitignore): perguntas reais podem ter dados de clientes.
Os arquivos gerados só contêm as perguntas já mascaradas.
"""

import csv
import os
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ENTRADA_PADRAO = RAIZ / "docs" / "revisao" / "perguntas_reais.csv"
RELATORIO = RAIZ / "docs" / "eval" / "perguntas-reais.md"
PLANILHA = RAIZ / "docs" / "revisao" / "perguntas_reais_resultado.csv"
MARCADOR_IA = "<<IA>>"
NOTA_BAIXA = 0.75  # FAQ encontrada, mas com nota baixa: vale conferir se é a resposta certa

# origem -> (rótulo no relatório, ação sugerida na planilha)
CLASSES = {
    "banco": ("Respondida pela FAQ", "conferir se a resposta serve"),
    "banco_baixa": ("FAQ com nota baixa", "conferir; se servir, cadastrar como variação da FAQ"),
    "sugestao": ("Resposta não revisada", "revisar a sugestão"),
    "catalogo": ("Catálogo (produto/preço)", "ok (dados do banco)"),
    "loja": ("Dados da loja", "ok (dados do banco)"),
    "fluxo": ("Fluxo guiado (troca/atendente)", "ok"),
    "reserva": ("Reserva (F-RESERVA)", "ok"),
    "ia": ("Iria para a IA — lacuna da base", "criar FAQ nova"),
    "fallback": ("Sem resposta", "criar FAQ nova ou encaminhar a atendente"),
    "fora_do_escopo": ("Fora do assunto", "conferir se é mesmo fora do assunto"),
    "bloqueado": ("Bloqueada por guardrail", "conferir se o bloqueio foi correto"),
    "saudacao": ("Saudação", "ok"),
}


@dataclass
class Resultado:
    pergunta: str          # já mascarada
    canal: str
    classe: str
    faq: str | None
    nota: float
    pergunta_faq: str
    guardrails: str


def ler_perguntas(arquivo: Path) -> list[tuple[str, str]]:
    """Devolve [(pergunta, canal)]. Aceita CSV com coluna `pergunta` (e opcional `canal`) ou TXT."""
    texto = arquivo.read_text(encoding="utf-8-sig")
    if arquivo.suffix.lower() == ".txt":
        return [(linha.strip(), "") for linha in texto.splitlines() if linha.strip() and not linha.startswith("#")]
    leitor = csv.DictReader(texto.splitlines(), delimiter=";" if ";" in texto.splitlines()[0] else ",")
    if not leitor.fieldnames or "pergunta" not in leitor.fieldnames:
        raise SystemExit(f"{arquivo}: o cabeçalho precisa ter a coluna 'pergunta'")
    return [(linha["pergunta"].strip(), (linha.get("canal") or "").strip())
            for linha in leitor if (linha.get("pergunta") or "").strip()]


def analisar(perguntas: list[tuple[str, str]], con=None) -> list[Resultado]:
    os.environ.setdefault("BANCO_SQLITE", str(Path(tempfile.mkdtemp()) / "perguntas_reais.db"))
    sys.path.insert(0, str(RAIZ))
    from app import banco
    from app.agente import Agente
    from app.fluxos import Fluxos
    from app.guardrails import mascarar_dados_pessoais
    from app.reserva import eh_pedido_de_reserva

    if con is None:
        con = banco.conectar(Path(tempfile.mkdtemp()) / "perguntas_reais.db")
    chamadas: list[str] = []

    def ia_falsa(pergunta, historico=None):
        chamadas.append(pergunta)
        return MARCADOR_IA

    os.environ["USAR_OLLAMA"] = "true"
    os.environ["TORK_CLASSIFICAR_RISCO"] = "false"  # sem Ollama real, o classificador G27 não roda
    agente = Agente(con, perguntar=ia_falsa, reescrever=lambda p, h: None)
    fluxos = Fluxos(lambda: con)
    por_id = {f.id: f for f in agente.faqs}
    resultados = []
    for i, (bruta, canal) in enumerate(perguntas):
        pergunta, _ = mascarar_dados_pessoais(" ".join(bruta.split()))
        if eh_pedido_de_reserva(pergunta):
            resultados.append(Resultado(pergunta, canal, "reserva", None, 0.0, "", ""))
            continue
        if fluxos.tratar(f"real-{i}", pergunta):
            fluxos.esquecer(f"real-{i}")
            resultados.append(Resultado(pergunta, canal, "fluxo", None, 0.0, "", ""))
            continue
        antes = len(chamadas)
        agente.sugestoes = []
        r = agente.responder(pergunta)
        con.execute("DELETE FROM faq_sugestoes")
        classe = r.origem
        if len(chamadas) > antes and r.origem == "agente":
            classe = "ia"
        elif r.origem == "banco" and r.confidence < NOTA_BAIXA:
            classe = "banco_baixa"
        classe = classe if classe in CLASSES else "fallback"
        faq = por_id.get(r.matchedFaqId) if r.matchedFaqId else None
        resultados.append(Resultado(pergunta, canal, classe, r.matchedFaqId, round(r.confidence, 2),
                                    faq.pergunta if faq else "", ", ".join(r.guardrails)))
    return resultados


def resumo(resultados: list[Resultado]) -> str:
    total = len(resultados) or 1
    contagem = Counter(r.classe for r in resultados)
    linhas = [f"{CLASSES[c][0]:<40} {n:>4}  ({n / total:.0%})" for c, n in contagem.most_common()]
    resolvidas = sum(n for c, n in contagem.items() if c in {"banco", "catalogo", "loja", "fluxo", "reserva", "saudacao"})
    linhas.append(f"{'Resolvidas sem IA nem humano':<40} {resolvidas:>4}  ({resolvidas / total:.0%})")
    return "\n".join(linhas)


def gravar_relatorio(resultados: list[Resultado], arquivo: Path = RELATORIO) -> None:
    total = len(resultados)
    contagem = Counter(r.classe for r in resultados)
    partes = [
        "# Perguntas reais de clientes — roteamento no Tork",
        "",
        f"> Gerado por `python -m tests.eval.perguntas_reais` em {date.today():%d/%m/%Y}. "
        f"{total} perguntas, já com dados pessoais mascarados. A IA foi substituída por um marcador: "
        "o relatório mostra **para onde** cada pergunta vai, não a qualidade do texto.",
        "",
        "## Resumo",
        "",
        "| Destino | Perguntas | % | Ação sugerida |",
        "|---|---:|---:|---|",
    ]
    for classe, n in contagem.most_common():
        rotulo, acao = CLASSES[classe]
        partes.append(f"| {rotulo} | {n} | {n / max(total, 1):.0%} | {acao} |")
    lacunas = [r for r in resultados if r.classe in {"ia", "fallback"}]
    if lacunas:
        partes += ["", f"## Lacunas da base ({len(lacunas)})", "",
                   "Perguntas que nenhuma FAQ respondeu. São as candidatas a FAQ nova, em ordem de chegada.", ""]
        partes += [f"- {r.pergunta}" + (f" *({r.canal})*" if r.canal else "") for r in lacunas]
    baixas = [r for r in resultados if r.classe == "banco_baixa"]
    if baixas:
        partes += ["", f"## FAQ com nota baixa ({len(baixas)})", "",
                   "| Pergunta do cliente | FAQ escolhida | Nota |", "|---|---|---:|"]
        partes += [f"| {r.pergunta} | {r.faq}: {r.pergunta_faq} | {r.nota:.2f} |" for r in baixas]
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_text("\n".join(partes) + "\n", encoding="utf-8")


def gravar_planilha(resultados: list[Resultado], arquivo: Path = PLANILHA) -> None:
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    with arquivo.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["pergunta_mascarada", "canal", "destino", "faq", "nota", "pergunta_da_faq", "guardrails",
                    "acao_sugerida", "decisao", "observacoes"])
        for r in resultados:
            w.writerow([r.pergunta, r.canal, CLASSES[r.classe][0], r.faq or "", f"{r.nota:.2f}", r.pergunta_faq,
                        r.guardrails, CLASSES[r.classe][1], "", ""])


def main(argv: list[str]) -> None:
    sem_gravar = "--sem-gravar" in argv
    caminhos = [a for a in argv if not a.startswith("--")]
    entrada = Path(caminhos[0]) if caminhos else ENTRADA_PADRAO
    if not entrada.exists():
        raise SystemExit(f"Arquivo não encontrado: {entrada}\n"
                         f"Copie docs/revisao/perguntas_reais.exemplo.csv para {ENTRADA_PADRAO.name} e preencha.")
    resultados = analisar(ler_perguntas(entrada))
    print(resumo(resultados))
    if not sem_gravar:
        gravar_relatorio(resultados)
        gravar_planilha(resultados)
        print(f"\nRelatório: {RELATORIO.relative_to(RAIZ)}\nPlanilha:  {PLANILHA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main(sys.argv[1:])
