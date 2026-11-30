# Passo a passo: modelo, teste com o modelo real e os 3 prints

Tudo no **PowerShell**, na pasta do projeto. Tempo total: cerca de 30 minutos (a maior parte é o download).

```powershell
cd "C:\Users\samuelmarques\OneDrive\Documentos\Claude\AgenteOllama"
```

## Passo 1 — Baixar o modelo `qwen2.5:1.5b`

1. Confirme que o Ollama está aberto: o ícone da lhama aparece na bandeja, perto do relógio. Se não estiver, abra
   pelo menu Iniciar.
2. Baixe o modelo (cerca de 1 GB):

   ```powershell
   ollama pull qwen2.5:1.5b
   ```

3. Confira se ele aparece na lista, junto do `llama3.2`:

   ```powershell
   ollama list
   ```

4. Teste rápido direto no Ollama. A resposta deve ser só `14h` (ou algo bem parecido):

   ```powershell
   ollama run qwen2.5:1.5b "Responda SOMENTE o horário no formato HHh. Mensagem: quero retirar às 2 da tarde"
   ```

5. Atualize as dependências do projeto (as versões agora estão fixadas):

   ```powershell
   .venv\Scripts\python -m pip install -r requirements.txt
   ```

> Se o `ollama` não for reconhecido como comando, feche e abra o PowerShell de novo (o instalador muda o PATH).

## Passo 2 — Testar o fluxo de reserva com o modelo real

1. Rode o teste das 12 frases. Ele usa o mesmo código do agente e não grava nada:

   ```powershell
   .venv\Scripts\python -m tests.eval.reserva_modelo_real
   ```

2. A saída mostra cada frase com ✅ ou ❌, o horário que o modelo entendeu e o tempo. No fim aparece algo como
   `Acertos: 10/12 (83%) · tempo médio 1.2 s por frase`.
3. **Anote o resultado** (acertos e tempo médio): ele entra no vídeo e no `docs/0022` (SC-11).
4. Opcional: compare com o modelo maior:

   ```powershell
   .venv\Scripts\python -m tests.eval.reserva_modelo_real --modelo llama3.2
   ```

**Como interpretar:** erro do modelo não estraga a reserva. Um horário fora da lista é barrado pela validação, e um
horário errado dentro da lista aparece no resumo para a equipe recusar com N. Se der menos de 8/12, me mande a
saída que eu ajusto o prompt.

**Se aparecer "O Ollama não respondeu":** abra o Ollama, confira o `ollama list` e rode de novo.

## Passo 3 — Os 3 prints

1. Abra o agente:

   ```powershell
   .venv\Scripts\python agente.py
   ```

2. Aqueça o modelo com uma pergunta qualquer: `Qual broca usar em concreto?`
3. Deixe a janela do PowerShell grande e com fonte legível. Tire cada print com **Win + Shift + S** (recorte de
   janela) e salve como `print1-confirmado.png`, `print2-ocupado.png` e `print3-cancelado.png`.
4. Antes de cada print, digite `nova` para começar uma conversa limpa. Se quiser a tela vazia, rode `cls` e abra o
   agente de novo.

Em todos os prints, confira a linha `(horário entendido: ... · fonte: IA)`. Se aparecer `fonte: regra (IA
indisponível)`, o Ollama não respondeu: volte ao passo 1.

### Print 1 — agendamento confirmado com "S"

| Você digita | O agente mostra |
|---|---|
| `Quero reservar a furadeira para retirar às 2 da tarde` | `horário entendido: 14h · fonte: IA` → "o horário 14h está livre" → resumo da equipe |
| `S` (na pergunta "Confirmar agendamento? (S/N)") | `(salvo em agendamentos.txt)` e "Reserva confirmada para as 14h" |

Depois, abra o arquivo e deixe-o visível ao lado do terminal no print:

```powershell
notepad agendamentos.txt
```

### Print 2 — horário ocupado ou inexistente

| Você digita | O agente mostra |
|---|---|
| `Dá pra reservar para as 15h?` | "O horário 15h não está disponível. Os horários livres para retirada são: 08h, 10h, 14h, 16h." e "tentativa 2 de 3" |
| `às 11h` | o mesmo aviso e "tentativa 3 de 3" |
| `às 9h` | "Não consegui encontrar um horário válido depois de 3 tentativas. Desculpe o transtorno!..." |

Esse print mostra de uma vez a validação (critério 5) e o limite de 3 tentativas (critério 4).

### Print 3 — agendamento cancelado com "N"

| Você digita | O agente mostra |
|---|---|
| `reservar` | "Para qual horário você quer reservar a retirada?" |
| `às 16h` | "o horário 16h está livre" e o resumo da equipe |
| `N` | "A equipe não confirmou a reserva, então nada foi salvo." |

Abra o `agendamentos.txt` de novo e mostre que só existe a linha do print 1.

### Antes de entregar

- [ ] Os 3 prints mostram a pergunta "Confirmar agendamento? (S/N)" (prints 1 e 3) e a lista de livres (print 2).
- [ ] A linha `fonte: IA` aparece nos prints.
- [ ] Apague o `agendamentos.txt` de teste se não quiser entregá-lo (ele não vai para o git).

Depois dos prints, siga para o vídeo: [`ROTEIRO-VIDEO.md`](ROTEIRO-VIDEO.md).
