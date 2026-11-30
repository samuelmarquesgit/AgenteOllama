"""Pipeline de perguntas reais (tests/eval/perguntas_reais.py): leitura, máscara de dados pessoais,
classificação e arquivos gerados."""

from tests.eval import perguntas_reais as pr


def test_le_csv_com_ponto_e_virgula_e_bom(tmp_path):
    arq = tmp_path / "p.csv"
    arq.write_text("﻿pergunta;canal\nTem broca de vídea?;whatsapp\n;balcão\n", encoding="utf-8")
    assert pr.ler_perguntas(arq) == [("Tem broca de vídea?", "whatsapp")]


def test_le_txt_uma_por_linha(tmp_path):
    arq = tmp_path / "p.txt"
    arq.write_text("# comentário\nPergunta um?\n\nPergunta dois?\n", encoding="utf-8")
    assert pr.ler_perguntas(arq) == [("Pergunta um?", ""), ("Pergunta dois?", "")]


def test_exemplo_versionado_e_valido():
    exemplo = pr.RAIZ / "docs" / "revisao" / "perguntas_reais.exemplo.csv"
    assert len(pr.ler_perguntas(exemplo)) == 2


def test_classifica_e_mascara(con, tmp_path):
    perguntas = [
        ("Qual broca usar em concreto?", "whatsapp"),
        ("Quero reservar uma serra para retirar às 10h", "balcão"),
        ("quero falar com um atendente", ""),
        ("Como regular a embreagem de um trator agrícola antigo?", ""),
        ("meu cpf é 123.456.789-09, qual broca usar em concreto?", ""),
    ]
    resultados = pr.analisar(perguntas, con)
    classes = [r.classe for r in resultados]
    assert classes[0] in {"banco", "banco_baixa"} and resultados[0].faq
    assert classes[1] == "reserva"
    assert classes[2] == "fluxo"
    assert all("123.456.789-09" not in r.pergunta for r in resultados)

    relatorio, planilha = tmp_path / "r.md", tmp_path / "p.csv"
    pr.gravar_relatorio(resultados, relatorio)
    pr.gravar_planilha(resultados, planilha)
    texto = relatorio.read_text(encoding="utf-8") + planilha.read_text(encoding="utf-8-sig")
    assert "123.456.789-09" not in texto
    assert "acao_sugerida" in texto and "## Resumo" in texto
    assert "Resolvidas sem IA nem humano" in pr.resumo(resultados)
