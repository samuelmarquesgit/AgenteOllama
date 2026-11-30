#!/usr/bin/env bash
# Kanban do Tork no GitHub Projects + commits semânticos + PR que fecha as issues sozinho.
# Guia completo: docs/0024-Kanban-GitHub.md
#
# Rode no Git Bash, na raiz do projeto, nesta ordem:
#   ./scripts/github/kanban.sh preparar   # etiquetas, projeto (quadro), issues e status no quadro
#   ./scripts/github/kanban.sh commits    # branch, 9 commits semânticos com "Closes #n", push e PR
#   (revise o PR, espere o CI ficar verde e faça o merge)
#   ./scripts/github/kanban.sh tag        # tag v0.7.0, release e fecha a issue da tag
#
# Precisa do GitHub CLI (gh) logado com permissão de projetos:  gh auth refresh -h github.com -s project
set -euo pipefail

OWNER="${OWNER:-samuelmarquesgit}"
REPO="${REPO:-AgenteOllama}"
PROJETO_TITULO="${PROJETO_TITULO:-Tork — ToolExpert AI}"
BRANCH="${BRANCH:-feat/v0.7.0-sctec}"
VERSAO="v0.7.0"
ESTADO=".kanban"                       # números das issues e do projeto (fora do git)
PYTHON="${PYTHON:-.venv/Scripts/python}"

cor()  { printf '\033[1;33m%s\033[0m\n' "$*"; }
erro() { printf '\033[1;31mErro: %s\033[0m\n' "$*" >&2; exit 1; }

# ------------------------------------------------------------------------------------------------
# Issues. Formato: chave|título|etiquetas (separadas por vírgula)|status no quadro|descrição
#   C* = trabalho já feito, entra no PR e fecha sozinho no merge (status "In Progress" até lá)
#   P* = pendências 🔴 e 🟠 do docs/0023 (status "Todo")
# ------------------------------------------------------------------------------------------------
ISSUES=$(cat <<'EOF'
C1|feat(config): modelo de extração, keep_alive e novas variáveis|tipo: feat,área: plataforma|In Progress|OLLAMA_MODELO_EXTRACAO, OLLAMA_KEEP_ALIVE, TORK_ARQUIVO_AGENDAMENTOS, TORK_API_TOKEN, TORK_LIMITE_POR_MINUTO e TORK_RETENCAO_DIAS em app/config.py e .env.example; keep_alive na chamada ao Ollama.
C3|feat(fluxos): 3 tentativas nos fluxos guiados|tipo: feat,área: conversa|In Progress|F-TROCA e F-HUMANO aceitam 3 respostas não entendidas antes de encerrar, como o F-RESERVA.
C4|feat(seguranca): limite por minuto, token, G21 e aviso de IA|tipo: feat,área: segurança|In Progress|POST /chat limitado por IP (429); /metricas e /faqs com token opcional; 2 respostas sem sucesso seguidas oferecem atendente (G21); aviso de atendimento por IA no chat (LGPD).
C2|feat(reserva): F-RESERVA com LLM, ferramenta, validação, confirmação S/N e 3 tentativas|tipo: feat,área: conversa,sctec,prioridade: crítica|In Progress|Entrega SCTEC (docs/0022): qwen2.5:1.5b extrai o horário; ver_horarios_livres(); validação com lista de livres; resumo e confirmação da equipe (S/N); grava em agendamentos.txt só com S; no máximo 3 tentativas. agente.py comentado parte a parte.
C5|feat(lgpd): retenção e exclusão de dados de atendimento|tipo: feat,área: segurança|In Progress|python -m app.db.retencao simular/aplicar/excluir; prazo em TORK_RETENCAO_DIAS (padrão 90).
C6|fix(busca): não confundir "franca" com "fraca" e novas variações|tipo: fix,área: conhecimento|In Progress|"capital da França" caía na FAQ de bateria fraca. Lista NAO_CONFUNDIR em app/busca.py; variações para bateria fraca (FAQ-069) e morsa de bancada (FAQ-115).
C7|test(eval): perguntas reais e teste do modelo real da reserva|tipo: test,área: qualidade|In Progress|tests/eval/perguntas_reais.py (relatório de lacunas e planilha de revisão) e tests/eval/reserva_modelo_real.py (acertos do qwen2.5:1.5b em 12 frases).
C8|build: versões fixadas e Docker (Tork + Ollama)|tipo: build,área: plataforma|In Progress|requirements.txt com faixas testadas; Dockerfile, docker-compose.yml e .dockerignore (ainda não testados com Docker).
C9|docs: planejamento, validação SCTEC, entrega e Kanban|tipo: docs|In Progress|docs/0022, docs/0023 (cores por prioridade), docs/0024, docs/entrega (LEIA-ME, fluxo, passo a passo dos testes, roteiro do vídeo), README, CHANGELOG 0.7.0 e scripts do Kanban.
P1|Testar o F-RESERVA com o modelo real qwen2.5:1.5b (SC-11)|sctec,prioridade: crítica|Todo|python -m tests.eval.reserva_modelo_real. Anotar acertos e tempo médio no docs/0022. Passo a passo: docs/entrega/PASSO-A-PASSO-TESTES.md.
P2|Tirar os 3 prints dos testes (SC-12)|sctec,prioridade: crítica|Todo|Confirmado com S, horário ocupado ou inexistente, cancelado com N. Passo a passo: docs/entrega/PASSO-A-PASSO-TESTES.md.
P3|Gravar o vídeo de até 5 minutos e entregar (SC-15, SC-17)|sctec,prioridade: crítica|Todo|Roteiro: docs/entrega/ROTEIRO-VIDEO.md. Entregar agente.py, LEIA-ME, 3 prints e vídeo.
P4|Decidir sobre o link do Google Docs no README|prioridade: crítica|Todo|O link pessoal fica fora do commit da v0.7.0 até a decisão.
P5|Tag v0.7.0 e release|prioridade: crítica|Todo|Fechada automaticamente por ./scripts/github/kanban.sh tag.
P6|Validar as perguntas mais comuns com lojas reais (E0)|prioridade: alta,área: produto|Todo|Fase 1 do docs/0023.
P7|Definir dono do produto e revisores técnico e jurídico|prioridade: alta,área: produto|Todo|T-002 e T-004.
P8|Decidir: IA generativa para o cliente ou só sugestões ao atendente|prioridade: alta,área: produto|Todo|Alternativa A do docs/0021.
P9|Revisão jurídica dos textos de trocas e garantia (G22)|prioridade: alta,área: segurança|Todo|Políticas do CDC (art. 26 e 49).
P10|Rodar o pipeline com as perguntas reais e criar as FAQs das lacunas|prioridade: alta,área: conhecimento|Todo|python -m tests.eval.perguntas_reais (docs/revisao/README.md).
P11|HTTPS no acesso externo (Cloudflare Tunnel)|prioridade: alta,área: plataforma|Todo|Antes de expor o Tork fora da máquina.
P12|Avaliar a correção das respostas, não só o roteamento|prioridade: alta,área: qualidade|Todo|Notas humanas ou um modelo maior como juiz.
P13|Conjunto de avaliação independente|prioridade: alta,área: qualidade|Todo|Escrito por quem não escreveu as FAQs; as perguntas reais são a melhor fonte.
P14|Teste com usuários reais|prioridade: alta,área: qualidade|Todo|Vendedores e clientes; registrar as falhas.
P15|Verificar se o Ollama roda na GPU|prioridade: alta,área: plataforma|Todo|ollama ps (coluna PROCESSOR) e nvidia-smi.
P16|Responsável e prazo (SLA) para a fila de sugestões|prioridade: alta,área: produto|Todo|Fase 13 do docs/0023.
EOF
)

ETIQUETAS=$(cat <<'EOF'
tipo: feat|1F883D|Funcionalidade nova
tipo: fix|D1242F|Correção
tipo: docs|0969DA|Documentação
tipo: test|8250DF|Testes e avaliação
tipo: build|6E7781|Dependências, Docker, CI
sctec|C2410C|Entrega do projeto SCTEC
prioridade: crítica|B60205|🔴 Bloqueia a entrega ou pode causar dano
prioridade: alta|D93F0B|🟠 Antes de um piloto com clientes reais
área: conversa|BFD4F2|Fluxos e respostas do Tork
área: segurança|F9D0C4|Guardrails, LGPD, API
área: plataforma|C5DEF5|Config, infraestrutura, desempenho
área: conhecimento|FEF2C0|FAQ e busca
área: qualidade|D4C5F9|Avaliação e testes com pessoas
área: produto|E4E669|Decisões de produto
EOF
)

numero() { grep "^$1=" "$ESTADO/issues.txt" | cut -d= -f2; }

checar_gh() {
  command -v gh >/dev/null || erro "GitHub CLI não encontrado. Instale: winget install --id GitHub.cli"
  gh auth status >/dev/null 2>&1 || erro "Faça login: gh auth login"
}

# ------------------------------------------------------------------------------------------------
preparar() {
  checar_gh
  mkdir -p "$ESTADO"
  [ -f "$ESTADO/issues.txt" ] && erro "$ESTADO/issues.txt já existe: as issues já foram criadas. Apague a pasta $ESTADO só se quiser criar tudo de novo."

  cor "1/4 Etiquetas"
  while IFS='|' read -r nome hex desc; do
    gh label create "$nome" --repo "$OWNER/$REPO" --color "$hex" --description "$desc" --force >/dev/null </dev/null
    echo "  $nome"
  done <<< "$ETIQUETAS"

  cor "2/4 Projeto (quadro Kanban)"
  local proj
  proj=$(gh project list --owner "$OWNER" --format json --jq ".projects[] | select(.title==\"$PROJETO_TITULO\") | .number" | head -n1)
  if [ -z "$proj" ]; then
    proj=$(gh project create --owner "$OWNER" --title "$PROJETO_TITULO" --format json --jq .number)
    gh project link "$proj" --owner "$OWNER" --repo "$OWNER/$REPO" >/dev/null || true
  fi
  echo "$proj" > "$ESTADO/projeto.txt"
  local pid fid
  pid=$(gh project view "$proj" --owner "$OWNER" --format json --jq .id)
  fid=$(gh project field-list "$proj" --owner "$OWNER" --format json --jq '.fields[] | select(.name=="Status") | .id')
  echo "  projeto nº $proj"

  cor "3/4 Issues"
  : > "$ESTADO/issues.txt"
  while IFS='|' read -r chave titulo etiquetas status corpo; do
    local args=() url item opt
    IFS=',' read -ra lista <<< "$etiquetas"
    for e in "${lista[@]}"; do args+=(--label "$e"); done
    url=$(gh issue create --repo "$OWNER/$REPO" --title "$titulo" \
          --body "$corpo"$'\n\n'"Planejamento: docs/0023-Planejamento-Completo-Agente-ToolExpert.md" "${args[@]}" </dev/null)
    echo "$chave=${url##*/}" >> "$ESTADO/issues.txt"
    item=$(gh project item-add "$proj" --owner "$OWNER" --url "$url" --format json --jq .id </dev/null)
    opt=$(gh project field-list "$proj" --owner "$OWNER" --format json \
          --jq ".fields[] | select(.name==\"Status\") | .options[] | select(.name==\"$status\") | .id" </dev/null)
    [ -n "$opt" ] && gh project item-edit --id "$item" --project-id "$pid" --field-id "$fid" --single-select-option-id "$opt" >/dev/null </dev/null
    echo "  #${url##*/} [$status] $titulo"
  done <<< "$ISSUES"

  cor "4/4 Pronto"
  echo "Quadro: https://github.com/users/$OWNER/projects/$proj"
  echo "No quadro, troque a visualização para Board (veja docs/0024, passo 3)."
}

# ------------------------------------------------------------------------------------------------
commit_issue() {   # commit_issue CHAVE "mensagem" "corpo" arquivos...
  local chave="$1" titulo="$2" corpo="$3"; shift 3
  git add -- "$@"
  git commit -q -m "$titulo" -m "$corpo" -m "Closes #$(numero "$chave")"
  echo "  $(git log --oneline -1)"
}

commits() {
  checar_gh
  [ -f "$ESTADO/issues.txt" ] || erro "Rode antes: ./scripts/github/kanban.sh preparar"
  [ -x "$PYTHON" ] || [ -x "$PYTHON.exe" ] || erro "Python do projeto não encontrado em $PYTHON"
  [ -n "$(git config user.email)" ] || erro "Configure o git: git config --global user.name \"Seu Nome\" && git config --global user.email voce@exemplo.com"
  git show-ref --verify --quiet "refs/heads/$BRANCH" && erro "A branch $BRANCH já existe. Se os commits já foram feitos, siga para o PR/merge (docs/0024)."

  cor "1/5 Testes antes de commitar"
  "$PYTHON" -m pytest -q -p no:cacheprovider | tail -n 2

  cor "2/5 Branch $BRANCH"
  git fetch -q origin
  git switch -c "$BRANCH"
  rm -f docs/revisao/_secao_tmp.md docs/entrega/ROTEIRO-PRINTS-E-VIDEO.md   # sobras de etapas intermediárias

  # README: o link pessoal do Google Docs fica fora do commit até a decisão (issue P4)
  cp README.md "$ESTADO/README.local.md"
  trap 'cp "$ESTADO/README.local.md" README.md; echo "README local restaurado."' EXIT   # restaura até se der erro
  sed -i '/^# Anotações Diversas/,$d' README.md

  cor "3/5 Commits semânticos"
  commit_issue C1 "feat(config): modelo de extração, keep_alive e novas variáveis" \
    "Registra seis variáveis novas em app/config.py e .env.example e mantém o modelo carregado entre perguntas." \
    app/config.py .env.example app/agente.py tests/test_agente.py
  commit_issue C3 "feat(fluxos): 3 tentativas nos fluxos guiados" \
    "F-TROCA e F-HUMANO aceitam 3 respostas não entendidas antes de encerrar, como o F-RESERVA." \
    app/fluxos.py tests/test_fluxos.py
  commit_issue C4 "feat(seguranca): limite por minuto, token, G21 e aviso de IA" \
    "POST /chat limitado por IP (429), token opcional em /metricas e /faqs, atendente após 2 falhas seguidas e aviso de IA no chat." \
    app/protecao.py app/main.py tests/test_protecao.py tests/test_api.py tests/conftest.py static/js/chat.js
  commit_issue C2 "feat(reserva): F-RESERVA com LLM, ferramenta, validação, confirmação S/N e 3 tentativas" \
    "Entrega SCTEC: qwen2.5:1.5b extrai o horário, ver_horarios_livres() e a equipe confirma antes de gravar em agendamentos.txt." \
    app/reserva.py agente.py tests/test_reserva.py tests/eval/reserva_modelo_real.py .gitignore
  commit_issue C5 "feat(lgpd): retenção e exclusão de dados de atendimento" \
    "python -m app.db.retencao simular|aplicar|excluir, com prazo em TORK_RETENCAO_DIAS." \
    app/db/retencao.py tests/test_retencao.py
  commit_issue C6 "fix(busca): não confundir \"franca\" com \"fraca\" e novas variações" \
    "Lista NAO_CONFUNDIR na tolerância a erro de digitação; variações para bateria fraca e morsa de bancada." \
    app/busca.py tests/test_busca.py knowledge/faq.json
  commit_issue C7 "test(eval): perguntas reais e teste do modelo real da reserva" \
    "Relatório de lacunas e planilha de revisão a partir de perguntas reais; acertos do qwen2.5:1.5b em 12 frases." \
    tests/eval/perguntas_reais.py tests/test_perguntas_reais.py docs/revisao/perguntas_reais.exemplo.csv docs/revisao/README.md
  commit_issue C8 "build: versões fixadas e Docker (Tork + Ollama)" \
    "requirements.txt com faixas testadas; Dockerfile, docker-compose.yml e .dockerignore." \
    requirements.txt Dockerfile docker-compose.yml .dockerignore
  commit_issue C9 "docs: planejamento, validação SCTEC, entrega e Kanban" \
    "docs/0022, 0023 e 0024, entrega SCTEC (LEIA-ME, fluxo, testes, vídeo), README, CHANGELOG 0.7.0 e scripts do Kanban." \
    docs/0002-Indice.md docs/0013-Guardrails.md docs/0022-Validacao-SCTEC-Agentes-de-IA.md \
    docs/0023-Planejamento-Completo-Agente-ToolExpert.md docs/0024-Kanban-GitHub.md docs/entrega \
    README.md CHANGELOG.md scripts/github

  cp "$ESTADO/README.local.md" README.md   # devolve o link local, sem commitar
  trap - EXIT
  local sobras
  sobras=$(git status --porcelain | grep -v ' README.md$' || true)
  [ -n "$sobras" ] && { cor "Atenção: arquivos alterados que não entraram em nenhum commit:"; echo "$sobras"; }

  cor "4/5 Push"
  git push -u origin "$BRANCH"

  cor "5/5 Pull request"
  local corpo="Versão $VERSAO: entrega SCTEC (F-RESERVA) e pendências do planejamento. Detalhes no CHANGELOG.md."$'\n\n'
  for c in C1 C3 C4 C2 C5 C6 C7 C8 C9; do corpo+="Closes #$(numero "$c")"$'\n'; done
  local url
  url=$(gh pr create --repo "$OWNER/$REPO" --base main --head "$BRANCH" \
        --title "feat: $VERSAO — F-RESERVA (SCTEC) e pendências do planejamento" --body "$corpo")
  gh project item-add "$(cat "$ESTADO/projeto.txt")" --owner "$OWNER" --url "$url" >/dev/null || true
  echo "PR: $url"
  echo "Espere o CI ficar verde e faça o merge (botão 'Merge pull request' ou: gh pr merge --merge)."
  echo "As 9 issues fecham sozinhas e vão para Done no quadro. Depois: ./scripts/github/kanban.sh tag"
}

# ------------------------------------------------------------------------------------------------
tag() {
  checar_gh
  [ "$(gh pr view "$BRANCH" --repo "$OWNER/$REPO" --json state --jq .state)" = "MERGED" ] || erro "O PR da $BRANCH ainda não foi mergeado."
  local guardado=0
  if ! git diff --quiet -- README.md; then git stash push -q -m "link local do README" -- README.md; guardado=1; fi
  git switch main
  git pull -q --ff-only origin main
  git tag -a "$VERSAO" -m "$VERSAO — F-RESERVA (SCTEC) e pendências do planejamento"
  git push origin "$VERSAO"
  awk "/^## \\[${VERSAO#v}\\]/{f=1;next} /^## \\[/{f=0} f" CHANGELOG.md > "$ESTADO/notas.md"
  gh release create "$VERSAO" --repo "$OWNER/$REPO" --title "$VERSAO — F-RESERVA (SCTEC)" --notes-file "$ESTADO/notas.md"
  gh issue close "$(numero P5)" --repo "$OWNER/$REPO" --comment "Tag e release $VERSAO publicados."
  [ "$guardado" = 1 ] && git stash pop -q
  cor "Pronto: tag $VERSAO, release publicado e issue da tag fechada."
}

case "${1:-}" in
  preparar) preparar ;;
  commits)  commits ;;
  tag)      tag ;;
  *) sed -n '2,12p' "$0"; exit 2 ;;
esac
