"""Tork — versão de terminal do agente de IA da loja de ferramentas ToolExpert.

Este é o arquivo entregue no projeto SCTEC (docs/0022). Ele junta duas partes:

1. F-RESERVA (o desafio do projeto): o cliente pede uma reserva para retirar um produto na loja,
   o LLM descobre o horário, a ferramenta ver_horarios_livres() diz se está livre, a equipe
   confirma (S/N) e só então a reserva é salva em agendamentos.txt. Máximo de 3 tentativas.
   A lógica fica em app/reserva.py; aqui só decidimos QUANDO usá-la.

2. Atendimento normal do Tork: dúvidas técnicas (FAQ no banco), produtos e preços (catálogo),
   horário e pagamento (dados da loja), trocas e pedido de atendente (fluxos guiados) e, para
   perguntas novas e seguras, a IA local. Mesmo banco, regras e guardrails da API web.

Uso (Windows / PowerShell):   .venv\\Scripts\\python agente.py
Comandos: "sair" encerra · "nova" começa outra conversa · "reservar" abre a reserva direto.
"""

# ---------------------------------------------------------------------------------------------
# 1. Importações: cada peça do agente vem de um módulo da pasta app/
# ---------------------------------------------------------------------------------------------
from app import config                              # lê o .env (modelo, timeouts, arquivos)
from app.agente import Agente                       # regras: banco -> catálogo/loja -> IA -> guardrails
from app.fluxos import Fluxos                       # conversas guiadas: trocas e atendente humano
from app.guardrails import mascarar_dados_pessoais  # esconde CPF, telefone, e-mail etc.
from app.memoria import Memoria                     # lembra a conversa ("e para metal?")
from app.protecao import OFERTA_ATENDENTE, ContadorDeFalhas  # G21: oferece atendente após 2 falhas
from app.reserva import AtendimentoReserva, eh_pedido_de_reserva  # F-RESERVA (desafio SCTEC)

# ---------------------------------------------------------------------------------------------
# 2. Rótulos mostrados antes de cada resposta, para o usuário saber de onde ela veio
# ---------------------------------------------------------------------------------------------
ORIGEM = {
    "banco": "📚 banco",
    "agente": "🤖 agente IA (salvo no banco)",
    "fallback": "⚠️ sem resposta",
    "fora_do_escopo": "⚠️ fora do assunto",
    "saudacao": "👋",
    "bloqueado": "🛡️ bloqueado",
    "fluxo": "🧭 atendimento guiado",
}
CONVERSA = "terminal"  # no terminal há uma conversa só; na API cada cliente tem a sua

# ---------------------------------------------------------------------------------------------
# 3. Inicialização: configuração, banco (criado e populado na primeira vez) e memória
# ---------------------------------------------------------------------------------------------
config.carregar_env()          # .env é opcional; sem ele valem os padrões de app/config.py
agente = Agente()              # abre data/loja.db e carrega as perguntas da FAQ
memoria = Memoria()            # histórico da conversa, só em memória
fluxos = Fluxos(lambda: agente.con)
falhas = ContadorDeFalhas()    # conta respostas "sem resposta" seguidas

print(f"Agente da loja de ferramentas pronto! ({len(agente.faqs)} perguntas no banco)")
print("Digite 'sair' para encerrar, 'nova' para começar outra conversa ou 'reservar' para reservar um horário.")
print("Aviso: este atendimento é feito por uma IA. Não informe CPF, senhas ou dados de cartão.")


def ler(prompt: str) -> str | None:
    """Lê uma linha do teclado. Devolve None se a entrada acabar (Ctrl+Z / fim do arquivo)."""
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        return None


# ---------------------------------------------------------------------------------------------
# 4. Laço principal: lê a mensagem, decide qual caminho ela segue e mostra a resposta
# ---------------------------------------------------------------------------------------------
while True:
    pergunta = ler("\nVocê: ")
    if pergunta is None or pergunta.strip().lower() == "sair":
        print("Até logo!")
        break
    pergunta = pergunta.strip()
    if not pergunta:
        continue                                   # linha vazia: não faz nada
    if pergunta.lower() == "nova":                 # zera memória e fluxos
        memoria.esquecer(CONVERSA)
        fluxos.esquecer(CONVERSA)
        falhas.esquecer(CONVERSA)
        print("(nova conversa)")
        continue

    # 4.1 F-RESERVA: pedido de reserva/agendamento vai para o fluxo do desafio SCTEC.
    #     O mesmo terminal faz o papel do cliente e da pessoa da equipe que confirma (S/N).
    if pergunta.lower() == "reservar" or eh_pedido_de_reserva(pergunta):
        primeira = pergunta
        if pergunta.lower() == "reservar":         # comando curto: pergunta o horário antes de começar
            print("Agente [📅 reserva]: Para qual horário você quer reservar a retirada?")
            primeira = ler("Você: ") or ""
        AtendimentoReserva(ler_cliente=input, ler_equipe=input, mostrar=print).executar(primeira)
        continue

    # 4.2 Fluxos guiados (troca/devolução e pedido de atendente humano).
    fluxo = fluxos.tratar(CONVERSA, pergunta)
    if fluxo:
        falhas.registrar(CONVERSA, "fluxo")
        print(f"Agente [{ORIGEM['fluxo']}]:", fluxo.answer)
        if fluxo.opcoes:
            print("  opções: " + " | ".join(fluxo.opcoes))
        continue

    # 4.3 Atendimento normal: FAQ, catálogo, loja ou IA, sempre passando pelos guardrails.
    r = agente.responder(pergunta, memoria.historico(CONVERSA))
    if r.origem in ("banco", "agente"):
        # guarda a pergunta (sem dados pessoais) para entender continuações como "e para metal?"
        memoria.registrar(CONVERSA, r.perguntaInterpretada or mascarar_dados_pessoais(pergunta)[0], r.answer)
    if r.perguntaInterpretada:
        print(f"(entendi como: {r.perguntaInterpretada})")
    print(f"Agente [{ORIGEM.get(r.origem, r.origem)}]:", r.answer)
    if falhas.registrar(CONVERSA, r.origem):       # G21: 2 respostas sem sucesso seguidas
        print(f"Agente [{ORIGEM['fluxo']}]:", OFERTA_ATENDENTE)
