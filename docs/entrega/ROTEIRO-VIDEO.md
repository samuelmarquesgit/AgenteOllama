# Roteiro do vídeo — Tork, agente de IA da ToolExpert (até 5 minutos)

> O docente avalia se você entende como o agente foi feito. Use os pontos abaixo como guia e **fale com suas
> palavras**: não leia o texto. Ensaie uma vez com cronômetro antes de gravar.

## Preparação (10 minutos antes)

- [ ] Ollama aberto, `qwen2.5:1.5b` baixado e o modelo aquecido (uma pergunta qualquer no agente).
- [ ] Apague o `agendamentos.txt` de testes para começar limpo.
- [ ] Deixe abertos, nesta ordem: o PowerShell na pasta do projeto, `docs/entrega/fluxo-f-reserva.png`,
      `app/reserva.py` no VS Code e o Bloco de Notas para o `agendamentos.txt`.
- [ ] Feche notificações (Windows: Assistente de foco / Não perturbe) e abas com dados pessoais.
- [ ] Fonte do terminal e do VS Code grande (Ctrl + roda do mouse).
- [ ] Tenha anotado o resultado do teste com o modelo real (`Acertos: X/12`).

## Gravação no OBS Studio

1. **Fontes** → **+** → **Captura de tela** (ou **Captura de janela** se for mostrar só uma janela).
2. **Fontes** → **+** → **Captura de entrada de áudio** → seu microfone. Fale algo e confira se a barra verde mexe.
3. **Configurações → Saída**: formato de gravação **MP4**. **Configurações → Vídeo**: 1920×1080, 30 FPS.
4. **Iniciar gravação**. No fim, **Parar gravação**. O arquivo vai para a pasta Vídeos.
5. Assista ao vídeo inteiro e confira: duração **até 5:00**, áudio audível, texto do terminal legível.

Sem OBS: Win + Alt + R (Xbox Game Bar) grava a janela ativa, ou grave a tela com o celular.

## Roteiro

### 0:00 – 0:30 · O problema (30 s)

**Mostrar:** você ou a tela inicial do agente no terminal.

**Pontos de fala:**
- Apresente-se e diga o nome do projeto: Tork, assistente de IA da loja de ferramentas ToolExpert.
- O problema: a loja recebe muitas mensagens pedindo para reservar um produto e retirar na loja; o atendente perde
  tempo lendo, conferindo horários e respondendo.
- A regra do dono: a IA ajuda, mas **a reserva só é salva depois que uma pessoa da equipe confirma**.
- Tudo com ferramentas gratuitas e livres, rodando no próprio computador.

### 0:30 – 1:30 · O fluxo do agente (1 min)

**Mostrar:** `fluxo-f-reserva.png` em tela cheia. Aponte cada caixa com o mouse.

**Pontos de fala (siga as setas):**
1. **Mensagem do cliente**, por exemplo "quero retirar às 2 da tarde".
2. **LLM**: o qwen2.5 de 1,5 bilhão de parâmetros, licença Apache 2.0, rodando no Ollama. Ele recebe uma instrução
   para devolver **só** o horário (14h). O código ainda confere a resposta e ignora horário inventado.
3. **Ferramenta** `ver_horarios_livres()`: devolve a lista fixa 08h, 10h, 14h, 16h. É simulada, como pede o desafio.
4. **Validação**: o horário está na lista? Se não, o agente avisa e mostra os horários livres.
5. **Controle**: o cliente tem no máximo 3 tentativas; depois, uma mensagem educada encerra.
6. **Confirmação humana**: a equipe vê o resumo e responde S ou N. **Só com S** a reserva vai para o arquivo
   `agendamentos.txt`.

### 1:30 – 4:00 · Os 3 testes funcionando (2 min 30 s)

**Mostrar:** o PowerShell com `.venv\Scripts\python agente.py`. Use as frases do
[`PASSO-A-PASSO-TESTES.md`](PASSO-A-PASSO-TESTES.md), passo 3.

| Tempo | Teste | O que destacar enquanto acontece |
|---|---|---|
| 1:30 – 2:20 | **1. Confirmado com S**: "Quero reservar a furadeira para retirar às 2 da tarde" → `S` | A linha "horário entendido: 14h · fonte: IA" (o LLM converteu "2 da tarde"); o resumo para a equipe; abra o `agendamentos.txt` e mostre a linha gravada |
| 2:20 – 3:10 | **2. Horário ocupado**: "Dá pra reservar para as 15h?" → `às 11h` → `às 9h` | A lista de livres a cada erro; o contador "tentativa 2 de 3"; a mensagem educada no fim |
| 3:10 – 3:40 | **3. Cancelado com N**: `reservar` → `às 16h` → `N` | "nada foi salvo"; abra o `agendamentos.txt` e mostre que não apareceu linha nova |
| 3:40 – 4:00 | **Como foi feito** | Abra `app/reserva.py` e mostre rapidamente: a função `ver_horarios_livres()`, a `INSTRUCAO_EXTRACAO` enviada ao LLM e o laço `for tentativa in range(1, MAX_TENTATIVAS + 1)`. Diga que o código é comentado parte a parte e que há testes automáticos |

Se der tempo, cite o resultado do teste com o modelo real: "o modelo acertou X de 12 frases, em média Y segundos".

### 4:00 – 5:00 · Limites e melhorias (1 min)

**Mostrar:** o LEIA-ME aberto na seção "3 limites do agente".

**Pontos de fala:**
- **Limite 1:** um modelo pequeno pode errar o horário ("meio-dia", dois horários na mesma frase). Por isso existe a
  validação e a confirmação da equipe.
- **Limite 2:** os horários são simulados: a lista não considera o dia nem bloqueia um horário já reservado.
- **Limite 3:** o agente não fecha venda nem dá preço pela IA; preço e estoque vêm só do banco, que hoje é fictício.
- **O que eu melhoraria:** agenda real que bloqueia o horário depois de reservado; reserva também no chat web e no
  WhatsApp; perguntar o dia, não só a hora.
- **Além do pedido (10 s):** o Tork também responde dúvidas técnicas, consulta catálogo, faz trocas, chama atendente,
  tem guardrails de segurança e cerca de 1.500 testes automáticos.
- Encerramento: agradeça.

## Checklist final da entrega

- [ ] Vídeo com até 5 minutos, áudio claro, os 3 testes visíveis
- [ ] `agente.py` e `app/reserva.py`
- [ ] `docs/entrega/LEIA-ME.pdf`
- [ ] `print1-confirmado.png`, `print2-ocupado.png`, `print3-cancelado.png`
- [ ] Depois da entrega: commit, PR e tag pelo Kanban ([`docs/0024`](../0024-Kanban-GitHub.md))
