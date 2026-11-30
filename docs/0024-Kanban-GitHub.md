# 0024 — Kanban no GitHub: issues, commits semânticos e fechamento automático

> **Última atualização:** 2026-11-30 · **Quando usar:** depois do vídeo, para registrar a v0.7.0 no GitHub.
> **Script:** [`scripts/github/kanban.sh`](../scripts/github/kanban.sh) (Git Bash).

Cada commit semântico da v0.7.0 vira uma **issue** no quadro Kanban, e as pendências 🔴 e 🟠 do
[`0023`](0023-Planejamento-Completo-Agente-ToolExpert.md) também. Os commits e o PR levam `Closes #n`: quando você
faz o merge do PR na `main`, o GitHub **fecha as issues sozinho**, e o quadro as move para **Done**.

```
preparar ──► 25 issues no quadro (9 "In Progress" + 16 "Todo")
commits  ──► branch feat/v0.7.0-sctec ──► 9 commits "tipo(área): ..." + "Closes #n" ──► push ──► PR
merge    ──► GitHub fecha as 9 issues ──► quadro move para Done
tag      ──► tag v0.7.0 + release + fecha a issue da tag
```

## Passo 1 — Instalar e logar o GitHub CLI (uma vez)

No PowerShell:

```powershell
winget install --id GitHub.cli
```

Feche e abra o terminal. Depois, no **Git Bash** (botão direito na pasta do projeto → *Open Git Bash here*):

```bash
gh auth login                              # GitHub.com → SSH → abrir o navegador
gh auth refresh -h github.com -s project   # permissão para criar o quadro (abre o navegador de novo)
gh auth status                             # deve mostrar a conta samuelmarquesgit e o escopo "project"
```

## Passo 2 — Criar o quadro e as issues

```bash
cd "/c/Users/samuelmarques/OneDrive/Documentos/Claude/AgenteOllama"
./scripts/github/kanban.sh preparar
```

O script cria:

1. **14 etiquetas:** tipo (`feat`, `fix`, `docs`, `test`, `build`), prioridade (`crítica`, `alta`), área e `sctec`.
2. **O projeto "Tork — ToolExpert AI"**, ligado ao repositório.
3. **25 issues**, todas já no quadro:

| Grupo | Issues | Status inicial | Fecha como |
|---|---|---|---|
| Trabalho da v0.7.0 (um por commit) | 9: config, fluxos, segurança, reserva, LGPD, busca, avaliação, build, docs | In Progress | Sozinha, no merge do PR |
| Pendências 🔴 | 5: teste com o modelo real, prints, vídeo, link do README, tag | Todo | Você fecha (a da tag fecha sozinha) |
| Pendências 🟠 | 11: lojas reais, revisores, IA generativa × assistente, jurídico, perguntas reais, HTTPS, correção, avaliação independente, usuários reais, GPU, fila de sugestões | Todo | Você fecha |

Os números das issues ficam em `.kanban/issues.txt` (fora do git). Não rode o `preparar` duas vezes.

## Passo 3 — Ajustar o quadro (uma vez, no navegador)

1. Abra o link que o script mostrou (`https://github.com/users/samuelmarquesgit/projects/N`).
2. Clique na seta ao lado do nome da visualização ("View 1") → **Layout: Board**. As colunas são o campo Status:
   **Todo**, **In Progress** e **Done**.
3. Clique em **⋯** (canto superior direito) → **Workflows** e confira que estão **ligados**:
   - **Item closed** → Status: Done
   - **Pull request merged** → Status: Done
   - (opcional) **Auto-add to project** com o filtro `is:issue,pr is:open`, para issues novas entrarem sozinhas.
4. (Opcional) **⋯ → Settings → Visibility: Public** para mostrar o quadro ao professor.

## Passo 4 — Commits semânticos e PR (depois do vídeo)

```bash
./scripts/github/kanban.sh commits
```

O script:

1. roda os testes (para se algum falhar);
2. cria a branch `feat/v0.7.0-sctec`;
3. tira do commit o **link pessoal do Google Docs** do README e devolve depois (issue P4: você decide);
4. faz **9 commits**, cada um com a mensagem no padrão *Conventional Commits* e `Closes #n` da sua issue:

| Ordem | Commit | Arquivos principais |
|---|---|---|
| 1 | `feat(config): modelo de extração, keep_alive e novas variáveis` | `app/config.py`, `.env.example` |
| 2 | `feat(fluxos): 3 tentativas nos fluxos guiados` | `app/fluxos.py` |
| 3 | `feat(seguranca): limite por minuto, token, G21 e aviso de IA` | `app/protecao.py`, `app/main.py`, `chat.js` |
| 4 | `feat(reserva): F-RESERVA com LLM, ferramenta, validação, confirmação S/N e 3 tentativas` | `app/reserva.py`, `agente.py` |
| 5 | `feat(lgpd): retenção e exclusão de dados de atendimento` | `app/db/retencao.py` |
| 6 | `fix(busca): não confundir "franca" com "fraca" e novas variações` | `app/busca.py`, `knowledge/faq.json` |
| 7 | `test(eval): perguntas reais e teste do modelo real da reserva` | `tests/eval/` |
| 8 | `build: versões fixadas e Docker (Tork + Ollama)` | `requirements.txt`, `Dockerfile` |
| 9 | `docs: planejamento, validação SCTEC, entrega e Kanban` | `docs/`, `README.md`, `CHANGELOG.md` |

5. faz o push e abre o PR com os 9 `Closes #n` na descrição.

A ordem garante que os testes passam em cada commit, não só no último.

## Passo 5 — Merge e fechamento automático

1. Abra o PR (o link aparece no fim do passo 4) e espere o **CI** (GitHub Actions) ficar verde.
2. Clique em **Merge pull request** → **Create a merge commit** (mantém os 9 commits semânticos no histórico).
   Pelo terminal: `gh pr merge --merge`.
3. Confira no quadro: as 9 issues foram para **Done** sozinhas.

## Passo 6 — Tag e release

```bash
./scripts/github/kanban.sh tag
```

Cria a tag `v0.7.0` na `main`, publica o release com as notas do `CHANGELOG.md` e fecha a issue P5. O link local do
README é guardado e devolvido no caminho.

## Daqui para frente: o mesmo ritual para cada tarefa

1. Pegue uma issue da coluna **Todo** e arraste para **In Progress**.
2. `git switch -c tipo/descricao-curta` (ex.: `feat/f-escolha`, `fix/colisao-busca`).
3. Commits no padrão `tipo(área): descrição` — tipos: `feat`, `fix`, `docs`, `test`, `build`, `refactor`, `ci`.
4. Na última linha do commit ou na descrição do PR: `Closes #NN`.
5. Merge do PR → a issue fecha e vai para **Done**.

## Se algo der errado

| Problema | Solução |
|---|---|
| `your authentication token is missing required scopes [project]` | `gh auth refresh -h github.com -s project` |
| `./scripts/github/kanban.sh: Permission denied` | `bash scripts/github/kanban.sh preparar` |
| "Python do projeto não encontrado" | Crie a `.venv` (README) ou rode com `PYTHON=python ./scripts/github/kanban.sh commits` |
| Um teste falhou no passo 4 | Nada foi commitado. Corrija e rode de novo |
| Issues não foram para Done no merge | Confira os workflows do passo 3 e se o PR foi para a `main` |
| `.kanban/issues.txt já existe` | As issues já existem; siga para o passo 4. Para recomeçar do zero, apague as issues no GitHub e a pasta `.kanban` |
