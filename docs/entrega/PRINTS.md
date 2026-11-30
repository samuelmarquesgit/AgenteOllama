# Prints da entrega SCTEC

Capturas do terminal em 30/11/2026, com o Ollama local.

| Arquivo | O que mostra | Requisito |
|---|---|---|
| [`0001.png`](0001.png) | `ollama list`: `qwen2.5:1.5b`, `llama3.2` e `nomic-embed-text` instalados | SC-01 |
| [`0002.png`](0002.png) | Instalação das dependências e o `qwen2.5:1.5b` respondendo "14h" para "2 da tarde" | SC-01 · RQ01 |
| [`0003.png`](0003.png) | Teste com o modelo real (`tests.eval.reserva_modelo_real`): **11/12 (92%)**, 0,2 s por frase | SC-11 · RQ01 |
| [`0004.png`](0004.png) | O mesmo teste com o `llama3.2` (comparação): 11/12, com o mesmo erro em "quatro da tarde" | SC-11 |
| [`0005.png`](0005.png) | Agente no terminal respondendo pela base de conhecimento | Além do pedido |
| [`0006.png`](0006.png) | **Print 1, confirmado com S:** "2 da tarde" vira 14h (fonte: IA), a equipe vê o resumo e confirma, e a linha é gravada em `agendamentos.txt` | SC-12 · RQ01–RQ04 |
| [`0007.png`](0007.png) | **Print 2, horário ocupado:** 15h, 11h e 09h fora da lista; o Tork mostra os livres e encerra após 3 tentativas | SC-12 · RQ03 · RQ05 |
| [`0008.png`](0008.png) | **Print 3, cancelado com N:** a equipe recusa e nada é salvo | SC-12 · RQ04 |
