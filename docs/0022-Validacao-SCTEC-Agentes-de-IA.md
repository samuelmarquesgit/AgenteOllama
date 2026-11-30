# 0022 — Validação do projeto SCTEC: o Tork no lugar da Auto Fácil

> **Última atualização:** 2026-11-29 · **Base:** documento "SCTEC Aperfeiçoar — Agentes de IA — Situação de
> Aprendizagem (Projeto Avaliativo)", com as mesmas seções, requisitos e critérios, aplicados ao ToolExpert AI (Tork) v0.6.
>
> 🔴 **Prazo registrado no [`0001`](0001-Contexto.md):** extensão até **30/11/2026 22:00**. Confirmar com o docente
> se vale para esta entrega.

## Situação em 30/11/2026 (v0.7.0)

✅ **Código pronto e testado** (critérios 1 a 6): `app/reserva.py` + `agente.py`, 48 testes novos, no `main` desde o
PR #10. ✅ LEIA-ME de 1 página e fluxo em [`docs/entrega/`](entrega/). ✅ Modelo real testado: **11/12 (92%)**,
0,2 s por frase (SC-11). ✅ Prints e vídeo prontos ([`entrega/PRINTS.md`](entrega/PRINTS.md); link do vídeo no
`README.md`). **Falta:** a tag `v0.7.0` (SC-16) e entregar ao docente (SC-17). Passo a passo: [`entrega/PASSO-A-PASSO-TESTES.md`](entrega/PASSO-A-PASSO-TESTES.md) (modelo, teste real e prints), [`entrega/ROTEIRO-VIDEO.md`](entrega/ROTEIRO-VIDEO.md) (vídeo) e [`0024`](0024-Kanban-GitHub.md) (commit, PR e tag pelo Kanban).

## Resumo (análise de 29/11, antes da v0.7.0)

O Tork vai **muito além** do desafio da Auto Fácil em banco, guardrails, testes e interface. Mesmo assim, **ele ainda
não cumpre o fluxo que a rubrica avalia**: o LLM extrair um dado do pedido, uma ferramenta `ver_horarios_livres()`,
a confirmação **da equipe** (S/N) com resumo, a gravação em `agendamentos.txt` e o limite de **3** tentativas. Também
faltam as entregas: LEIA-ME de 1 página, 3 prints e o vídeo.

**Recomendação:** criar dentro do Tork o fluxo **F-RESERVA**, para reservar um produto e retirá-lo na loja em um
horário. Ele reproduz o desafio passo a passo sem perder o tema da loja de ferramentas.

| | Nota estimada |
|---|---|
| Hoje (sem mudanças) | **3,5 a 5,25** de 10 (depende do quanto o docente aceitar como equivalente) |
| Com as tasks deste documento | **10** de 10 (todos os critérios atendidos literalmente) |

---

## 1. Contextualização

A loja de ferramentas **ToolExpert** recebe muitas mensagens de clientes. Elas trazem dúvidas técnicas (qual broca
usar, diferença entre furadeira e parafusadeira), perguntas comerciais (preço, estoque, horário, pagamento) e pedidos
de **reserva de produto para retirada na loja**. Hoje um atendente lê cada mensagem, consulta o catálogo e os horários
e responde, o que toma muito tempo.

O dono da loja quer um assistente com Inteligência Artificial, o **Tork**, que entenda o pedido do cliente e ajude a
reservar o horário de retirada. A regra é a mesma da Auto Fácil: **a reserva só pode ser salva depois que uma pessoa
da equipe confirmar.**

O protótipo usa apenas ferramentas gratuitas e livres.

## 2. Desafio

Criar um agente de IA em Python, que funcione no terminal, e faça o seguinte:

| # | Desafio (adaptado ao Tork) | Situação hoje | Falta |
|---|----------------------------|---------------|-------|
| 1 | Recebe a mensagem do cliente (ex.: "Quero reservar a furadeira para retirar às 14h") | ✅ `agente.py` (terminal) e `/chat` (web) recebem mensagens | Reconhecer a intenção **reserva** |
| 2 | Usa um LLM para descobrir **qual horário** o cliente pediu | ❌ O LLM responde perguntas novas (`app/agente.py`), classifica risco (G27) e reescreve o contexto, mas não extrai horário | Função `extrair_horario()` com o Ollama |
| 3 | Usa a ferramenta simulada `ver_horarios_livres()`, que devolve uma lista fixa (ex.: 08h, 10h, 14h, 16h) | ❌ Não existe. O agente consulta o banco (catálogo, loja), mas sem essa função | Criar a função e usá-la no fluxo |
| 4 | Valida: se o horário não estiver na lista, avisa e mostra os horários livres | 🟡 Existe validação parecida no catálogo (marca inexistente → equivalentes; G20 voltagem) | Validação do horário com a lista |
| 5 | Antes de salvar, pergunta à **equipe**: "Confirmar agendamento? (S/N)". Só salva em `agendamentos.txt` com S | 🟡 O F-HUMANO mostra um resumo e só grava com "sim", mas quem confirma é o **cliente** (consentimento G23) e grava no banco | Confirmação da equipe + arquivo `agendamentos.txt` |
| 6 | No máximo **3 tentativas**; depois encerra com mensagem educada | 🟡 Os fluxos têm `MAX_TENTATIVAS = 2` (`app/fluxos.py`) e mensagens amigáveis | 3 tentativas no F-RESERVA |

## 3. Resultados esperados (entrega)

| # | Entrega | Situação | Falta |
|---|---------|----------|-------|
| 1 | Arquivo do código `agente.py` | ✅ F-RESERVA comentado parte a parte (`agente.py` + `app/reserva.py`) | — |
| 2 | LEIA-ME de **1 página** (instalação, desenho do fluxo, 3 limites) | ✅ `docs/entrega/LEIA-ME.pdf` (também `.odt` e `.docx`) | — |
| 3 | 3 prints: (1) confirmado com S; (2) horário ocupado ou inexistente; (3) cancelado com N | ✅ `docs/entrega/0006.png`, `0007.png` e `0008.png` (índice em `entrega/PRINTS.md`) | — |
| 4 | Vídeo de até 5 min com o agente funcionando e a explicação de como foi feito | ✅ Gravado; link na seção "Video" do `README.md` | Conferir se o link abre para o docente |

## 4. Requisitos da aplicação

### Requisitos obrigatórios

| RQ | Requisito | Como o Tork atende hoje | Status | Falta |
|----|-----------|-------------------------|:------:|-------|
| RQ01 | LLM gratuito e livre para entender o horário pedido | Ollama local com `llama3.2` (gratuito, mas com a *Llama Community License*, que **não é licença livre**) | 🟡 | Usar `qwen2.5:1.5b` (Apache 2.0) na extração do horário |
| RQ02 | 1 ferramenta simulada `ver_horarios_livres()` | Consultas reais ao banco (`app/intencoes.py`) | ❌ | Criar a função |
| RQ03 | Validar se o horário existe na lista de livres | Validações de catálogo (equivalentes, voltagem) | ❌ | Validar o horário |
| RQ04 | Confirmação humana (S/N) antes de salvar | Consentimento do cliente no F-HUMANO (G23) | 🟡 | Confirmação da equipe com resumo |
| RQ05 | Máximo de 3 tentativas e mensagem amigável quando algo der errado | 2 tentativas nos fluxos; mensagens claras com o Ollama fora do ar (RT-010) | 🟡 | 3 tentativas |
| RQ06 | Código com comentários explicando cada parte | `app/` tem docstrings; o `agente.py` da raiz quase não tem | 🟡 | Comentar o `agente.py` e o F-RESERVA bloco a bloco |

### Ferramentas gratuitas e livres

| Pedido no documento | Usado no projeto | Ação |
|---------------------|------------------|------|
| Python 3 | Python 3.12+ ✅ | — |
| Thonny ou VSCodium | VS Code | Aceitável; citar no LEIA-ME |
| Ollama + `qwen2.5:1.5b` (Apache 2.0) | Ollama + `llama3.2` | `ollama pull qwen2.5:1.5b` e `OLLAMA_MODELO=qwen2.5:1.5b` no `.env`, ou um modelo só para a extração |
| Biblioteca `ollama` | ✅ em `requirements.txt` | — |
| LibreOffice Writer | — | Escrever o LEIA-ME nele |
| draw.io | Fluxograma em Mermaid (`0019`) | Redesenhar o fluxo do F-RESERVA no draw.io (ou exportar o Mermaid da seção 8) |
| OBS Studio | — | Gravar o vídeo |

> O Tork também usa FastAPI, SQLite e uma interface web, todos gratuitos. O desafio diz que "não é preciso criar
> telas, site ou banco de dados", o que não proíbe tê-los. **A demonstração avaliada deve acontecer no terminal.**

## 5. Roteiro da aplicação

| Etapa | Descrição (adaptada) | Status |
|-------|----------------------|:------:|
| 1 | Instalar Python, editor e Ollama; `ollama pull qwen2.5:1.5b` | 🟡 falta o modelo |
| 2 | Testar a IA: enviar "Olá" e mostrar a resposta | ✅ (feito no protótipo de 17/11) |
| 3 | Criar `ver_horarios_livres()` | ❌ |
| 4 | Juntar IA e ferramenta: o modelo responde **somente** o horário citado ("14h") e o código confere na lista | ❌ |
| 5 | Confirmação humana: mostrar o resumo, perguntar "Confirmar agendamento? (S/N)" e salvar em `agendamentos.txt` só com S | ❌ |
| 6 | Limite de 3 tentativas e mensagens de erro amigáveis | 🟡 |
| 7 | Testar e tirar os 3 prints | ❌ |
| 8 | Escrever o LEIA-ME com o fluxo e os 3 limites | ❌ |
| 9 | Gravar o vídeo (até 5 min) e entregar | ❌ |

## 6. Critérios de avaliação

A nota vai de 0 a 10. Os pesos abaixo somam 10.

| Nº | Critério | Máx. | Situação hoje | Nota hoje (estimada) | Para nota máxima |
|----|----------|:----:|---------------|:--------------------:|------------------|
| 1 | Agente funcionando com LLM, identificando o horário | 1,5 | Usa LLM, mas não para extrair horário | 0 a 0,75 | LLM extrai o horário de forma confiável |
| 2 | Ferramenta simulada `ver_horarios_livres()` usada pelo agente | 1,0 | Consulta o banco, sem a função pedida | 0,5 a 1,0 | Criar e chamar a função |
| 3 | Código comentado | 0,5 | `app/` comentado; `agente.py` quase sem comentários | 0,5 | Comentar o `agente.py` |
| 4 | Controle de execução: 3 tentativas + mensagens amigáveis | 1,0 | 2 tentativas + mensagens amigáveis | 0,5 | 3 tentativas |
| 5 | Valida o horário e mostra os livres | 1,0 | Validação equivalente no catálogo | 0 a 1,0 | Validar horário e listar os livres |
| 6 | Confirmação humana: resumo + só salva com S | 1,5 | Resumo + só grava com "sim", mas confirmado pelo cliente | 1,0 a 1,5 | Equipe confirma S/N com resumo |
| 7 | 3 prints dos testes | 1,5 | Nenhum | 0 | Os 3 prints |
| 8 | LEIA-ME (instalação, fluxo, limites) + vídeo de até 5 min | 2,0 | Nenhum | 0 | Os dois completos |
| | **Total** | **10** | | **3,5 a 5,25** | **10** |

> ⚠️ **Plágio = nota 0.** O documento permite usar outras soluções como base, mas não copiar. O projeto teve
> colaboradores e assistência de IA (registrada no [`0017`](0017-Registro-de-Prompts.md)). Na apresentação, **você
> precisa conseguir explicar cada parte do F-RESERVA com suas palavras**. Declare o uso de IA se o docente pedir.

## 7. Tasks pendentes

Em ordem de execução. As estimativas são de uma pessoa.

### Código (critérios 1–6)

- [x] **SC-01** · `ollama pull qwen2.5:1.5b` e testar o "Olá" com ele (15 min). Evidência: `entrega/0001.png` e `0002.png`
- [x] **SC-02** · Criar `ver_horarios_livres()` com uma lista fixa de horários de retirada (`["08h", "10h", "14h", "16h"]`) (10 min)
- [x] **SC-03** · Criar `extrair_horario(mensagem)`: prompt pedindo **só** o horário no formato `HHh`, ou `NENHUM`; `temperature=0`; normalizar a saída do modelo ("14:00", "às 14", "2 da tarde" → `14h`) (1 h)
- [x] **SC-04** · Detectar a intenção de reserva ("reservar", "agendar", "retirar") e abrir o F-RESERVA no `agente.py` (30 min)
- [x] **SC-05** · Validar o horário contra `ver_horarios_livres()`; se não estiver na lista, avisar e mostrar os livres (20 min)
- [x] **SC-06** · Controle de 3 tentativas no F-RESERVA, com mensagem educada no fim; tratar o Ollama fora do ar e a resposta vazia do modelo (30 min)
- [x] **SC-07** · Mostrar o resumo (produto, se citado, horário, data e hora do pedido) e perguntar à equipe "Confirmar agendamento? (S/N)" (20 min)
- [x] **SC-08** · Com S, gravar uma linha em `agendamentos.txt` (data, horário, resumo); com N, cancelar sem gravar. Pôr `agendamentos.txt` no `.gitignore` (20 min)
- [x] **SC-09** · Comentar o `agente.py` bloco a bloco: o que cada parte faz e por quê (30 min)
- [x] **SC-10** · Testes automáticos do F-RESERVA com o Ollama falso do `conftest.py`: horário livre, ocupado, inexistente, S, N, 3 tentativas (1 h)
- [x] **SC-11** · Testar com o modelo real 10 frases diferentes e anotar os acertos (é a prova do critério 1) (30 min). **Resultado (30/11):** `qwen2.5:1.5b` acertou **11/12 (92%)**, 0,2 s por frase; o `llama3.2` teve o mesmo placar. O erro foi o mesmo nos dois modelos: "às quatro da tarde" virou 14h (esperado 16h). O horário errado continua passando pela validação e pela confirmação da equipe. Evidência: `entrega/0003.png` e `0004.png`

### Entregas (critérios 7–8)

- [x] **SC-12** · Tirar os 3 prints no terminal: confirmado com S, horário ocupado ou inexistente, cancelado com N (15 min). Evidência: `entrega/0006.png` (S, gravado em `agendamentos.txt`), `0007.png` (15h, 11h e 09h ocupados → 3 tentativas) e `0008.png` (N, nada salvo)
- [x] **SC-13** · Desenhar o fluxo no draw.io (seção 8) e exportar em PNG (30 min)
- [x] **SC-14** · Escrever o LEIA-ME de 1 página no LibreOffice: instalação e execução, desenho do fluxo e 3 limites (seção 9). Exportar em PDF (1 h)
- [x] **SC-15** · Ensaiar e gravar o vídeo de até 5 min no OBS (roteiro na seção 10). Conferir a duração (1 h). Link na seção "Video" do `README.md`
- [ ] **SC-16** · Commit em branch `feat/f-reserva-sctec`, PR, merge e tag `v0.7.0` (o `CHANGELOG.md` já está atualizado) (30 min). Commits e PR feitos (PR #10, branch `feat/v0.7.0-sctec`, mergeado); **falta a tag `v0.7.0`**
- [ ] **SC-17** · Entregar ao docente: `agente.py`, LEIA-ME, 3 prints e vídeo

**Total estimado:** cerca de 9 h.

### Pendências antigas que não afetam esta nota

Revisão humana das FAQs (P1.7), F-ESCOLHA, Cloudflare Tunnel e o plano `0007` continuam no backlog. O link do Google
Docs no `README.md` (modificado e não commitado) ainda precisa de decisão antes do próximo commit.

## 8. Desenho do fluxo (F-RESERVA)

```mermaid
flowchart TD
    A[Mensagem do cliente] --> B{É pedido de reserva?}
    B -- não --> T[Tork responde normalmente: FAQ, catálogo, loja ou IA]
    B -- sim --> C[LLM qwen2.5:1.5b extrai o horário]
    C --> D[Ferramenta ver_horarios_livres]
    D --> E{Horário está na lista?}
    E -- não --> F[Avisa e mostra os horários livres]
    F --> G{Usou 3 tentativas?}
    G -- não --> A
    G -- sim --> H[Encerra com mensagem educada]
    E -- sim --> I[Mostra o resumo da reserva]
    I --> J{Equipe confirma? S/N}
    J -- S --> K[Salva em agendamentos.txt]
    J -- N --> L[Cancela sem salvar]
```

Versão curta para o LEIA-ME: **mensagem → LLM → ferramenta → validação → confirmação → salvar**.

## 9. Três limites do agente (para o LEIA-ME)

1. **O LLM pode errar o horário.** Modelos pequenos (1,5B) às vezes confundem "2 da tarde", "meio-dia" ou dois
   horários na mesma frase. Por isso o código valida a saída e a equipe confirma antes de salvar.
2. **Os horários são simulados.** `ver_horarios_livres()` devolve uma lista fixa: ela não sabe o dia, não bloqueia
   um horário depois de reservado e não consulta o estoque real do produto.
3. **Não fecha venda nem informa preço pela IA.** Preço, estoque e pagamento vêm só do banco (catálogo fictício),
   e perguntas de segurança fora da base são encaminhadas a um atendente (G26/G27). O agente não processa pagamento
   nem confirma a disponibilidade real do produto.

## 10. Roteiro do vídeo (até 5 min)

| Tempo | Parte | O que mostrar |
|-------|-------|---------------|
| 0:00–0:30 | O problema | A loja recebe muitas mensagens; o atendente perde tempo; a regra da confirmação humana |
| 0:30–1:30 | O fluxo | O desenho do draw.io, explicado com suas palavras |
| 1:30–4:00 | Os 3 testes | No terminal: reserva confirmada com S, horário ocupado ou inexistente (com a lista de livres e as 3 tentativas), cancelada com N; abrir o `agendamentos.txt` |
| 4:00–5:00 | Limites e melhorias | Os 3 limites; o que o Tork já tem além do pedido (banco, guardrails, cerca de 700 testes, chat web) e o que você melhoraria |

> Deixe o Ollama aquecido antes de gravar (uma pergunta de teste) para a primeira resposta não demorar.

## 11. Riscos e perguntas ao docente

| Risco | Mitigação |
|-------|-----------|
| O docente exigir o cenário da Auto Fácil | Perguntar antes. Se exigir, o F-RESERVA vira um `agente.py` separado com o mesmo código, trocando só os textos |
| O `llama3.2` não ser aceito como "livre" | Usar `qwen2.5:1.5b` (Apache 2.0) ao menos na extração do horário (SC-01, SC-03) |
| O projeto enorme confundir a avaliação | No vídeo e no LEIA-ME, focar no F-RESERVA; o resto aparece como "além do pedido" |
| "Cada aluno deverá entregar" vs. projeto em equipe | Confirmar se a entrega é individual; cada pessoa precisa explicar o próprio código |
| O modelo de 1,5B errar o horário ao vivo | Normalizar a saída (SC-03), testar 10 frases (SC-11) e ter o vídeo gravado como reserva |
| Prazo | Fazer primeiro SC-01 a SC-09 e SC-12 (critérios 1–7), depois o LEIA-ME e o vídeo |

**Perguntas a confirmar:**

1. ~~Posso apresentar o Tork (loja de ferramentas) no lugar da Auto Fácil?~~ **Sim** (confirmado em 29/11; a Auto Fácil fica para outro dia).
2. O prazo desta entrega é o mesmo de 30/11 22:00?
3. A entrega é individual ou em grupo?
4. O vídeo e o LEIA-ME vão por qual canal (AVA, e-mail, link do repositório)?
