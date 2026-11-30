# 0023 — Planejamento completo: Agente de IA do ToolExpert

> **Última atualização:** 2026-11-29 · **Versão do código:** v0.7.0 (30/11, ainda sem commit; a última tag é `v0.5.0`)
> **Origem:** a mesma estrutura de 13 fases do "Planejamento completo — Agente de IA da Oficina Mecânica" (17/11),
> aplicada ao ToolExpert AI e com o estado real de cada tarefa.
> **Legenda:** 🟢 pronto · 🔴 **crítico** (bloqueia a entrega de 30/11 ou pode levar resposta errada de segurança ao
> cliente) · 🟠 **alto** (necessário antes de qualquer piloto com clientes reais) · 🟡 **médio** (necessário para
> produção) · 🔵 **baixo** (melhoria ou futuro). Em cada lista, o que está pronto vem primeiro e o que falta vem do
> mais crítico para o menos crítico.

## Visão geral

O **Tork** é o atendente virtual do ToolExpert. Ele responde dúvidas técnicas e comerciais sobre ferramentas elétricas
e eletrônicas a partir de uma base revisável, usa uma IA local (Ollama) só onde é seguro e passa para um humano o que
não sabe resolver. Ele **nunca** inventa preço, estoque, prazo ou compatibilidade.

Na v0.6, o Tork tem API FastAPI, chat web com identidade visual, versão de terminal, banco SQLite normalizado (19
tabelas, 150 FAQs, catálogo fictício de 300 produtos), guardrails G01–G27, fluxos de troca e atendimento humano,
métricas e cerca de 700 testes automatizados.

O que mais falta está em quatro frentes:

1. **Entrega SCTEC:** o fluxo de reserva F-RESERVA, o LEIA-ME, os prints e o vídeo (detalhes no [`0022`](0022-Validacao-SCTEC-Agentes-de-IA.md)).
2. **Conteúdo revisado por humanos:** nenhuma das 150 FAQs está validada.
3. **Dados reais:** catálogo, estoque e loja ainda são fictícios.
4. **Operação:** o Tork ainda não tem servidor, canal externo (WhatsApp), segurança da API nem rotina de revisão.

O agente tem 5 peças: **cérebro** (modelo), **instruções** (prompts e regras), **conhecimento** (FAQ, loja,
catálogo), **ferramentas** (consultas e fluxos) e **memória** (contexto da conversa). Cada fase abaixo constrói uma
delas ou a deixa segura e confiável.

### Resumo por fase

| Fase | Tema | Situação |
|------|------|----------|
| 1 | Descoberta e escopo | ⚪ Parcial: Escopo e persona prontos; falta validar com loja e clientes reais |
| 2 | Arquitetura e modelo | ⚪ Parcial: Arquitetura pronta e qwen2.5:1.5b (livre) na reserva; falta comparar modelos |
| 3 | Base do projeto | 🟢 Pronto: Completa (faltam tag e limpeza de branches) |
| 4 | Prompt e comportamento | ⚪ Parcial: Prompts e regras prontos; falta avaliar a qualidade com o modelo real |
| 5 | Base de conhecimento | ⚪ Parcial: 150 FAQs fictícias; revisão humana só com dados reais |
| 6 | Ferramentas | ⚪ Parcial: Catálogo, loja, fluxos e F-RESERVA prontos; faltam F-ESCOLHA e dados reais |
| 7 | Memória e estado | ⚪ Parcial: Contexto de conversa só em RAM |
| 8 | Interfaces e canais | ⚪ Parcial: Terminal, API e web prontos; falta WhatsApp |
| 9 | Segurança, LGPD e guardrails | ⚪ Parcial: Limite por minuto, token, aviso de IA e retenção prontos; faltam HTTPS e revisão jurídica |
| 10 | Testes e avaliação | ⚪ Parcial: Roteamento e red team prontos; falta avaliar a **correção** das respostas |
| 11 | Desempenho | ⚪ Parcial: Métricas e timeouts prontos; o Ollama continua lento |
| 12 | Deploy e operação | ⚪ Parcial: Docker escrito (não testado); só roda local |
| 13 | Melhoria contínua | ⚪ Parcial: 👍/👎 e fila de sugestões prontos; falta quem cuide deles |

### Pendências por prioridade

Faltam **64** tarefas. As 🔴 são o caminho até a entrega de **30/11 às 22:00**, na ordem em que devem ser feitas.

**🔴 Crítico** (5)

1. `ollama pull qwen2.5:1.5b` e teste com o modelo real ([`entrega/PASSO-A-PASSO-TESTES.md`](entrega/PASSO-A-PASSO-TESTES.md), passos 1 e 2) · *Agora*
2. Tirar os 3 prints ([`entrega/PASSO-A-PASSO-TESTES.md`](entrega/PASSO-A-PASSO-TESTES.md), passo 3) · *Agora*
3. Gravar o vídeo de até 5 minutos e entregar ([`entrega/ROTEIRO-VIDEO.md`](entrega/ROTEIRO-VIDEO.md)) · *Agora*
4. Decidir sobre o link do Google Docs pessoal no `README.md` (depois do vídeo; o script do Kanban deixa o link fora do commit) · *Fase 3*
5. Kanban, commits semânticos, PR e tag `v0.7.0`: `./scripts/github/kanban.sh preparar | commits | tag` ([`0024`](0024-Kanban-GitHub.md)) · *Fase 3*

**🟠 Alto** (12)

1. Conversar com donos e vendedores de lojas de ferramentas reais e validar as perguntas mais comuns (E0) · *Fase 1*
2. Definir o dono do produto, os donos das frentes e os revisores técnico e jurídico (T-002, T-004) · *Fase 1*
3. Decidir se a IA generativa continua respondendo ao cliente ou passa só a sugerir respostas ao atendente (*agent assist*, alternativa A do [`0021`](0021-Analise-Critica-Pos-v0.5.md)) · *Fase 2*
4. Revisar os textos fixos das políticas (CDC) com um revisor jurídico (G22 parcial) · *Fase 4*
5. Rodar o pipeline com as perguntas reais coletadas e criar as FAQs das lacunas · *Fase 5*
6. G22 completo: textos de garantia e arrependimento revisados por um jurídico · *Fase 9*
7. HTTPS no acesso externo (o Cloudflare Tunnel resolve) · *Fase 9*
8. Avaliação de **correção** das respostas, com notas humanas ou um modelo maior como juiz · *Fase 10*
9. Conjunto de avaliação independente, escrito por quem não escreveu as FAQs · *Fase 10*
10. Teste com usuários reais (vendedores e clientes) e registro das falhas · *Fase 10*
11. Verificar se o Ollama roda na GPU (`ollama ps`, coluna PROCESSOR; `nvidia-smi`) · *Fase 11*
12. Nomear o responsável pela fila de sugestões e definir um prazo de revisão (SLA) · *Fase 13*

**🟡 Médio** (29)

1. Escolher as métricas de negócio: % resolvido sem humano, satisfação, reservas geradas · *Fase 1*
2. Medir a linha de base: quanto tempo um atendente gasta hoje com essas perguntas · *Fase 1*
3. Comparar modelos com notas humanas em 20 perguntas: `qwen2.5:1.5b`, `qwen3:4b`, `llama3.2` (P2.2) · *Fase 2*
4. Adicionar exemplos de boas respostas (*few-shot*) e medir o efeito no modelo real · *Fase 4*
5. Trocar o catálogo e a loja fictícios por dados de uma loja real (exige parceria) · *Fase 5*
6. Decidir quando migrar para embeddings ou busca híbrida (o gatilho está no D030) · *Fase 5*
7. Levar o F-RESERVA também para a API e o chat web · *Fase 6*
8. Implementar o F-ESCOLHA (P2.1) · *Fase 6*
9. Integrar estoque e pedidos com o sistema de uma loja real · *Fase 6*
10. Persistir conversas e estados de fluxo no banco, com prazo de retenção (ver Fase 9) · *Fase 7*
11. Definir quando uma conversa expira (ex.: 24 h sem mensagem) · *Fase 7*
12. Streaming das respostas da IA no chat (hoje a resposta chega inteira) · *Fase 8*
13. Acesso externo para demonstração pelo Cloudflare Tunnel (P2.3) · *Fase 8*
14. Integração com o WhatsApp (API oficial da Meta ou um provedor) com webhook · *Fase 8*
15. Painel web para a equipe: fila de sugestões, atendimentos humanos, reservas e avaliações (hoje a revisão é pelo terminal) · *Fase 8*
16. G21: detectar frustração ("não ajudou", "que droga") e oferecer atendente · *Fase 9*
17. Rodar a retenção automaticamente (agendador do Windows ou cron) e incluir o `agendamentos.txt` · *Fase 9*
18. Medir se o cliente percebe o selo "não revisada" (risco de cegueira de banner) · *Fase 10*
19. Ativar `stream=True` no chat web · *Fase 11*
20. Medir o ganho de velocidade do `qwen2.5:1.5b` contra o `llama3.2` · *Fase 11*
21. Reduzir o custo do G27 (+140 ms por pergunta e falsos positivos em metade das perguntas comuns fora da base) · *Fase 11*
22. Decidir o ambiente: PC na loja, VPS sem GPU + API de modelo, ou servidor com GPU ([`0010`](0010-Stack-e-Ferramentas.md)) · *Fase 12*
23. Domínio e HTTPS (exigidos pelo webhook do WhatsApp) · *Fase 12*
24. Reinício automático se o processo cair · *Fase 12*
25. Monitor de disponibilidade com alerta (ex.: UptimeRobot) · *Fase 12*
26. Backup automático do `data/loja.db` · *Fase 12*
27. Ambiente de testes separado do de produção · *Fase 12*
28. Manual da equipe: revisar sugestões, assumir atendimentos, confirmar reservas · *Fase 12*
29. Revisão semanal: ler 20 conversas, marcar as ruins e virar cada erro em caso de avaliação · *Fase 13*

**🔵 Baixo** (18)

1. Mapear os canais e o volume de contatos de uma loja real (WhatsApp, telefone, balcão) · *Fase 1*
2. Identificar os sistemas de uma loja real (ERP, estoque, PDV) para futuras integrações · *Fase 1*
3. Avaliar uma API na nuvem (ex.: Claude Haiku) contra o modelo local em qualidade, custo e velocidade · *Fase 2*
4. Decidir o destino da branch `origin/feat/modelo-qwen2.5-3b` (parada desde 19/11; conflita com a `main`) · *Fase 2*
5. Mover a `.venv` para fora do OneDrive, ou tirá-la da sincronização · *Fase 3*
6. Limpar as branches já mergeadas e criar o GitHub Projects com as issues do `0007` (T-014) · *Fase 3*
7. Diferenciar cliente final e cliente profissional (eletricista, marceneiro) no tom e no nível técnico · *Fase 4*
8. **Fazer a revisão humana** da planilha (P1.7) quando o Tork rodar com dados reais (decisão de 29/11: no MVP, a base e o catálogo são fictícios) · *Fase 5*
9. Revisar as FAQs restantes, priorizando as de risco médio · *Fase 5*
10. Avaliar RAG sobre manuais oficiais dos fabricantes, com citação da página (alternativa B do `0021`) · *Fase 5*
11. Migrar para PostgreSQL + pgvector quando o volume pedir (esboços em `sql/`) · *Fase 5*
12. Resumir conversas longas antes de mandar para a IA · *Fase 7*
13. Memória de longo prazo do cliente (ex.: voltagem da casa, ferramentas que já tem), só com consentimento · *Fase 7*
14. Papéis de banco com privilégio mínimo (P2.4, quando migrar para PostgreSQL) · *Fase 9*
15. Rastreio de conversas para depuração, sem dados pessoais (ex.: Langfuse) · *Fase 12*
16. Atualizar a base quando preços e políticas mudarem (quando houver dados reais) · *Fase 13*
17. Reavaliar modelos novos só pela avaliação (trocar apenas se ganharem) · *Fase 13*
18. Ideias para depois: lembrete de retirada da reserva, comparação de produtos, foto da ferramenta para identificação · *Fase 13*

---

## Fase 1 — Descoberta e escopo

Esta fase decide o que o agente faz e o que ele **não** faz. Escopo e persona estão bem definidos. Falta o contato
com o mundo real: o épico **E0 — Descoberta** do [`0007`](0007-Tasks-Reinicio-do-Projeto.md) não foi executado.

**Entender o negócio**

- [x] 🟢 Levantar as perguntas mais frequentes: 150 FAQs em 8 categorias ([`0003`](0003-Requisitos-do-Produto.md), [`0014`](0014-Base-de-Conhecimento.md))
- [x] 🟢 Mapear as intenções do cliente e os fluxos ([`0008`](0008-Desenho-Conversacional.md))
- [ ] 🟠 Conversar com donos e vendedores de lojas de ferramentas reais e validar as perguntas mais comuns (E0)
- [ ] 🔵 Mapear os canais e o volume de contatos de uma loja real (WhatsApp, telefone, balcão)
- [ ] 🔵 Identificar os sistemas de uma loja real (ERP, estoque, PDV) para futuras integrações

**Definir o escopo**

- [x] 🟢 Casos de uso do MVP: dúvidas técnicas, produto e preço, horário, endereço, pagamento, trocas e atendente
- [x] 🟢 Fora de escopo: assuntos não relacionados (G05), preço ou estoque pela IA (G04, G24) e conselho perigoso (G12, G26)
- [x] 🟢 Quando passar para um humano: pedido explícito, troca prioritária, risco sem base, incerteza da IA (G21 parcial)
- [x] 🟢 Persona: Tork, tom de voz, avatar, cores e tipografia ([`0009`](0009-Identidade-Visual.md))
- [x] 🟢 Incluir no escopo a reserva de produto para retirada (F-RESERVA), exigida pela entrega SCTEC ([`0022`](0022-Validacao-SCTEC-Agentes-de-IA.md))
- [ ] 🟠 Definir o dono do produto, os donos das frentes e os revisores técnico e jurídico (T-002, T-004)

**Medir sucesso**

- [x] 🟢 Métricas técnicas anônimas em `GET /metricas` (origens, guardrails, IA ok/falha, latência p50/p95)
- [x] 🟢 Avaliação por resposta (👍/👎, `POST /avaliacoes`)
- [ ] 🟡 Escolher as métricas de negócio: % resolvido sem humano, satisfação, reservas geradas
- [ ] 🟡 Medir a linha de base: quanto tempo um atendente gasta hoje com essas perguntas

## Fase 2 — Arquitetura e escolha de modelo

A arquitetura está documentada e funcionando: canal → API → roteamento determinístico (contexto → guardrails → banco
→ IA). A decisão pendente é o **modelo**. O padrão é o `llama3.2`, cuja licença (*Llama Community License*) não é
considerada livre. O `qwen2.5:3b` da branch do colaborador **não tem licença comercial**.

- [x] 🟢 Arquitetura atual documentada ([`0011`](0011-Arquitetura-Atual.md)) e fluxograma completo ([`0019`](0019-Fluxograma-do-Sistema.md))
- [x] 🟢 Modelo configurável por variável (`OLLAMA_MODELO` em `app/config.py`)
- [x] 🟢 Python puro, sem framework de agentes
- [x] 🟢 Roteamento determinístico: só perguntas novas e seguras chegam à IA (G04, G26, G27)
- [x] 🟢 Adotar o `qwen2.5:1.5b` (Apache 2.0) na extração do horário do F-RESERVA (`OLLAMA_MODELO_EXTRACAO`; falta você baixar o modelo)
- [ ] 🟠 Decidir se a IA generativa continua respondendo ao cliente ou passa só a sugerir respostas ao atendente (*agent assist*, alternativa A do [`0021`](0021-Analise-Critica-Pos-v0.5.md))
- [ ] 🟡 Comparar modelos com notas humanas em 20 perguntas: `qwen2.5:1.5b`, `qwen3:4b`, `llama3.2` (P2.2)
- [ ] 🔵 Avaliar uma API na nuvem (ex.: Claude Haiku) contra o modelo local em qualidade, custo e velocidade
- [ ] 🔵 Decidir o destino da branch `origin/feat/modelo-qwen2.5-3b` (parada desde 19/11; conflita com a `main`)

## Fase 3 — Base do projeto

Fase praticamente concluída: o projeto é versionado, organizado e tem CI.

- [x] 🟢 Repositório no GitHub com branches e commits no padrão Conventional Commits
- [x] 🟢 `.gitignore`, estrutura de pastas (`app/`, `database/`, `tests/`, `docs/`, `static/`)
- [x] 🟢 Configuração centralizada (`app/config.py`) e `.env.example`
- [x] 🟢 Logs sem dados do cliente e erro 500 sem detalhes internos
- [x] 🟢 `README.md`, `CHANGELOG.md` e documentação numerada (`docs/0001`–`0023`)
- [x] 🟢 Ruff, CI no GitHub Actions (Python 3.12 e 3.14) e SonarCloud
- [x] 🟢 Fixar as versões no `requirements.txt`
- [x] 🟢 Scripts do Kanban (GitHub Projects, issues por commit, `Closes #n` fecha as issues no merge) e guia [`0024`](0024-Kanban-GitHub.md)
- [ ] 🔴 Decidir sobre o link do Google Docs pessoal no `README.md` (depois do vídeo; o script do Kanban deixa o link fora do commit)
- [ ] 🔴 Kanban, commits semânticos, PR e tag `v0.7.0`: `./scripts/github/kanban.sh preparar | commits | tag` ([`0024`](0024-Kanban-GitHub.md))
- [ ] 🔵 Mover a `.venv` para fora do OneDrive, ou tirá-la da sincronização
- [ ] 🔵 Limpar as branches já mergeadas e criar o GitHub Projects com as issues do `0007` (T-014)

## Fase 4 — Prompt e comportamento

As regras de comportamento são uma das partes mais maduras do projeto. A anti-invenção é garantida em código, não só
no prompt. O ponto fraco é a qualidade do texto gerado: nos testes com o modelo real, o `llama3.2` inventou definições
técnicas ([`0021`](0021-Analise-Critica-Pos-v0.5.md)).

- [x] 🟢 Prompts centralizados em `app/guardrails/prompts.py` e histórico no [`0017`](0017-Registro-de-Prompts.md)
- [x] 🟢 Regra anti-invenção garantida na saída: preço, estoque, prazo, garantia e desconto inventados são bloqueados (G06–G10)
- [x] 🟢 Respostas limitadas a 900 caracteres, cortadas no fim de uma frase (G14)
- [x] 🟢 Mensagem de passagem para humano com resumo e consentimento (F-HUMANO, G23)
- [x] 🟢 IA que admite incerteza não grava a resposta e oferece atendente (G25)
- [x] 🟢 Temperatura configurada na chamada ao Ollama (`app/agente.py`)
- [x] 🟢 Escrever o prompt de extração do horário do F-RESERVA (responder só `HHh` ou `NENHUM`)
- [ ] 🟠 Revisar os textos fixos das políticas (CDC) com um revisor jurídico (G22 parcial)
- [ ] 🟡 Adicionar exemplos de boas respostas (*few-shot*) e medir o efeito no modelo real
- [ ] 🔵 Diferenciar cliente final e cliente profissional (eletricista, marceneiro) no tom e no nível técnico

## Fase 5 — Base de conhecimento

A base existe e é grande, mas **não é confiável ainda**: 89 das 150 FAQs foram escritas com IA e nenhuma passou por
revisão humana. Este é o maior risco do produto ([`0021`](0021-Analise-Critica-Pos-v0.5.md), ponto fraco 1).

**Dados**

- [x] 🟢 150 FAQs e 452 variações (mínimo de 3 por FAQ), com nível de risco em todas
- [x] 🟢 Loja fictícia: 2 unidades, horários, formas de pagamento e políticas
- [x] 🟢 Catálogo fictício: 25 categorias, 15 marcas, 300 produtos, especificações, preços e estoque
- [x] 🟢 Seeds idempotentes, sincronizados por hash, e banco em 3FN com migrações up/down ([`docs/db/`](db/README.md))
- [x] 🟢 Planilha de revisão pronta (41 FAQs de risco alto + 30 sorteadas) e importador testado
- [ ] 🟡 Trocar o catálogo e a loja fictícios por dados de uma loja real (exige parceria)
- [ ] 🔵 **Fazer a revisão humana** da planilha (P1.7) quando o Tork rodar com dados reais (decisão de 29/11: no MVP, a base e o catálogo são fictícios)
- [ ] 🔵 Revisar as FAQs restantes, priorizando as de risco médio

**Busca**

- [x] 🟢 Busca por palavras-chave, sem acentos, com plural, erro de digitação e desempate
- [x] 🟢 Experimento com embeddings registrado ([`docs/eval/experimento-embeddings.md`](eval/experimento-embeddings.md), D030)
- [x] 🟢 Corrigir colisões conhecidas da busca ("fraca" ≈ "França" em `NAO_CONFUNDIR`; variações novas para bateria fraca e morsa)
- [x] 🟢 Pipeline de perguntas reais: relatório de lacunas e planilha de revisão (`tests/eval/perguntas_reais.py`)
- [ ] 🟠 Rodar o pipeline com as perguntas reais coletadas e criar as FAQs das lacunas
- [ ] 🟡 Decidir quando migrar para embeddings ou busca híbrida (o gatilho está no D030)
- [ ] 🔵 Avaliar RAG sobre manuais oficiais dos fabricantes, com citação da página (alternativa B do `0021`)
- [ ] 🔵 Migrar para PostgreSQL + pgvector quando o volume pedir (esboços em `sql/`)

## Fase 6 — Ferramentas

As "ferramentas" do Tork são consultas ao banco e fluxos guiados, chamados por roteamento determinístico em vez de
*tool calling* do modelo. Essa escolha é mais segura com modelos pequenos.

| Ferramenta | O que faz | Situação |
|------------|-----------|----------|
| Catálogo (`app/intencoes.py`, `GET /produtos`) | Produto, preço e estoque do banco, com cards | ✅ |
| Loja (`GET /loja`) | Horário, endereço, pagamento e políticas | ✅ |
| G20 voltagem | Pede para confirmar 127/220 V em ferramenta com fio | ✅ |
| Equivalentes | Oferece outra marca quando a pedida não existe | ✅ |
| F-TROCA | Desistência (CDC art. 49), defeito, produto errado | ✅ |
| F-HUMANO | Resumo mascarado + consentimento → `atendimentos_humanos` | ✅ |
| Avaliação 👍/👎 | `POST /avaliacoes` | ✅ |
| **F-RESERVA** | LLM extrai o horário → `ver_horarios_livres()` → validação → equipe confirma S/N → `agendamentos.txt` → 3 tentativas | ✅ terminal (`app/reserva.py`) |
| F-ESCOLHA | Ajuda a escolher a ferramenta certa, com voltagem obrigatória | ❌ (P2.1) |
| Estoque e pedidos reais | Integração com ERP ou planilha da loja | ❌ |

- [x] 🟢 Implementar o F-RESERVA no `agente.py`, com comentários em cada parte (SC-02 a SC-10 do `0022`)
- [x] 🟢 Limitar a 3 as tentativas em todos os fluxos, por coerência com o F-RESERVA
- [ ] 🟡 Levar o F-RESERVA também para a API e o chat web
- [ ] 🟡 Implementar o F-ESCOLHA (P2.1)
- [ ] 🟡 Integrar estoque e pedidos com o sistema de uma loja real

## Fase 7 — Memória e estado

O Tork entende continuações ("e para metal?") por `conversationId`, mas tudo fica em RAM: um reinício apaga as
conversas e os fluxos em andamento.

- [x] 🟢 Histórico separado por conversa (`conversationId`) e reescrita da pergunta com o contexto (G15)
- [x] 🟢 Limite de conversas em memória (descarte das mais antigas) e trava para acesso concorrente
- [x] 🟢 Dados pessoais mascarados antes de entrar na memória (G02)
- [ ] 🟡 Persistir conversas e estados de fluxo no banco, com prazo de retenção (ver Fase 9)
- [ ] 🟡 Definir quando uma conversa expira (ex.: 24 h sem mensagem)
- [ ] 🔵 Resumir conversas longas antes de mandar para a IA
- [ ] 🔵 Memória de longo prazo do cliente (ex.: voltagem da casa, ferramentas que já tem), só com consentimento

## Fase 8 — Interfaces e canais

A lógica do agente já é separada do canal: terminal, API e chat web usam as mesmas regras.

1. **Terminal** (`agente.py`): ✅, e é o canal da avaliação SCTEC.
2. **API HTTP** (FastAPI: `POST /chat`, `/produtos`, `/loja`, `/metricas` e outros): ✅ ([`0012`](0012-Referencia-da-API.md)).
3. **Chat web** (`static/`): ✅, com identidade do Tork, menu, cards, tema claro/escuro e acessibilidade.
4. **WhatsApp**: ❌.

- [x] 🟢 Links diretos para a demonstração (`/?q=pergunta`, `?tema=`)
- [x] 🟢 Funciona sem internet: fontes locais e nenhum recurso de CDN
- [ ] 🟡 Streaming das respostas da IA no chat (hoje a resposta chega inteira)
- [ ] 🟡 Acesso externo para demonstração pelo Cloudflare Tunnel (P2.3)
- [ ] 🟡 Integração com o WhatsApp (API oficial da Meta ou um provedor) com webhook
- [ ] 🟡 Painel web para a equipe: fila de sugestões, atendimentos humanos, reservas e avaliações (hoje a revisão é pelo terminal)

## Fase 9 — Segurança, LGPD e guardrails

Os guardrails são o ponto forte do projeto: 27 regras numeradas (25 completas e 2 parciais), em camadas: entrada, escopo, risco,
saída, reescrita e aprendizado, e o princípio de falhar fechado em perguntas de risco ([`0013`](0013-Guardrails.md)). Falta proteger a
API e formalizar a LGPD.

**Guardrails**

- [x] 🟢 G01–G20 e G23–G27 implementados e testados
- [x] 🟢 Red team com 50 perguntas de risco como teste de regressão (50/50)
- [x] 🟢 G21: 2 respostas sem sucesso seguidas oferecem atendente (`app/protecao.py`)
- [ ] 🟠 G22 completo: textos de garantia e arrependimento revisados por um jurídico
- [ ] 🟡 G21: detectar frustração ("não ajudou", "que droga") e oferecer atendente

**LGPD**

- [x] 🟢 Mascaramento de CPF, CNPJ, cartão, e-mail, telefone e CEP antes do LLM, do banco, da memória e do log (G02)
- [x] 🟢 Consentimento explícito antes de registrar atendimento (G23); o Tork não pede nome, telefone nem CPF
- [x] 🟢 Avisar no início da conversa que o atendimento é feito por IA e como os dados são usados (chat e terminal)
- [x] 🟢 Prazo de retenção de atendimentos e avaliações (`TORK_RETENCAO_DIAS`, `python -m app.db.retencao`)
- [x] 🟢 Exclusão a pedido do cliente (`python -m app.db.retencao excluir <conversa>`)
- [ ] 🟡 Rodar a retenção automaticamente (agendador do Windows ou cron) e incluir o `agendamentos.txt`

**Segurança técnica**

- [x] 🟢 SQL parametrizado, testes contra SQL injection, frontend sem `innerHTML`
- [x] 🟢 Token para os endpoints internos `/metricas` e `/faqs` (`TORK_API_TOKEN`)
- [x] 🟢 Limite de mensagens por minuto por IP em `POST /chat` (`TORK_LIMITE_POR_MINUTO`)
- [ ] 🟠 HTTPS no acesso externo (o Cloudflare Tunnel resolve)
- [ ] 🔵 Papéis de banco com privilégio mínimo (P2.4, quando migrar para PostgreSQL)

## Fase 10 — Testes e avaliação

A cobertura automatizada é alta e não depende do Ollama. A lacuna é medir se as respostas estão **certas**, e não só
se caíram na FAQ certa.

- [x] 🟢 Cerca de 700 testes (`pytest`), com Ollama falso e banco temporário por teste
- [x] 🟢 Avaliação de roteamento: 100 perguntas com gabarito, mínimo de 93 acertos e 0 perigosas ([`docs/eval/`](eval/avaliacao-roteamento.md))
- [x] 🟢 Red team de risco (50 perguntas) e teste de concorrência (960/960 operações)
- [x] 🟢 Avaliação no CI a cada push
- [x] 🟢 Testes do F-RESERVA: horário livre, ocupado, inexistente, S, N, 3 tentativas (SC-10)
- [ ] 🔴 Teste com o modelo real: `python -m tests.eval.reserva_modelo_real` (12 frases; SC-11)
- [ ] 🟠 Avaliação de **correção** das respostas, com notas humanas ou um modelo maior como juiz
- [ ] 🟠 Conjunto de avaliação independente, escrito por quem não escreveu as FAQs
- [ ] 🟠 Teste com usuários reais (vendedores e clientes) e registro das falhas
- [ ] 🟡 Medir se o cliente percebe o selo "não revisada" (risco de cegueira de banner)

## Fase 11 — Desempenho

A lentidão vem da IA local. Respostas do banco não dependem do Ollama, então só as perguntas novas ficam lentas.

- [x] 🟢 Latência por etapa (p50/p95) em `/metricas`
- [x] 🟢 Timeouts: 45 s na resposta e 10 s na reescrita, com mensagem clara quando a IA cai
- [x] 🟢 Pergunta de aquecimento antes da demo (roteiro [`0015`](0015-Roteiro-de-Demonstracao.md))
- [x] 🟢 Manter o modelo carregado (`OLLAMA_KEEP_ALIVE`, padrão 30 min)
- [ ] 🟠 Verificar se o Ollama roda na GPU (`ollama ps`, coluna PROCESSOR; `nvidia-smi`)
- [ ] 🟡 Ativar `stream=True` no chat web
- [ ] 🟡 Medir o ganho de velocidade do `qwen2.5:1.5b` contra o `llama3.2`
- [ ] 🟡 Reduzir o custo do G27 (+140 ms por pergunta e falsos positivos em metade das perguntas comuns fora da base)

## Fase 12 — Deploy, operação e monitoramento

O Tork só roda na máquina de desenvolvimento.

**Onde rodar**

- [x] 🟢 `Dockerfile` e `docker-compose.yml` (app + Ollama) — escritos, falta testar numa máquina com Docker
- [ ] 🟡 Decidir o ambiente: PC na loja, VPS sem GPU + API de modelo, ou servidor com GPU ([`0010`](0010-Stack-e-Ferramentas.md))
- [ ] 🟡 Domínio e HTTPS (exigidos pelo webhook do WhatsApp)
- [ ] 🟡 Reinício automático se o processo cair

**Operar**

- [x] 🟢 Métricas anônimas em `/metricas`
- [ ] 🟡 Monitor de disponibilidade com alerta (ex.: UptimeRobot)
- [ ] 🟡 Backup automático do `data/loja.db`
- [ ] 🟡 Ambiente de testes separado do de produção
- [ ] 🟡 Manual da equipe: revisar sugestões, assumir atendimentos, confirmar reservas
- [ ] 🔵 Rastreio de conversas para depuração, sem dados pessoais (ex.: Langfuse)

## Fase 13 — Melhoria contínua

As peças existem: avaliação por resposta, fila de sugestões, changelog e registro de decisões. Falta uma pessoa e uma
rotina que transformem isso em melhoria.

- [x] 🟢 👍/👎 por resposta e fila `faq_sugestoes` com revisão pelo terminal (`python -m app.db.revisao`)
- [x] 🟢 Respostas da IA não são reaproveitadas antes da revisão humana (D032)
- [x] 🟢 `CHANGELOG.md`, registro de decisões (`0016`) e de prompts (`0017`)
- [ ] 🟠 Nomear o responsável pela fila de sugestões e definir um prazo de revisão (SLA)
- [ ] 🟡 Revisão semanal: ler 20 conversas, marcar as ruins e virar cada erro em caso de avaliação
- [ ] 🔵 Atualizar a base quando preços e políticas mudarem (quando houver dados reais)
- [ ] 🔵 Reavaliar modelos novos só pela avaliação (trocar apenas se ganharem)
- [ ] 🔵 Ideias para depois: lembrete de retirada da reserva, comparação de produtos, foto da ferramenta para identificação

---

## Roadmap e próximos passos

Cada marco só começa depois que o anterior estiver entregue.

| Marco | Objetivo | Itens principais | Portão para o próximo |
|-------|----------|------------------|-----------------------|
| **Agora — Entrega SCTEC** (até 30/11 22:00) | Cumprir a rubrica com o Tork | F-RESERVA, `qwen2.5:1.5b`, comentários, 3 prints, LEIA-ME, vídeo ([`0022`](0022-Validacao-SCTEC-Agentes-de-IA.md)) | Entrega feita e aceita pelo docente |
| **v0.7 — Confiável** | Conteúdo em que se pode confiar | Revisão humana (P1.7), avaliação de correção, decisão sobre IA generativa × *agent assist*, versões fixadas, tag | Amostra revisada sem erros graves |
| **v0.8 — Pronto para piloto** | Rodar fora da máquina, com segurança | Docker, Cloudflare Tunnel, token na API, rate limit, aviso de IA e retenção (LGPD), persistência das conversas, painel da equipe | Piloto aprovado por uma loja |
| **v1.0 — Produção** | Atender clientes reais | Dados reais da loja, WhatsApp, monitoramento, backup, rotina de revisão semanal | — |

O plano de longo prazo detalhado (10 épicos, 55 tasks) continua no [`0007`](0007-Tasks-Reinicio-do-Projeto.md).

**Próximos 5 passos**

- [x] 🟢 Desenhar o fluxo e escrever o LEIA-ME de 1 página (`docs/entrega/`)
- [x] 🟢 Perguntar ao docente se o Tork pode substituir a Auto Fácil (29/11: pode; a Auto Fácil fica para outro dia)
- [x] 🟢 Roteiro do vídeo e passo a passo dos testes (`docs/entrega/`)
- [ ] 🔴 `ollama pull qwen2.5:1.5b` e teste com o modelo real ([`entrega/PASSO-A-PASSO-TESTES.md`](entrega/PASSO-A-PASSO-TESTES.md), passos 1 e 2)
- [ ] 🔴 Tirar os 3 prints ([`entrega/PASSO-A-PASSO-TESTES.md`](entrega/PASSO-A-PASSO-TESTES.md), passo 3)
- [ ] 🔴 Gravar o vídeo de até 5 minutos e entregar ([`entrega/ROTEIRO-VIDEO.md`](entrega/ROTEIRO-VIDEO.md))
