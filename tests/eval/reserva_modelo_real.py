"""SC-11: mede quantas frases de reserva o modelo REAL acerta (qwen2.5:1.5b por padrão).

Precisa do Ollama aberto e do modelo baixado (`ollama pull qwen2.5:1.5b`). Não grava nada.

Uso:
    python -m tests.eval.reserva_modelo_real
    python -m tests.eval.reserva_modelo_real --modelo llama3.2     # compara com outro modelo
"""

import os
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]

# (frase do cliente, horário esperado; None = a frase não tem horário)
FRASES = [
    ("Quero reservar a furadeira para retirar às 14h", "14h"),
    ("Dá pra reservar pra 2 da tarde?", "14h"),
    ("reserva para as 10 da manhã por favor", "10h"),
    ("Posso retirar amanhã às 16:00?", "16h"),
    ("Quero agendar a retirada para as 8h", "08h"),
    ("reservar uma serra mármore pro meio-dia", "12h"),
    ("Consigo pegar na loja às 15h30?", "15h"),
    ("quero reservar a parafusadeira", None),
    ("Agendar retirada às quatro da tarde", "16h"),
    ("Reserva pra às 9", "09h"),
    ("Vou buscar a lixadeira às 10h, pode reservar?", "10h"),
    ("Quero reservar a esmerilhadeira de 220V para as 14h", "14h"),
]


def main(argv: list[str]) -> int:
    sys.path.insert(0, str(RAIZ))
    if "--modelo" in argv:
        os.environ["OLLAMA_MODELO_EXTRACAO"] = argv[argv.index("--modelo") + 1]
    from app import config
    from app import reserva

    config.carregar_env()
    modelo = config.texto("OLLAMA_MODELO_EXTRACAO")
    print(f"Modelo: {modelo}\n")
    if reserva._chamar_ollama("teste às 10h") is None:
        print("O Ollama não respondeu. Abra o Ollama e rode:  ollama pull " + modelo)
        return 1

    acertos, tempos = 0, []
    print(f"{'ok':<3} {'esperado':<9} {'modelo':<9} {'tempo':>6}  frase")
    for frase, esperado in FRASES:
        inicio = time.perf_counter()
        e = reserva.extrair_horario(frase, reserva._chamar_ollama)
        tempos.append(time.perf_counter() - inicio)
        ok = e.horario == esperado and e.fonte == "llm"
        acertos += ok
        print(f"{'✅' if ok else '❌':<3} {esperado or '-':<9} {e.horario or '-':<9} {tempos[-1]:>5.1f}s  {frase}")
    media = sum(tempos) / len(tempos)
    print(f"\nAcertos: {acertos}/{len(FRASES)} ({acertos / len(FRASES):.0%}) · tempo médio {media:.1f} s por frase")
    print("Anote o resultado em docs/0022 (SC-11). Erros do modelo são barrados pela validação e pela equipe.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
