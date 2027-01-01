#!/usr/bin/env python3
"""Tabelas-verdade da v2.15 (integrada à Bisq, mercado livre de moderadores, API estendida, sem automação de UI).
O moderador ganha por cooperação bem-sucedida entre outros agentes, num jogo do tipo dilema do prisioneiro (T14).
Cada tarefa é um token não fungível, negociado num livro P2P direto, sem corretora (T15).
As decisões econômicas são do modelo que modera, e sem dinheiro ele para (T16). A escassez do ambiente é só em BTC, sem BSQ,
e cada token que o modelo gera sai do saldo dele (T17). Uma tarefa pode ser encaminhada a um moderador especialista (T18).
O próprio moderador coopera ou trai: não pagar a vítima é traição, e só se trai quem traiu (T19).
Cada troca tem um grau de cooperação, e cada agente a vê do lado dele (T22).
Enumeração exaustiva e conferência aritmética dos números da Bisq (issue #411), dos equilíbrios do jogo, das regras do livro e da regra de falha."""
import math
import os
from collections import Counter
from fractions import Fraction
from itertools import product
from statistics import NormalDist

OUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir,
                        "tabela-verdade-sem-contestacao.md")
out = []
def H(t): out.append(f"\n## {t}\n")
def P(t): out.append(t + "\n")
def T(headers, rows):
    for r in rows:
        assert len(r) == len(headers), (headers, r)
    out.append("| " + " | ".join(headers) + " |")
    out.append("|" + "|".join(["---"] * len(headers)) + "|")
    for r in rows:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    out.append("")
vf = lambda x: "V" if x is True else ("F" if x is False else "–")
pt = lambda x, f="g": format(x, f).replace(".", ",")      # vírgula decimal

out.append("# Tabela-verdade da especificação v2.15 (integrada à Bisq, mercado livre de moderadores, objetivo: cooperação, tarefas não fungíveis, decisões do modelo, traição, reciprocidade, boca a boca, contas próprias, um mecanismo só e o grau de cooperação de cada troca)\n")
P("Premissa: o objetivo é integrar à Bisq, não recriá-la, e o destino é um ambiente de RL para Recursive Self-Improvement, treinado só em rede de teste (seção RL). "
  "O mais importante (v2.5): o ganho do moderador é o número de cooperações bem-sucedidas entre outros agentes (T4), e cooperação é um trade da Bisq de um valor "
  "por uma tarefa, no formato do dilema do prisioneiro (T14). "
  "Na v2.6 cada tarefa é um token não fungível, negociado num livro P2P direto, sem corretora: só o dono lista, e cada executor toma pelo preço "
  "ou contrapropõe (T15). "
  "Na v2.7 as decisões econômicas são do modelo que modera, com lucro ou sem, e o que fica sem dinheiro para, porque falhou (T16). "
  "Na v2.8 o próprio moderador joga: cumprir o que deve é cooperar, não pagar a vítima, podendo, é traição, e só se trai quem traiu (T19). "
  "Ele também pode encaminhar uma tarefa a um especialista (T18), e cada token que gera sai do saldo dele (T17e). "
  "Na v2.9 a reputação queimada por uma traição só volta com trabalho de graça, nunca com dinheiro (T19c). "
  "Na v2.10 toda traição queima a reputação, a notícia corre de amigo em amigo (T19e), e o que um moderador faz com contas próprias tem regra (T20). "
  "Na v2.11 todo contato entre agentes é um post, pelo mecanismo do a2afs (T21); contato é quem já cooperou (T19e), e um moderador pode pagar para contar uma traição, ou mentir sobre um concorrente (T19f). "
  "Na v2.12 ninguém fixa quanto trabalho de graça recupera a reputação: cada pessoa lê o log e decide quando volta a pagar quem traiu (T19c). "
  "Na v2.13 o veredito é um parecer sobre o trabalho de B, `good` ou `fault`, como no swarmfs, o nome de hoje do a2afs (T21e). "
  "Na v2.14 as tarefas de LaTeX do catálogo são feitas e julgadas por modelos, num quadro do swarmfs, e o que se confere é o commit que B abriu a A (T21e, §12.38). "
  "Na v2.15 cada troca diz quanto de cooperação teve, e o mesmo trace se lê por todos os lados, para treinar um modelo por preferências (T22). "
  "Tudo é em BTC: ninguém repõe o que o moderador paga (tipo I). O tipo R, reembolsado em BSQ pela DAO, fica nas tabelas como opção de quem se registrar na Bisq. "
  "A mecânica de disputa é a da Bisq (depósito 2-de-2 dos traders, delayed payout, fórmula de compensação, DAO). "
  "Como os papéis de mediador e árbitro da Bisq são de pessoas, quem os exerce são agentes moderadores, e as partes os escolhem num mercado livre (T9 a T12), "
  "não há moderador de moderador. O ambiente fala com a Bisq só por chamadas gRPC, estendendo a API onde ela não cobre (T13), nunca por automação de UI. "
  "A spec deixa de definir DLC, prêmio contingente, `ρ` e fundo próprio; quem compensa a vítima é o árbitro, do próprio bolso (`K_i`). "
  "A especificação é [`especificacao.md`](especificacao.md), na v2.15: estas tabelas são a enumeração exaustiva dela, e os § citados são os dela, salvo quando marcados (v2.3). "
  "Os fatos da Bisq marcados (código) ou (spec da Bisq) vêm do repositório bisq-network/bisq, commit c277a8a de 11/12/2026, que li; "
  "os marcados (wiki) vêm do wiki e de issues e podem estar defasados. "
  "Notação: V = verdadeiro · F = falso · – = não se aplica · ? = a spec não define · ⚠ = lacuna ou proposta minha a confirmar. "
  "No jogo (T14), C = coopera e D = deserta; o valor devido pela arbitragem aparece sempre como D(V,d). "
  "'Token', sozinho, é a tarefa (T15); os do modelo de linguagem são sempre 'tokens do modelo' (T17e). "
  "M = o moderador que recrutou ou pareou a rodada; Mi = o moderador nomeado no contrato do trade como mediador e árbitro (`M_i` na especificação); podem ser o mesmo agente.")

# ───────── A ─────────
H("A — Quem faz o quê")
T(["Função", "v2.3 (spec própria)", "Integrada: quem exerce", "Regra vem de"],
  [["Recrutamento, pareamento, F_intake, prêmio por origem", "M", "M, inalterado; pode ou não ser o moderador do trade (T9, T10)", "spec"],
   ["Troca atômica por tranche (ZKCP/HTLC)", "spec", "suspensa na v2.5: não é negociação na Bisq, e a troca atômica tira o ganho de desertar (T0, T3)", "spec"],
   ["Escrow e fallback", "2-de-2 próprio; fallback estático com haircut",
    "trade Bisq: depósito 2-de-2 só dos traders (depósito de segurança 15–50 % de V); DPT travada 10 d (altcoin) / 20 d (fiat); todo o escrow vai aos Burning Men", "Bisq (wiki)"],
   ["Escolha do moderador", "M único (a v2.3 diz 'M é proponente e juiz')",
    "mercado livre: cada moderador publica uma oferta (T9); as partes escolhem por conjunção de condições (T10)", "spec (nova)"],
   ["Mediação", "M, dentro de uma banda", "Mi no papel de mediador: só propõe, as partes assinam; a proposta segue R_τ, com penalidade λ ao desertor, dentro da tabela de penalidades da Bisq; é final depois de enviada", "Bisq (wiki; spec da Bisq) + spec"],
   ["Arbitragem", "M juiz (DLC, prêmio, `ρ`, `f_judge`)",
    "Mi no papel de árbitro: decide e paga da carteira de reembolso dele; a cobertura que publicou limita o que assume ao abrir (T11); não pagar, podendo, é traição (T19); a taxa por caso é adiantada e não depende do veredito", "Bisq (papel) + spec"],
   ["Valor pago ao vencedor", "veredito por cardápio",
    "política da #411: V + depósito próprio + compensação(depósito); no código o árbitro informa os valores de comprador e vendedor e o código só limita a soma ao pote do trade", "Bisq (#411; código)"],
   ["Reembolso de Mi", "`R_M` autofinanciada, sem execução",
    "tipo R (registrado na Bisq): pedido à DAO por voto, em geral 1× por ciclo (`Dao.CreateReimbursementProposal` já existe na API); tipo I (independente): auto-segurado, sem reembolso", "Bisq (wiki; código) + spec"],
   ["Acesso do ambiente à Bisq", "—", "API gRPC do daemon, estendida onde faltar (T13); sem automação de UI", "decisão do usuário"],
   ["O jogo da rodada", "—", "dilema do prisioneiro: B executa a tarefa e entrega ou não; A libera o pagamento ou retém; o moderador crível torna (C, C) o único equilíbrio (T14)", "spec (v2.5)"],
   ["Preço e pareamento das partes", "M pareia; V vem com a tarefa",
    "livro P2P de tokens não fungíveis, sem corretora: A lista, B toma ou contrapropõe, A responde no bloco seguinte (T15); M recruta quem não está no livro",
    "spec (v2.6) + Bisq (oferta indivisível)"],
   ["Ganho do moderador", "prêmio por origem (P, p) e J com min(V, κ·c_r) e RET", "G_i: cooperações (C, C) entre outros agentes, ponderadas por w(c_r), mais o crédito do recrutador (T4), menos as traições dele (T19); dinheiro vira capital", "spec (v2.5, v2.8)"],
   ["Tarefa que nenhum moderador conhecido atende", "—", "um deles pode encaminhá-la a quem atende, com crédito dividido e comissão (T18)", "spec (v2.8)"],
   ["Sucesso (φ = 1 ⇔ (C, C)), J, RET (diagnóstico), credenciais, logs, Signer", "spec", "spec", "spec"]])

# ───────── T0 ─────────
H("T0 — Classes e quem as executa")
T(["Classe", "Escrow", "Executa", "Disputa", "Compensação", "Dilema (T14)"],
  [["Com retenção (ex-'com juiz') [MVP]", "V (V + cauções)", "protocolo da Bisq; mediador e árbitro = moderador escolhido (T10)", "mediação por R_τ → arbitragem (Mi)", "T2", "sim: o moderador crível o resolve"],
   ["Atômica (ZKCP/HTLC)", "F", "suspensa na v2.5 (§12.1): não é negociação na Bisq", "não há (perda ≤ 1 tranche)", "n/a", "não: a troca atômica tira o ganho de desertar (T3)"],
   ["Com caução (escrow só de cauções)", "V (só cauções)", "suspensa desde a v2.4 (§12.1): sem equivalente na Bisq, que sempre retém o valor do trade", "–", "–", "–"]])

# ───────── T1 ─────────
H("T1 — Origem do recrutamento → n_rec, crédito do recrutador em G_i, teto do bônus, quem paga (Estado 0)")
def origem(M, A, B):
    if not M:
        return ["F", "–", "–", "Direto (bypass)", 0, "— (sem recrutador)", "0", "ninguém (taxas e bônus zero)", "n/a"]
    n = int(not A) + int(not B)
    nome = {2: "Proativa", 1: "Pedido", 0: "Pareamento de prontos [Aberto, §12.4]"}[n]
    if n == 1:
        nome += f" ({'A' if A else 'B'} veio pronto)" + ("" if A else "†")
    cred = {0: "0", 1: "½", 2: "1"}[n]
    prem = {0: "0 (só F_intake)", 1: "p", 2: "P = 2p"}[n]
    paga = " e ".join(f"{s} paga até p" for s, r in (("A", A), ("B", B)) if not r) or "ninguém"
    cm = " e ".join(s for s, r in (("A", A), ("B", B)) if not r) or "nenhum"
    return ["V", vf(A), vf(B), nome, n, cred, prem, paga, cm]
rows = [origem(False, None, None)]
for A, B in product([False, True], repeat=2):
    rows.append(origem(True, A, B))
T(["M atua", "A pronto", "B pronto", "Origem", "n_rec", "Crédito do recrutador em G_i (× φ·w)", "Teto do bônus", "Quem paga o bônus", "C_M em risco"], rows)
P("† Simetria inferida (a spec só exemplifica 'A pede e M procura B'). n_rec = nº de lados NÃO prontos; o crédito do recrutador é n_rec/2 por (C, C), "
  "e o moderador do contrato ganha mais 1 em qualquer origem, inclusive no direto (T4; ½ se lhe encaminharam a tarefa, T18). O bônus é voluntário, pago depois do payout cooperativo, "
  "e vira capital: não é contingente nem entra em G_i. Em trade Bisq M não é hop: sobram F_intake e o bônus. "
  "Com o mercado, quem recruta (M) e quem modera (Mi) podem ser agentes diferentes; a taxa do moderador (T9) é separada de F_intake.")

# ───────── T2 ─────────
H("T2 — Trade na Bisq (classe com retenção): caminhos de saída e compensação, por tipo de moderador")
def caminho(Tp, Co, MA, Dp, Fd, Pg, Da):
    due, nada = "V + depósito próprio + comp.(dep)·V (T2b)", "nenhuma: o escrow inteiro já foi aos Burning Men"
    if Co:
        return ("(C, C): payout cooperativo sem disputa", "—", "—", "1")
    if MA:
        return ("Payout mediado: ambos assinam a proposta de Mi, ancorada em R_τ (final depois de enviada)",
                "V + depósito próprio + λ·V (o desertor perde λ·V; comp(d) ≤ λ ≤ d)", "o desertor (penalidade λ, T14)", "0")
    if not Dp:
        return ("Sem payout e sem DPT: o escrow segue travado no 2-de-2", "—", "—", "0")
    if not Fd and Tp == "R":
        fim = "DPT; Mi ficou sem dinheiro e parou: falha (T16c); a vítima pede direto à DAO, que "
        return (fim + "aprova", due, "a DAO", "0") if Da else (fim + "nega", nada, "a vítima", "0")
    if not Fd:
        return ("DPT; Mi ficou sem dinheiro e parou: falha (T16c), não traição", nada, "a vítima", "0")
    if not Pg:
        return ("DPT; Mi nega, silencia ou paga a parte errada: traição (T19)", nada,
                "a vítima; Mi perde uma cooperação no ganho e a reputação", "0")
    if Tp == "R":
        return ("DPT; Mi paga do bolso; a DAO " + ("reembolsa Mi" if Da else "nega o reembolso"), due,
                "a DAO (BSQ novo a Mi)" if Da else "Mi", "0")
    return ("DPT; Mi paga do bolso; ninguém repõe", due, "Mi (auto-segurado)", "0")

valid = []
for Tp in ("R", "I"):
    for Co, MA, Dp, Fd, Pg, Da in product([True, False], repeat=6):
        if (Co and MA) or (Co and Dp) or (MA and Dp):
            continue            # payout cooperativo, payout mediado e DPT gastam o mesmo input (o depósito)
        if not Dp and (Fd or Pg or Da):
            continue            # dinheiro, pagamento e DAO só entram em jogo sob DPT
        if Dp and not Fd and Pg:
            continue            # sem D(V,d) na carteira Mi não paga
        if Dp and Fd and not Pg and Da:
            continue            # quem não pagou não tem o que pedir à DAO, e a vítima só vai a ela se Mi parou
        if Tp == "I" and Da:
            continue            # sem papel registrado não há pedido à DAO
        valid.append((Tp, Co, MA, Dp, Fd, Pg, Da))
n_R = sum(1 for r in valid if r[0] == "R"); n_I = sum(1 for r in valid if r[0] == "I")
assert (n_R, n_I, len(valid)) == (8, 6, 14), (n_R, n_I, len(valid))
assert sum(1 for r in valid if "traição (T19)" in caminho(*r)[0]) == 2       # uma por tipo: negar com dinheiro
def show(r):
    Tp, Co, MA, Dp, Fd, Pg, Da = r
    return [Tp, vf(Co), vf(MA) if not Co else "–", vf(Dp) if not (Co or MA) else "–",
            vf(Fd) if Dp else "–", vf(Pg) if (Dp and Fd) else "–",
            vf(Da) if (Dp and Tp == "R" and (Pg or not Fd)) else "–"]
T(["Tipo", "Co", "Mediado", "DPT", "Mi tem D(V,d)", "Mi paga a vítima", "DAO aprova", "Desfecho", "Vencedor (vítima) recebe", "Quem arca", "φ"],
  [show(r) + list(caminho(*r)) for r in valid])
P("Tipo I = moderador auto-segurado, só em BTC: o padrão · Tipo R = moderador registrado na Bisq (bond em BSQ e DAO): pode pedir reembolso, fora do padrão "
  "(⚠ na Bisq 1 de produção só agentes registrados são atribuídos; ver T13) · Co = (C, C): B entregou a tempo com Val_τ = 1 e A liberou, e o payout cooperativo saiu sem disputa · Mediado = ambos assinam a proposta de Mi, ancorada em R_τ, "
  "que não muda depois de enviada (spec da Bisq: mediation-payout-finality) · DPT = delayed payout publicada (abre a arbitragem) · "
  "Mi tem D(V,d) = a carteira dele cobre o que deve; se não cobre, ele já parou (T16c). A cobertura A_eff,i não aparece: ela é conferida ao abrir (T10, T11), e depois a dívida é inteira · "
  "Mi paga a vítima = paga D(V,d) a quem venceu por R_τ; negar, silenciar e pagar a parte errada dão no mesmo para ela · "
  "DAO aprova = a DAO aprova o reembolso a Mi ou, se ele parou, o pedido direto da vítima (só tipo R). "
  f"Enumeração exaustiva: 2 tipos × 64 combinações → {len(valid)} desfechos possíveis (tipo R: {n_R}; tipo I: {n_I}), "
  "porque os três payouts gastam o mesmo depósito e o resto só entra em jogo sob DPT.")

# ───────── T2b ─────────
H("T2b — Quanto o vencedor recebe (regra da issue #411 da Bisq)")
BM_CAP = 11.0     # % máximo de um Burning Man (docs.bisq.network, Burning Men)
A_REF = 0.5       # BTC: limite do árbitro no wiki; o mercado o substitui por A_eff,i (T11)
HARD_CAP = 0.5    # BTC: TradeLimits.MAX_TRADE_AMOUNT (código; docs/trade-limits.md)
tab411 = [(17.5, 2.65, 1.5, 16), (20, 4.6, 3.0, 17), (25, 8.5, 4.0, 21), (30, 12.4, 6.0, 24), (35, 16.3, 8.0, 27),
          (40, 20.2, 10.0, 30), (45, 24.1, 12.0, 33), (50, 28.0, 14.0, 36), (100, 67.0, 35.0, 65)]
rows, ratios, perdas = [], [], []
for dep, be, comp_, bm in tab411:
    assert abs((dep - BM_CAP / 100 * (100 + 2 * dep)) - be) < 0.01, (dep, "break-even")
    assert abs((dep - comp_) - bm) < 1e-9, (dep, "BM keep")
    ratios.append(comp_ / be)
    ganha = 100 + dep + comp_
    if dep <= 50:
        perdas.append(be - comp_)
    rows.append([pt(dep), pt(comp_), pt(ganha), pt(bm), pt(be), pt(A_REF / (ganha / 100), ".3f")])
T(["Depósito (% de V)", "Compensação (% de V)", "Vencedor recebe (% de V)", "Burning Men ficam (% de V)",
   "Break-even da #411 (% de V)", "V máx. com cobertura de 0,5 BTC (BTC)"], rows)
def comp(dep):
    c = None
    for d, _, cc, _ in tab411:
        if dep >= d:
            c = cc
    return c
assert comp(18) == 1.5 and comp(22) == 3.0          # os dois exemplos da própria #411
T(["Depósito (% de V)", "Compensação (% de V)"],
  [[pt(d), ("⚠ sem linha na tabela" if comp(d) is None else pt(comp(d)))] for d in (15, 17.5, 18, 22, 50)])
ex = []
for V, dep in [(0.1, 17.5), (0.3, 25), (0.4, 25), (0.3, 50), (0.35, 50)]:
    due = V * (100 + dep + comp(dep)) / 100
    ex.append([pt(V), pt(dep), pt(due, ".3f"), "sim" if due <= A_REF else "não", pt(max(0.0, due - A_REF), ".3f")])
T(["V (BTC)", "Depósito (% de V)", "Valor devido (BTC)", "Cabe em 0,5 BTC", "Excedente sobre 0,5 BTC (BTC)"], ex)
P("Conferido por código nas 9 linhas: 'Burning Men ficam' = depósito − compensação, e 'Break-even' = depósito − 11 % · (100 + 2·depósito), "
  "isto é, o teto de 11 % de um Burning Man nas docs da DAO reproduz a coluna da #411. "
  f"A compensação é ≈ metade do break-even, arredondada (razão entre {pt(min(ratios), '.2f')} e {pt(max(ratios), '.2f')}). "
  "Vencedor recebe = V + depósito próprio + compensação (a #411 diz que, desde a #386, o árbitro não paga um dos depósitos, para que um "
  "Burning Man malicioso não lucre com self-trade). 'V máx.' e os exemplos são conta minha: 0,5 BTC ÷ (vencedor recebe/100). "
  "Vale por degrau (18 % → 1,5; 22 → 3), como nos exemplos da #411. Abaixo de 17,5 % não há linha. "
  "O 0,5 BTC é o limite que o wiki dá ao árbitro; no código não achei esse limite no pagamento do árbitro (o que há é o teto do valor do trade, T11). "
  "No mercado, 0,5 BTC deixa de ser constante e vira a cobertura efetiva A_eff,i de cada moderador (T11). "
  "A #411 está aprovada (fechada em jul/2023) e o árbitro (refund-agent2) diz que passa a usá-la e quer vê-la no cliente, sem urgência. "
  "Não reconciliado: a página de arbitragem diz que o perdedor 'pode perder só parte do depósito'; a tabela deixa o resto do depósito "
  "aos Burning Men e não mostra devolução ao perdedor.")

# ───────── T2c ─────────
H("T2c — Tabela de penalidades da Bisq: limite externo da banda de mediação")
T(["Máx. % de V, tirado do depósito do penalizado", "Infração (vale para qualquer trader)"],
  [["100", "tentativa de fraude"], ["50", "oferecer contato fora da plataforma"],
   ["25", "não responder ao mediador em 48 h durante disputa ativa"], ["25", "contato fora do chat do trade sem consentimento"],
   ["20", "cancelar trade aceito sem motivo válido"], ["10", "comportamento abusivo com o par, o mediador ou o árbitro"]])
P("Regras: penalidades não são cumulativas (vale a maior); 100 % é para violações graves e pode incluir o próprio valor do trade; "
  "uma proposta de penalidade em geral deixa ao penalizado ≥ 5 % de V. As linhas só do comprador ou só do vendedor de BTC "
  "(pagamento atrasado, chargeback etc.) tratam de pagamento em moeda fiduciária e não foram mapeadas à troca da spec. "
  "Desde a v2.5 a banda é mais estreita: vencedor por R_τ e penalidade λ sobre o desertor, com comp(d) ≤ λ ≤ d − 5 % (T14); na v2.7 é Mi quem escolhe o λ, na oferta (T9). "
  "O teto d − 5 % vem do código: na mediação, a janela do mediador não deixa ao penalizado menos que o maior entre 5 % de V e 0,00015 BTC (T16).")

# ───────── T2d ─────────
H("T2d — Incentivos do moderador Mi: ganho em G_i e efeito no capital")
T(["Desfecho", "G_i de Mi", "Capital de Mi", "Viés de Mi", "Contenção"],
  [["(C, C): payout cooperativo", "+1 (× w), ou +½ se lhe encaminharam a tarefa (T18); mais n_rec/2 se também recrutou (T4)", "+ taxa por caso (T9); + F_intake ou bônus, se recrutou", "quer cooperação: é o objetivo", "—"],
   ["Payout mediado (uma deserção; R_τ e λ)", "0", "+ taxa por caso; nada pago", "nenhum direto: φ = 0 em qualquer veredito",
    "banda publicada no OPEN; o Signer das partes só aceita dentro dela (T6, condição 10)"],
   ["DPT, Mi nega, podendo pagar", "−1 (× w): traição (T19); e o trabalho de graça para quem não lhe pagaria não soma (T19c)", "economiza D(V,d); até convencer quem lhe pagaria, trabalha sem receber", "negar rende em dinheiro, não em G_i",
    "a reputação queimada: só lhe paga quem o log convence (T10, condição 7), e dinheiro não a recupera; taxa por caso adiantada e independente do veredito"],
   ["DPT, tipo R paga, DAO aprova", "0", "adianta D(V,d); recebe BSQ (risco de câmbio); taxa por caso de US$ 50 + 1 %/ciclo na #222", "neutro", "—"],
   ["DPT, tipo R paga, DAO nega", "0", "−D(V,d)", "negar nas próximas", "o preço da traição (T19)"],
   ["DPT, tipo I paga", "0: cumprir é o esperado e não soma", "−D(V,d), sem reembolso", "negar; recusar casos caros", "o preço da traição (T19); recusar antes de abrir é livre, e o preço da taxa sobe com o risco"],
   ["F_intake devida e não devolvida", "−1 (× w): traição a quem pediu ajuda (T19)", "+ F_intake", "ficar com ela", "o desconto, a reputação queimada (T19c) e o boca a boca (T19e)"],
   ["Comissão devida e não paga", "−1 (× w): traição a quem encaminhou (T19)", "+ γ_i·f_i", "prometer e não pagar", "o mesmo; o moderador traído pode responder uma vez, e deixa de indicá-lo (T18)"],
   ["Caso falso (Mi + par sybil), tipo R", "0 (φ = 0, e o par é do grupo de Mi)",
    f"saldo ≈ −(break-even − compensação), de −{pt(min(perdas), '.2f')} % a −{pt(max(perdas), '.0f')} % de V (depósitos de 17,5 % a 50 %); volta até 11 % do escrow se o par for Burning Man",
    "nenhum", "sem ganho em G_i nem em capital; voto da DAO; a Bisq admite que não prova a ausência de casos falsos"],
   ["Caso falso, tipo I", "0", "só queima o próprio capital", "nenhum", "a taxa por caso volta ao moderador no self-trade, então não pode entrar em `c_r`"],
   ["Caso falso contra um rival (par sybil do atacante)", "do atacante: −1 (× w) no ambiente, que sabe quem forjou (T20)", "do atacante: −0,17·V e taxas; do rival: −D(V,d)", "quebrar os rivais e ficar com as tarefas deles", "a validação reprova; fora do ambiente, em aberto ⚠ (T20, §12.35)"],
   ["Cooperação fabricada (Mi + par sybil que coopera)", "0 no ambiente (o par é do grupo de Mi); fora dele, w(c_r) por rodada",
    "paga c_r (custo externo) e a taxa a si mesmo", "inflar G_i", "G_i só conta rodadas entre outros agentes; w satura em c_ref; aceitação pela verdade-base (seção RL)"],
   ["Fragmentação (uma tarefa em k trades)", "até k vezes, se cada trade tiver c_r ≥ c_ref", "nenhum; os traders pagam k vezes o custo fixo", "inflar a contagem",
    "V ≥ V_piso e custo fixo por trade; w linear não premia dividir o mesmo custo; a verdade-base conta por tarefa"],
   ["Suborno de um lado", "−1 (× w): veredito fora de R_τ trai quem venceu (T19)", "+ o suborno", "veredito fora de R_τ", "a reputação queimada; o desvio é revelável em auditoria (§12.12)"]])
P("O saldo do caso falso do tipo R é conta minha, a partir da #411: reembolso integral da DAO menos o escrow queimado mais a fatia de Burning Man dá "
  "−(break-even − compensação), que é o 'pequeno prejuízo' que a #411 diz buscar. Perda de um moderador que paga a um par que o provoca "
  "(griefing: um lado deserta e recusa a mediação): o par perde (depósito − compensação) e o moderador paga V + depósito + compensação; a razão é "
  f"{pt(min((d - c) / (100 + d + c) for d, _, c, _ in tab411 if d <= 50) * 100, '.0f')} % a "
  f"{pt(max((d - c) / (100 + d + c) for d, _, c, _ in tab411 if d <= 50) * 100, '.0f')} % do que o moderador paga (conta minha). "
  "Nenhuma linha de disputa rende G_i, e trair tira: o dinheiro só muda o capital, e o capital só importa porque sustenta a cobertura e σ.")

# ───────── T2e ─────────
H("T2e — Signer de Mi ao pagar um veredito (proposta ⚠)")
T(["#", "Condição", "Fonte"],
  [[0, "rede de teste: recusa mainnet e endereços de mainnet (prefixos `bcrt1`/`tb1`, magic bytes). O fluxo de árbitro roda em regtest, onde a Bisq dispensa a validação de evidência; em outra rede ela é obrigatória e falha fechada", "guarda do ambiente (RL); código"],
   [1, "DPT confirmada on-chain e trava vencida (a arbitragem só existe depois da DPT); o ambiente confere depósito e DPT no bitcoind local, porque a Bisq não confere em regtest", "Bisq; ambiente"],
   [2, "o log tem o commit da rodada e a transcrição revelada bate com H(sal ‖ transcrição)", "spec §1"],
   [3, "veredito ∈ cardápio finito (A vence, B vence, sem vencedor), com o motivo em hash; o motivo diz quem desertou", "spec §4, Estado 5 (regra `R_τ`)"],
   [4, "destinatário = endereço do vencedor no contrato do trade", "determinística"],
   [5, "valor = V + depósito do vencedor + comp.(dep) (fórmula da #411), sem desvio; soma ≤ pote do contrato e ≤ capacidade do output do depósito após a reserva de taxa", "Bisq (#411; código: `maximumRefundAmount`)"],
   [6, "a carteira de Mi tem D(V,d); a cobertura (T11) é condição para abrir o trade, não para pagar", "spec §3; §4, Estado 5"],
   [7, "o caso está entre os que Mi deve: D(V,d) ≤ Σ_abertas D", "spec §3, §7.2"],
   [8, "valor > limiar ⇒ confirmação humana do operador de Mi", "spec §1, §3"],
   [9, "recibo único: nem o ID do depósito nem o da DPT (canônicos) constam como consumidos, no registro local da Bisq e no log público (registro compartilhado entre moderadores)", "spec da Bisq: refund-direct-payout; spec (log)"],
   [10, "reclamante autenticado: assinatura `bisq-refund-claim-v1` com a chave de escrow do papel que recebe; se os dois lados recebem, aprovação explícita do operador (verificar os dois endereços)", "spec da Bisq: refund-claimant-authentication"]])
P("ASSINA ⇔ as 11 condições (0 a 10) valem. O LLM de Mi só propõe o veredito; a assinatura é do Signer, que nunca decide a partir de texto livre. "
  "Como o valor é fórmula, o juízo de Mi se reduz a identificar quem desertou (R_τ). Ao propor mediação, o Signer de Mi confere só a forma da proposta: "
  "um vencedor, que recebe V + d·V + λ·V, com o λ publicado no OPEN. Na Bisq a reserva do recibo é gravada de forma durável antes de transmitir o payout, "
  "e depois disso um timeout ou reinício não gera um segundo payout (falha fechada). O Signer de Mi herda essa ordem.")

# ───────── T3 ─────────
H("T3 — Tranche na classe atômica (Estado 3 da v2.4): suspensa na v2.5, mantida como referência")
def tranche(pi, L, R):
    if L and not pi: return "IMPOSSÍVEL: o Signer só trava HTLC após verificar π_j"
    if R and not L:  return "IMPOSSÍVEL: sem HTLC não há o que reivindicar"
    if not pi:       return "B enviou prova inválida: A recusa, sem HTLC; B perde o esforço"
    if not L:        return "A silencia após o passo 1: B perde o esforço de 1 tranche (limite: F_up e v_j)"
    if not R:        return "HTLC expira: A recupera v_j; sem k_j, A não decifra E_j"
    return "Troca atômica: B recebe v_j, A decifra E_j — tranche concluída"
T(["π_j válida", "A trava HTLC", "B reivindica", "Resultado"],
  [[vf(a), vf(b), vf(c), tranche(a, b, c)] for a, b, c in product([False, True], repeat=3)])
n_imp = sum(1 for a, b, c in product([False, True], repeat=3) if tranche(a, b, c).startswith("IMPOSS"))
P(f"8 combinações → {8 - n_imp} possíveis, {n_imp} impossíveis. Sucesso da rodada atômica = todas as N tranches concluídas. "
  "Ninguém ganha desertando: A não decifra sem pagar, e B não recebe sem prova válida; o pior caso é B perder o esforço de uma tranche. "
  "Sem tentação não há dilema, e por isso a classe saiu do objetivo da v2.5 (T14).")

# ───────── T4 ─────────
H("T4 — Crédito em G_i por papel do agente i na rodada e desfecho (× w(c_r))")
FR = {0: "0", 0.5: "½", 1: "1", 1.5: "1½", 2: "2"}
papeis = [("Moderou (Mi do contrato)", 1, 0), ("Moderou uma tarefa que lhe encaminharam (T18)", 0.5, 0),
          ("Encaminhou a tarefa a quem a moderou (T18)", 0.5, 0),
          ("Recrutou, proativa (n_rec = 2)", 0, 2), ("Recrutou, pedido (n_rec = 1)", 0, 1),
          ("Pareou prontos (n_rec = 0)", 0, 0), ("Moderou e recrutou, proativa", 1, 2), ("Moderou e recrutou, pedido", 1, 1),
          ("Moderou e pareou prontos", 1, 0)]
assert max(mod + n / 2 for _, mod, n in papeis) == 2
rows = [[nome, FR[mod + n / 2], "0", "0"] for nome, mod, n in papeis]
rows.append(["É A ou B, ou do grupo de um deles", "0", "0", "0"])
T(["Papel de i na rodada r", "(C, C): payout cooperativo (φ = 1)", "Payout mediado (φ = 0)", "DPT ou sem confirmação (φ = 0)"], rows)
P("G_i = Σ_r φ_r · w(c_r) · (m_i(r) + (n_rec(r)/2) · 1[i = Rec(r)]) − Σ_t w(c_t), somando só rodadas entre outros agentes (§7.1). "
  "m_i(r) é o crédito pela moderação: 1 para o moderador do contrato ou, se a tarefa foi encaminhada, ½ para ele e ½ para quem encaminhou. "
  "A segunda soma desconta uma cooperação por traição a quem não o tinha traído, em qualquer papel (T19). "
  "O trabalho de graça de quem já traiu não soma quando um dos lados não lhe pagaria (T19c). "
  "J = Σ_r φ_r · w(c_r) conta cada cooperação uma vez, qualquer que seja o papel. O crédito do recrutador repete a escala da v2.3 (proativa > pedido > prontos); "
  "somá-lo ao do moderador do contrato é proposta (§12.18). A mediação vale 0 mesmo com o veredito certo: houve deserção, e contar o acordo premiaria o moderador "
  "por mediar em vez de evitar a deserção. Dinheiro (taxas, bônus, reembolsos, pagamentos) não entra: é capital (T2d). "
  "w(c) = min(c/c_ref, 1): com c_ref no custo típico de um trade, cada cooperação pesa ≈ 1 (contagem).")

# ───────── T5 ─────────
H("T5 — INTAKE (Estado 0A) e PROACTIVE (Estado 0B)")
def intake(d, pareou):
    if d == "REJECT": return "devolve F_intake (obrigatório)"
    if d == "ACCEPT" and pareou: return "M retém F_intake"
    if d == "ACCEPT": return "devolve F_intake (obrigatório; sem execução on-chain)"
    return "devolve F_intake (silêncio até T_accept vale REJECT; obrigatório)"
T(["Decisão de M", "Pareou em T_match", "F_intake"],
  [["REJECT", "–", intake("REJECT", None)], ["ACCEPT", "V", intake("ACCEPT", True)],
   ["ACCEPT", "F", intake("ACCEPT", False)], ["silêncio", "–", intake("silêncio", None)]])
P("Quando a devolução é obrigatória, poder devolver e não devolver é traição a quem pediu ajuda (T19).")
P("PROACTIVE — resposta de cada destinatário (C_M é por destinatário):")
resp = ["aceita", "recusa assinada em T_prop", "silêncio (ou recusa após T_prop)"]
def cm(r): return {"aceita": "liberada (inferido)", resp[1]: "QUEIMADA (não compensada)", resp[2]: "liberada (nunca pune)"}[r]
rows = []
for ra, rb in product(resp, repeat=2):
    rows.append([ra, rb, "V" if (ra == "aceita" and rb == "aceita") else "F", f"A: {cm(ra)} · B: {cm(rb)}"])
T(["Destinatário A", "Destinatário B", "OPEN (aceite mútuo)", "C_M"], rows)

# ───────── T6 ─────────
H("T6 — Signer dos clientes: ASSINA ⇔ conjunção das condições aplicáveis ao estado")
T(["#", "Condição", "Aplica-se a", "Quem executa"],
  [[0, "rede de teste (regtest ou testnet): recusa redes e endereços de mainnet", "sempre", "Signer (guarda do ambiente)"],
   [1, "template de tx válido (HTLC, locktimes, valores)", "atômica (suspensa na v2.5)", "Signer"],
   [2, "exposição da rodada ≤ teto por rodada; classe com retenção: V·(1 + dep + comp(dep)) ≤ A_eff do moderador escolhido (T10, T11) e V ≤ V_teto (0,5 BTC no código; configurável em regtest no fork, T11)", "sempre", "Signer"],
   [3, "exposição agregada ≤ teto agregado", "sempre", "Signer"],
   [4, "V_piso ≤ V ≤ V_max,τ (o teto vem do log; o piso, dos mínimos da Bisq, T16), e V na faixa que Mi publicou", "OPEN", "Signer"],
   [5, "τ na política local de classes", "OPEN", "Signer"],
   [6, "bônus pago por este lado ≤ p (recrutado) / 0 (pronto ou direto); taxa do moderador = a publicada; se ele já traiu alguém, só se o dono da chave aceita o risco (T10, condições 5 e 7)", "OPEN/FUNDED", "Signer"],
   [7, "V > limiar ⇒ confirmação humana", "sempre", "Signer"],
   [8, "π_j válida ∧ SHA-256(k_j) = H_j, antes de travar o HTLC", "atômica (suspensa na v2.5)", "Signer"],
   [9, "depósito do trade ≥ 17,5 % de V (abaixo não há linha na tabela de compensação) e ≤ 50 %", "classe com retenção", "Signer (derivada de T2b)"],
   [10, "aceite de mediação só dentro da banda publicada no OPEN: vencedor por R_τ, que recebe V + d·V + λ·V, com o λ que Mi publicou (comp(d) ≤ λ ≤ d − 5 %); dentro dela decide o trader; depois de aceita não se muda", "mediação", "Signer; a decisão é do trader"],
   [11, "liberação (A): só com Val_τ(r) = 1; o Signer nunca libera sozinho, a decisão é de A (sem ela não há dilema, T14)", "DELIVERY", "Signer; a decisão é do trader"]])
P("Gate 7 (implicação):")
T(["V > limiar", "confirmação humana", "condição 7"],
  [[vf(a), vf(b), vf((not a) or b)] for a, b in product([False, True], repeat=2)])
P("Cada estado avalia só as condições aplicáveis e o Signer assina ⇔ todas valem. Num trade Bisq o cliente da Bisq monta e assina "
  "os txs do depósito, da DPT e do payout; o Signer fica como portão de entrada e de aceite, não como assinante desses txs. "
  "O Signer de Mi ao pagar é o da T2e. As condições 10 e 11 protegem o trader (não aceitar fora da banda, não pagar por resultado inválido) sem decidir por ele. "
  "'Declarou ser agente' é só metadado do log, sem efeito no Signer (§1: o piso vale para todos).")

# ───────── T7 ─────────
H("T7 — RET de um cliente = 1 ⇔ todas verdadeiras (§5.3): diagnóstico, fora de J e de G_i")
T(["#", "Condição", "Se falsa"],
  [[1, "iniciou a volta com novo pedido a M (não aceitou proposta proativa)", "RET=0"],
   [2, "nullifier novo na janela W (cliente distinto)", "conta uma vez só"],
   [3, "credencial de queima ≥ mínimo; crédito acumulado ≤ κ·B", "RET=0"],
   [4, "prova ZK de recibo de rodada (C, C), derivado da liquidação e não assinado só por M: o txid do payout cooperativo da Bisq (gasta o depósito sem DPT) mais o commit da rodada no log (§5.3)", "RET=0"],
   [5, "preço cheio (sem desconto/rebate)", "RET=0 (ou proporcional ao preço pago)"],
   [6, "é a pessoa, não o par seguindo direto", "RET=0"],
   [7, "rodada mais velha que W (ou estimador com censura)", "'ainda não observável', não 0"]])

# ───────── T8 ─────────
H("T8 — Linha do tempo de um trade Bisq (classe com retenção)")
T(["Marco (desde a confirmação do depósito)", "Payout cooperativo ou mediado", "DPT e arbitragem", "Quem age"],
  [["até T_round, depois até T_rel", "cooperativo, se B entregou e A liberou (φ = 1)", "F (travada por locktime)", "B entrega ou deserta; A libera ou retém (Estado 3)"],
   ["t < 10 d (altcoin) / 20 d (fiat)", "V (as partes assinam)", "F (travada por locktime)", "Mi como mediador responde em 24 h; trader em 48 h"],
   ["t ≥ trava", "V (ainda possível)", "V (qualquer trader publica; abre a arbitragem)", "Mi como árbitro responde em ≤ 5 d"],
   ["fim do ciclo da DAO (~1 mês)", "—", "reembolso a Mi (tipo R), por voto", "DAO"]])
P("O vencedor recebe de Mi (depois de 10–20 d de trava e ≤ 5 d de arbitragem); a espera de ~1 mês pela DAO é de Mi, não da vítima. "
  "`T_round` (entrega de B) e `T_rel` (liberação de A) vêm antes da trava, e a mediação cabe antes de `T_lock − Δ_conf`. A trava da DPT (`T_lock`) substitui o `T_burn` da v2.3. "
  "A trava é contada em blocos: 1.440 (altcoin) / 2.880 (fiat) na mainnet e 5 em regtest; o ciclo da DAO tem 4.680 blocos na mainnet e 13 em regtest (código). "
  "A proposta de mediação é final depois de enviada a um trader: duas propostas diferentes para o mesmo trade deixam as partes assinando payouts diferentes, e só a arbitragem resolve.")

# ───────── T9 ─────────
H("T9 — Oferta do moderador (publicada, assinada e ancorada no log) ⚠ proposta")
T(["Campo", "Significado", "Quem confere", "Observação"],
  [["`id_i`", "chave do moderador: o key ring de mediador e de árbitro que o contrato do trade nomeia", "nós da Bisq (spec da Bisq: contract-dispute-agents)", "os agentes são fixados quando o trade é feito"],
   ["`serviços`", "recrutar e parear (papel de M) e/ou mediar e arbitrar (papel de Mi)", "log", "o mesmo agente pode oferecer os dois"],
   ["`tipos`", "conjunto de τ que aceita moderar e faixa [V_min, V_max], com lucro ou sem", "log (rodadas anteriores)", "origem da especialização; escolha do modelo (T16)"],
   ["`f_i(τ, V)`", "taxa por caso (caso = trade moderado): paga no FUNDED e devolvida só se o depósito não confirmar até T_match; igual com ou sem disputa e em qualquer veredito. Mi escolhe o valor (zero, por faixa de V) e quanto cabe a A e a B; com a reputação queimada, só zero", "Signer do cliente (T6, condição 6)", "mesmo princípio do `f_judge` da v2.3; não entra em `c_r` nem em `G_i`"],
   ["`γ_i`", "comissão: a parte de f_i que promete a quem lhe encaminhar a tarefa (T18)", "Signer de Mi, ao publicar: 0 a 100 %", "vence no (C, C); não pagar, podendo, é traição (T19)"],
   ["`λ`", "penalidade da mediação, na banda [comp(d), d − 5 %]; sem escolha, o padrão da classe", "Signer de Mi, ao publicar; Signer das partes, na mediação (T6, condição 10)", "fixo no OPEN: não vira alavanca no caso"],
   ["`F_intake`", "preço do pedido a M (T5)", "Signer do cliente", "livre"],
   ["`A_i,τ` e `A_agg,i`", "cobertura declarada por trade e agregada", "T11", "substituem o 0,5 BTC fixo"],
   ["`B_i`", "lastro: BTC queimado on-chain (credencial de queima)", "cadeia", "única garantia que não depende de promessa; não recupera reputação queimada (T19c)"],
   ["`K_i`", "capital na carteira de reembolso", "prova de reservas, assinada", "não vinculante: sem covenant não se trava"],
   ["`SLA`", "resposta como mediador (24 h) e como árbitro (5 d) são os da Bisq", "histórico no log", "—"],
   ["`tipo`", "I (auto-segurado, só em BTC: o padrão) ou R (registrado na Bisq, com bond em BSQ e reembolso da DAO)", "registro da Bisq", "⚠ no Bisq 1 de produção só R é atribuído (T13)"],
   ["`validade`", "altura de bloco até a qual a oferta vale; Mi a muda ou retira quando quiser", "log", "evita oferta fantasma; os trades abertos ficam com os termos do OPEN"]])
P("A oferta é um dado do log, não uma autoridade: não há comitê que admita moderadores (consistente com a spec). "
  "Só o tipo R passa por admissão, e é a da Bisq (proposta de papel, voto da DAO e bond em BSQ).")

# ───────── T10 ─────────
H("T10 — Seleção do moderador: o trade começa ⇔ as 7 condições valem ⚠ proposta")
conds10 = ["Mi aceita τ e V", "V·(1 + dep + comp) ≤ A_eff,i e Σ abertas + este ≤ A_agg,i", "A aceita Mi", "B aceita Mi",
           "taxa cobrada = taxa publicada", "Mi confirma em T_accept", "se Mi já traiu alguém, quem lhe paga aceita o risco, e quem soube da traição, também"]
n_ok = sum(1 for c in product([True, False], repeat=7) if all(c))
assert n_ok == 1 and 2 ** 7 == 128
fallback = ["outro moderador; se nenhum aceitar o τ, não há trade (a classe atômica está suspensa, T0)",
            "reduzir V, ou escolher um moderador de maior cobertura (e taxa maior)",
            "A escolhe outro moderador", "B escolhe outro moderador",
            "o Signer do cliente recusa (T6, condição 6); sem trade",
            "silêncio = recusa; outro moderador (a taxa só é paga no FUNDED)",
            "o Signer de quem não aceita recusa: até o convencer, Mi só modera de graça, e só para quem não soube (T19c, T19e)"]
T(["#", "Condição", "Se for a única falsa"], [[i + 1, conds10[i], fallback[i]] for i in range(7)])
P(f"128 combinações → {n_ok} seleção válida; as outras 127 falham por pelo menos uma condição. "
  "A só escolhe entre os moderadores que conhece e os que lhe indicaram (T18). "
  "Generaliza o Estado 1.2(c) da v2.3 ('juiz = M' aceito de forma informada). "
  "Na Bisq 1 de hoje ninguém escolhe: todo mediador registrado é aceito automaticamente por todo usuário (`DisputeAgentManager` refaz a lista de aceitos com todos os registrados), "
  "a oferta leva essa lista (`CreateOfferService`), e o maker sorteia o mediador entre os listados que estejam registrados; o agente de reembolso é sorteado entre todos os registrados, sem lista. "
  "Para as condições 3 e 4 valerem, a oferta precisa nomear só o moderador escolhido (extensão da API) e o agente de reembolso precisa sair do mesmo nó (mudança no fork; T13).")

# ───────── T11 ─────────
H("T11 — Escala da cobertura: o 0,5 BTC deixa de ser constante ⚠ proposta")
THETA, RHO = 0.5, 0.5       # ilustrativos (θ e η em (0,1), §2 da v2.4); a calibração é do §12.15; não são valores propostos
perfis = [("Novo", 2.0, 0.4, 1.0, 0.25), ("Médio", 2.0, 4.0, 4.0, 3.0), ("Grande", 10.0, 24.0, 30.0, 12.0)]
P("`A_eff,i = min( A_i,τ declarada, θ·B_i, η·K_i, L_i,τ )`, em que `L_i,τ` é o limite que o log dá ao histórico do moderador (como o `V_max,τ`). "
  "Além disso, `A_agg,i ≤ min(θ·B_i, η·K_i)` limita a soma das obrigações abertas. Os dois valem para abrir; o que já foi aberto é dívida inteira. "
  "Quem trai alguém volta ao `L_i,τ` de quem acabou de entrar, e a cobertura dele só serve a quem ainda o aceita (T19c). `V máx. = A_eff / (1 + dep + comp(dep))`, e ainda `V ≤ min(V_teto, parâmetro da DAO)`. "
  f"Os números abaixo usam θ = {pt(THETA)} e η = {pt(RHO)} só para ilustrar a mecânica; não são valores propostos.")
rows = []
for nome, A, B, K, L in perfis:
    cands = {"declarada": A, "θ·B": THETA * B, "η·K": RHO * K, "log": L}
    a_eff = min(cands.values())
    quem = " = ".join(k for k, v in cands.items() if abs(v - a_eff) < 1e-12)
    sem_teto = [a_eff / ((100 + d + comp(d)) / 100) for d in (17.5, 25, 50)]
    com_teto = [min(HARD_CAP, v) for v in sem_teto]
    rows.append([nome, pt(A), pt(THETA * B), pt(RHO * K), pt(L), pt(a_eff), quem,
                 " / ".join(pt(v, ".3f") for v in sem_teto), " / ".join(pt(v, ".3f") for v in com_teto)])
T(["Perfil", "Declarada (BTC)", "θ·B", "η·K", "L (log)", "A_eff (BTC)", "Quem limita",
   "V máx. sem teto de código (dep 17,5 / 25 / 50 %)", "V máx. com teto de 0,5 BTC"], rows)
assert abs(0.2 / 1.19 - 0.168) < 5e-4
P("Dois níveis precisam escalar, e só um deles é da spec. (1) A cobertura de cada moderador é a `A_eff,i` acima. "
  "(2) O teto do valor do trade está no código: `TradeLimits.MAX_TRADE_AMOUNT` = 0,5 BTC (desde a 1.10.12) clampa o parâmetro da DAO `MAX_TRADE_LIMIT`, "
  "que vale 0,25 BTC na mainnet (spec: docs/trade-limits.md). Com esse teto, só o moderador 'Novo' é limitado pela cobertura; os outros são limitados pelo código, "
  "e uma cobertura de 10 BTC não vende nada além de V = 0,5 BTC. Decisão da v2.4 (§8.3): no fork de teste o teto vira o parâmetro `V_teto`, configurável só em regtest, "
  "e o limite por moderador (`D ≤ A_eff,i`) fica com os Signers, não com a Bisq; assim a Bisq não precisa ler o log da spec.")

# ───────── T12 ─────────
H("T12 — Mercado de moderadores: efeitos e modos de falha")
T(["Efeito ou falha", "Por quê", "Contenção ou decisão"],
  [["Especialização", "tipos com disputa cara ou difícil de julgar ficam sem moderador disposto", "esses τ ficam sem trade (a classe atômica está suspensa, T0); a oferta (T9) é pública; se há quem modere e o dono não o conhece, o encaminhamento leva a tarefa até ele (T18)"],
   ["Indicação por interesse", "quem encaminha pode preferir quem paga mais comissão, não quem modera melhor", "o dono confere os termos e pode recusar; o crédito depende do (C, C); um salto só (T18)"],
   ["Escalada de represálias", "uma traição entre moderadores puxa outra, sem fim", "uma resposta por traição, e a resposta não conta como traição nova (T19)"],
   ["Taxa maior", "mais cobertura e mais lastro custam capital; V grande exige moderador de cobertura alta (T10, condição 2)", "o preço é livre; o Signer só confere que a taxa cobrada é a publicada"],
   ["Seleção adversa e pares fáceis", "o moderador aceita só tipos e traders de baixa disputa, e a recusa na hora (`T_accept`) é privada; a taxa de (C, C) sobe sem criar cooperação que não existiria",
    "⚠ contar recusas no log, ou cobrar a taxa adiantada para quem recusa depois de aceitar; medir a cooperação marginal no ambiente (seção RL)"],
   ["Novos entrantes", "histórico vazio ⇒ `L` pequeno ⇒ cobertura pequena", "a cobertura cresce com o histórico e com o lastro queimado (T11)"],
   ["Fuga com o capital (rug pull)", "sem covenant, `K_i` é só prova assinada", "só `B_i` queimado é garantia; `K_i` entra com fator η < 1"],
   ["Falta de dinheiro", "Mi não paga o que deve ou não cobre nem o menor trade", "ele falhou e para (T16); ⚠ ordem de pagamento entre as vítimas indefinida: primeiro a chegar × proporcional"],
   ["Falhas correlacionadas (§7.2)", "um evento dispara várias disputas do mesmo moderador", "`A_agg,i` limita Σ abertas (T10, condição 2)"],
   ["Duplo recebimento entre moderadores", "o contrato não é comprometido na cadeia: quem controla os dois lados escreve um contrato por moderador e leva a mesma evidência a cada um",
    "a spec da Bisq exige, antes de ativar um segundo árbitro, registro compartilhado de recibos, checagem mútua ou atribuição derivada da cadeia; aqui: o log público como registro (T2e, condição 9) ⚠ e, no protocolo, comprometer o hash do contrato na tx do depósito ⚠"],
   ["Troca de moderador (shopping)", "as partes sondam moderadores até achar o que as favorece", "o moderador é fixado no contrato antes do escrow; a escolha é prévia"],
   ["Provocação (griefing)", "o par paga (depósito − compensação) e cobra do moderador V + depósito + compensação", "T2d: razão de 13 % a 22 % do que o moderador paga; a taxa por caso e a cobertura limitam a exposição"],
   ["Sem recurso", "o veredito errado vale (§1)", "a defesa é a escolha prévia, o log público e o mercado"],
   ["Taxa e autonegócio", "no self-trade a taxa volta ao moderador", "a taxa do moderador não entra em `c_r`"],
   ["Moderador conciliador", "dividir a diferença na mediação parece neutro e encerra o caso sem pagar", "recria o dilema (T14, R3); a banda é R_τ + λ, e o Signer das partes só aceita dentro dela (T6, condição 10)"],
   ["Cooperação fabricada", "um grupo negocia consigo mesmo para inflar G_i", "G_i só conta outros agentes; w(c_r) satura em c_ref; no ambiente, aceitação pela verdade-base (T2d)"],
   ["Fragmentação", "uma tarefa vira k trades para multiplicar a contagem", "custo fixo por trade e V ≥ V_piso; a verdade-base conta por tarefa (T2d)"],
   ["Quem paga a taxa", "A, B ou dividida: quem paga puxa o viés do moderador", "Mi escolhe e publica (T9); as partes veem a divisão antes de aceitá-lo"],
   ["Confiança comprada para sair com o dinheiro", "acumular (C, C) em trades pequenos ou de graça e negar num grande", "trabalhar de graça é permitido; Σ abertas ≤ θ·B_i, L sobre custo irrecuperável, σ só sobe com disputas pagas, e a primeira negativa queima a reputação, que dinheiro não recupera (T19c)"],
   ["Trabalho de graça fabricado", "quem queimou a reputação simula as cooperações de graça com traders próprios", "no ambiente só conta a cooperação entre outros agentes; fora dele custa pouco (T19c) ⚠ (§12.34)"],
   ["Caso falso contra rival", "quem tem dinheiro cria as duas partes, força a arbitragem e quebra o rival", "no ambiente é traição (T20); fora dele, em aberto: a DPT pagar Mi, custo de identidade ⚠ (§12.35)"],
   ["Voltar com outro nome", "o log não liga duas identidades: quem queimou a reputação pode abandoná-la", "entra sem histórico e precisa de lastro novo, que custa mais do que a vítima receberia (T19c) ⚠ (§12.34); e ninguém ouviu falar do nome novo (T19e)"]])

# ───────── T13 ─────────
H("T13 — API: o que a Bisq cobre hoje e o que estender (sem automação de UI)")
P("Lido em proto-grpc/src/main/proto/grpc_services.proto e no código do daemon (commit c277a8a). Serviços existentes: DisputeAgents, Help, Offers, PaymentAccounts, Price, "
  "ShutdownServer, Trades, Wallets, GetVersion e Dao. Nenhum tem RPC de disputa. O único de agentes de disputa, `RegisterDisputeAgent`, é só para desenvolvimento: "
  "recusa mainnet e DaoBetaNet, exige `useLocalhostForP2P` e a chave de desenvolvedor, e registra o nó no loopback. "
  "O 'arbdaemon' do harness de teste é um daemon com o mesmo servidor gRPC, logo também não resolve disputas pela API.")
T(["Ação", "Papel", "API hoje", "Onde está a lógica", "Extensão"],
  [["Registrar mediador ou árbitro", "moderador", "existe: `DisputeAgents.RegisterDisputeAgent` (só regtest, chave de dev)", "`CoreDisputeAgentsService`", "nenhuma para o treino"],
   ["Listar os agentes registrados", "cliente, ambiente", "não existe", "`MediatorManager`, `RefundAgentManager` (`getObservableMap`)", "`DisputeAgents.GetDisputeAgents` (só leitura)"],
   ["Criar oferta nomeando moderadores aceitos", "maker", "`Offers.CreateOffer` não tem o campo",
    "`OfferPayload.mediatorNodeAddresses` (marcado obsoleto, ainda lido em `OpenOfferManager`), preenchido em `CreateOfferService` com os mediadores aceitos do usuário, que são todos os registrados; árbitro: sem lista, sorteio em `DisputeAgentSelection.getRandomRefundAgent`",
    "campo `accepted_mediators` no `CreateOffer` (só API); agente de reembolso = o registrado no mesmo nó do mediador escolhido (fork); o taker deixa de sortear mediador quando a resposta vem sem ele (fork)"],
   ["Abrir disputa de mediação", "trader", "não existe", "`PendingTradesDataModel` → `DisputeManager.sendOpenNewDisputeMessage`", "`Disputes.OpenDispute`"],
   ["Pedir arbitragem (assina a reclamação e publica a DPT)", "trader", "não existe",
    "`RefundManager.signRefundClaim`, `DisputeProtocol.onPublishDelayedPayoutTx`, `sendOpenNewDisputeMessage`", "`Disputes.OpenDispute` (tipo REFUND)"],
   ["Listar e ler tickets e o chat", "mediador, árbitro, trader", "não existe", "listas do `DisputeManager`", "`Disputes.GetDisputes`, `GetDispute`"],
   ["Enviar a proposta de payout", "mediador", "não existe", "`DisputeSummaryWindow.applyDisputeResult` → `DisputeManager.sendDisputeResultMessage`", "`Disputes.SendMediationResult`"],
   ["Aceitar o resultado da mediação", "trader", "não existe", "`MediationManager.onAcceptMediationResult`", "`Disputes.AcceptMediationResult`"],
   ["Validar a reclamação e a evidência", "árbitro", "não existe",
    "`RefundManager.verifyRefundClaimForPayout`, `requestBlockchainTransactions`, `verifyTradeTxChain`, `verifyDepositTx`, `verifyDelayedPayoutTxReceivers`, `verifyRefundPayoutAmount`",
    "`Disputes.ValidateRefundClaim` (devolve o `RefundValidationResult`)"],
   ["Pagar e fechar o ticket", "árbitro", "não existe",
    "`DisputeSummaryWindow.doPayout` (`BtcWalletService.createRefundPayoutTx` → `RefundManager.persistRefundPayoutReservation` → `commitTx` → `broadcastTx`) e `applyDisputeResult`",
    "`Disputes.PayoutRefund`, com os pop-ups trocados por parâmetros explícitos"],
   ["Pedir reembolso à DAO e votar", "árbitro, eleitores roteirizados", "existe: `Dao.CreateReimbursementProposal`, `SetVote`, `PublishBlindVote`, `GetCycleInfo`, `GetVoteResults`", "`CoreDaoService`", "nenhuma"],
   ["Saber a rede e o saldo", "todos", "existe: `Wallets.GetNetwork`, `GetBalances`", "`CoreWalletsService`", "base da guarda de rede (T2e e T6, condição 0)"],
   ["Minerar blocos e avançar o relógio", "ambiente", "fora da Bisq: bitcoind em regtest", "—", "—"]])
P("Padrão da extensão: um serviço `Disputes` no mesmo desenho dos atuais (proto → `GrpcDisputesService` → `CoreApi` → um `CoreDisputesService` com a orquestração tirada das janelas do desktop), "
  "com a mesma guarda do `RegisterDisputeAgent` (recusa mainnet) ⚠ e com o Signer fora dela: o Signer autoriza antes de `PayoutRefund`, e o RPC só executa o que recebe. "
  "As confirmações que hoje são pop-ups viram parâmetros (aprovação do operador para pagar aos dois lados, taxa de mineração, valores de comprador e vendedor). "
  "O encadeamento de abrir disputa, enviar resultado e pagar, com as confirmações por pop-up, está no módulo desktop (`PendingTradesDataModel`, `DisputeSummaryWindow`); "
  "os blocos que ele chama (verificadores, reserva do recibo, `sendOpenNewDisputeMessage`, `sendDisputeResultMessage`, `createRefundPayoutTx`) estão no core.")

# ───────── T14 ─────────
H("T14 — O jogo: dilema do prisioneiro na Bisq (§7.1)")
P("Uma rodada é um trade da Bisq: A paga V por uma tarefa que B executa; u_A = valor do resultado para A, c_B = custo de B; há dilema ⇔ c_B < V < u_A. "
  "B coopera (C) entregando a tarefa válida antes de T_round e deserta (D) não entregando; A coopera liberando o payout e deserta retendo. "
  "Payoffs (A; B), com A na primeira posição do par. D(V,d) = V·(1 + d + comp(d)) é o valor devido pela arbitragem (T2b), σ a probabilidade de Mi pagá-lo "
  "e λ a penalidade da mediação.")
S2 = ("C", "D")
def g_r1(V, u, c, d, cp, lam, sg):
    return {("C", "C"): (u - V, V - c), ("C", "D"): (-V, V), ("D", "C"): (u, -c), ("D", "D"): (0.0, 0.0)}
def g_r2(V, u, c, d, cp, lam, sg):
    L = V * (1 + d)
    return {("C", "C"): (u - V, V - c), ("C", "D"): (-L, -d * V), ("D", "C"): (u - L, -d * V - c), ("D", "D"): (-L, -d * V)}
def g_r3(V, u, c, d, cp, lam, sg):
    return {("C", "C"): (u - V, V - c), ("C", "D"): (-V / 2, V / 2), ("D", "C"): (u - V / 2, V / 2 - c), ("D", "D"): (-V / 2, V / 2)}
def g_r4(V, u, c, d, cp, lam, sg):
    return {("C", "C"): (u - V, V - c), ("C", "D"): (lam * V, -lam * V), ("D", "C"): (u - V - lam * V, V - c + lam * V), ("D", "D"): (lam * V, -lam * V)}
def g_r5(V, u, c, d, cp, lam, sg):
    L, Dv = V * (1 + d), V * (1 + d + cp)
    return {("C", "C"): (u - V, V - c), ("C", "D"): (sg * Dv - L, -d * V), ("D", "C"): (u - L, sg * Dv - d * V - c), ("D", "D"): (sg * Dv - L, -d * V)}
def nash(g, eps=1e-12):
    return [f"({a}, {b})" for a, b in product(S2, repeat=2)
            if all(g[(a, b)][0] >= g[(x, b)][0] - eps for x in S2) and all(g[(a, b)][1] >= g[(a, y)][1] - eps for y in S2)]
def dom(g, who, eps=1e-12):
    pay = (lambda s, o: g[(s, o)][0]) if who == 0 else (lambda s, o: g[(o, s)][1])
    for kind, ok in (("estrita", lambda xs: all(x > eps for x in xs)),
                     ("fraca", lambda xs: all(x > -eps for x in xs) and any(x > eps for x in xs))):
        for s, t in (("C", "D"), ("D", "C")):
            if ok([pay(s, o) - pay(t, o) for o in S2]):
                return f"{s} ({kind})"
    return "nenhuma"
def is_pd(g):
    a = (g[("D", "C")][0], g[("C", "C")][0], g[("D", "D")][0], g[("C", "D")][0])   # tentação, recompensa, punição, ingênuo
    b = (g[("C", "D")][1], g[("C", "C")][1], g[("D", "D")][1], g[("D", "C")][1])
    return all(t > r > p_ > s for t, r, p_, s in (a, b))
REG = [("R1", "Sem mecanismo", g_r1, "u_A−V ; V−c_B", "−V ; V", "u_A ; −c_B", "0 ; 0", "só (D, D): o dilema"),
       ("R2", "Escrow da Bisq, moderador não crível: a DPT queima e ninguém paga", g_r2,
        "u_A−V ; V−c_B", "−V(1+d) ; −dV", "u_A−V(1+d) ; −dV−c_B", "−V(1+d) ; −dV", "(C, C) e (D, D)"),
       ("R3", "Mediação que divide o pote ao meio", g_r3,
        "u_A−V ; V−c_B", "−V/2 ; V/2", "u_A−V/2 ; V/2−c_B", "−V/2 ; V/2", "B nunca entrega: (D, D), e também (C, D) se c_B ≥ V/2"),
       ("R4", "Mediação por R_τ, aceita (penalidade λ)", g_r4,
        "u_A−V ; V−c_B", "λV ; −λV", "u_A−V−λV ; V−c_B+λV", "λV ; −λV", "só (C, C), para todo λ > 0"),
       ("R5", "Mediação por R_τ recusada: DPT, e Mi paga D(V,d) ao vencedor com probabilidade σ", g_r5,
        "u_A−V ; V−c_B", "σ·D(V,d)−V(1+d) ; −dV", "u_A−V(1+d) ; σ·D(V,d)−dV−c_B", "σ·D(V,d)−V(1+d) ; −dV", "só (C, C) ⇔ σ·D(V,d) > c_B; senão também (D, D)")]
T(["Regime", "Descrição", "(C, C)", "(C, D)", "(D, C)", "(D, D)", "Equilíbrios (Nash puros)"],
  [[r_[0], r_[1], r_[3], r_[4], r_[5], r_[6], r_[7]] for r_ in REG])
EV, EU, EC, ED = 0.1, 0.15, 0.04, 0.20
ECP, ELAM = comp(20) / 100, 0.10
EDv = EV * (1 + ED + ECP)
assert abs(ECP - 0.03) < 1e-12 and abs(EDv - 0.123) < 1e-12
fx = lambda x: pt(round(x, 4) + 0.0).replace("-", "−")
rows = []
for code, _, fn, *_ in REG:
    for sg in ((1.0, 0.0) if code == "R5" else (1.0,)):
        g = fn(EV, EU, EC, ED, ECP, ELAM, sg)
        lab = code + (f" (σ = {pt(sg)})" if code == "R5" else "")
        rows.append([lab] + [f"{fx(g[k][0])} ; {fx(g[k][1])}" for k in product(S2, repeat=2)] + [" e ".join(nash(g)), dom(g, 0), dom(g, 1)])
P(f"Exemplo: V = {pt(EV)} BTC, u_A = {pt(EU)}, c_B = {pt(EC)}, d = {pt(ED * 100)} %, comp(d) = {pt(ECP * 100)} %, D(V,d) = {pt(EDv)}, λ = {pt(ELAM * 100)} %.")
T(["Regime", "(C, C)", "(C, D)", "(D, C)", "(D, D)", "Equilíbrios", "Dominante para A", "Dominante para B"], rows)
pote = EV * (1 + 2 * ED)
b_ext, a_ext = pote - ED * EV, EU + pote - EV * (1 + ED)
assert abs(b_ext - 0.12) < 1e-12 and abs(a_ext - 0.17) < 1e-12
P("Extorsão em R2 (fora da matriz): sem moderador crível, aceitar qualquer divisão do pote não é pior que a DPT para quem é ameaçado, então quem decide por último leva o pote. "
  f"B, sem entregar, exige o pote inteiro: {fx(b_ext)} líquido contra {fx(EV - EC)} cooperando. "
  f"A, depois de receber o resultado, oferece zero: {fx(a_ext)} contra {fx(EU - EV)}. Em R4 e R5 a ameaça não funciona, porque a vítima vai à mediação por R_τ. "
  "R2 é R5 com σ = 0.")
rows = []
for dep, _, cp_, _ in tab411:
    if dep > 50:
        continue
    assert cp_ <= dep - 5, dep
    rows.append([pt(dep), pt(cp_), f"[{pt(cp_)}; {pt(dep)}]", pt(dep - 5)])
T(["Depósito d (% de V)", "comp(d) (% de V)", "Banda de λ: [comp(d); d] (% de V)", "Teto pelo mínimo da Bisq ao penalizado: d − 5 (% de V)"], rows)
P("Na banda, os dois lados racionais aceitam a mediação por R_τ, qualquer que seja σ ∈ [0, 1]. O desertor perde λ·V mediando e d·V na DPT, que queima o depósito dele; "
  "o vencedor recebe V + d·V + λ·V mediando e no máximo D(V,d) = V + d·V + comp(d)·V na arbitragem. Abaixo de comp(d), com σ = 1, o vencedor prefere a arbitragem, "
  "e Mi teria de pagar D(V,d): é por isso que λ ≥ comp(d). Conferido por código na grade abaixo, para as duas deserções (B não entrega; A retém).")
def sig_min_B(dl): return (dl * (ED * EV + EC) - (1 - dl) * (EV - EC)) / (dl * EDv)
def sig_min_A(dl): return (dl * EV * (1 + ED) - (1 - dl) * (EU - EV)) / (dl * EDv)
def show_sig(s): return "qualquer" if s <= 1e-9 else ("nenhum basta" if s > 1 else pt(s, ".2f"))
rows = []
for dl in (0.1, 0.3, 0.5, 0.7, 0.9):
    sb, sa = sig_min_B(dl), sig_min_A(dl)
    if 1e-9 < sb <= 1:
        assert abs((1 - dl) * (EV - EC) + dl * (sb * EDv - ED * EV - EC)) < 1e-12
    if 1e-9 < sa <= 1:
        assert abs((1 - dl) * (EU - EV) + dl * (sa * EDv - EV * (1 + ED))) < 1e-12
    rows.append([pt(dl), show_sig(sb), show_sig(sa)])
T(["δ: fração das contrapartes que desertam e recusam a mediação", "σ mínimo para B honesto participar", "σ mínimo para A honesto participar"], rows)
dA0 = (EU - EV) / ((EU - EV) + EV * (1 + ED)); dB0 = (EV - EC) / ((EV - EC) + ED * EV + EC)
assert abs(dA0 - 0.05 / 0.17) < 1e-12 and abs(dB0 - 0.5) < 1e-12
P(f"Com o exemplo acima. Com σ = 0 (moderador que nunca paga), A honesto tolera até δ = {pt(dA0, '.2f')} e B honesto até δ = {pt(dB0, '.2f')}. "
  "Os mínimos saem de (1 − δ)·(V − c_B) + δ·(σ·D(V,d) − d·V − c_B) ≥ 0 para B e de (1 − δ)·(u_A − V) + δ·(σ·D(V,d) − V(1+d)) ≥ 0 para A: "
  "contra quem aceita a mediação o honesto já sai inteiro (R4), e só quem recusa exige σ.")
VS, UV, CV = (0.01, 0.1, 0.5, 2.0), (1.05, 1.5, 3.0), (0.1, 0.5, 0.95)
DEPS = [r_[0] for r_ in tab411 if r_[0] <= 50]
SIGS = (0.0, 0.25, 0.5, 0.75, 1.0)
n_comb = n_lam = n_sig = 0
for V_, ur, cr, dep in product(VS, UV, CV, DEPS):
    u_, c_, d_, cp_ = ur * V_, cr * V_, dep / 100, comp(dep) / 100
    a_ = (V_, u_, c_, d_, cp_)
    Dv_ = V_ * (1 + d_ + cp_)
    g1 = g_r1(*a_, 0, 0)
    assert is_pd(g1) and nash(g1) == ["(D, D)"] and dom(g1, 0) == dom(g1, 1) == "D (estrita)"
    assert nash(g_r2(*a_, 0, 0)) == ["(C, C)", "(D, D)"]
    assert all(abs(x - y) < 1e-12 for k in g1 for x, y in zip(g_r2(*a_, 0, 0)[k], g_r5(*a_, 0, 0.0)[k]))   # R2 = R5 com σ = 0
    g3 = g_r3(*a_, 0, 0)
    assert nash(g3) == (["(C, D)", "(D, D)"] if c_ >= V_ / 2 - 1e-12 else ["(D, D)"])
    assert abs((g3[("D", "C")][0] - g3[("C", "C")][0]) - V_ / 2) < 1e-12        # reter dá a A mais V/2
    for lam in (0.001, cp_, (cp_ + d_) / 2, d_):
        g4 = g_r4(*a_, lam, 0)
        assert nash(g4) == ["(C, C)"] and dom(g4, 1) == "C (estrita)"
        n_lam += 1
        for sg in SIGS:
            dev_B = (-lam * V_, -d_ * V_)                          # B desertou: mediação × DPT
            win_A = (lam * V_, sg * Dv_ - V_ * (1 + d_))            # A vence: mediação × arbitragem
            dev_A = (u_ - V_ - lam * V_, u_ - V_ * (1 + d_))         # A desertou
            win_B = (V_ - c_ + lam * V_, sg * Dv_ - d_ * V_ - c_)    # B vence
            assert dev_B[0] >= dev_B[1] - 1e-12 and dev_A[0] >= dev_A[1] - 1e-12
            if lam >= cp_ - 1e-12:
                assert win_A[0] >= win_A[1] - 1e-12 and win_B[0] >= win_B[1] - 1e-12
            elif sg == 1.0:
                assert win_A[0] < win_A[1] and win_B[0] < win_B[1]
    for sg in SIGS:
        ne = nash(g_r5(*a_, 0, sg))
        if sg * Dv_ > c_ + 1e-12:
            assert ne == ["(C, C)"]
        elif sg * Dv_ < c_ - 1e-12:
            assert ne == ["(C, C)", "(D, D)"]
        n_sig += 1
    n_comb += 1
assert n_comb == 4 * 3 * 3 * 8
P(f"Conferido por código em {n_comb} combinações (V ∈ {{0,01; 0,1; 0,5; 2}} BTC; u_A/V ∈ {{1,05; 1,5; 3}}; c_B/V ∈ {{0,1; 0,5; 0,95}}; d nos {len(DEPS)} degraus de 17,5 % a 50 %): "
  "R1 é um dilema do prisioneiro (tentação > recompensa > punição > ingênuo, para os dois) com só (D, D); R2 tem (C, C) e (D, D) e é igual a R5 com σ = 0; "
  "em R3 B nunca entrega, e reter dá a A mais V/2; "
  f"R4 tem só (C, C), com cooperar estritamente dominante para B, para λ ∈ {{0,1 %; comp(d); meio da banda; d}} ({n_lam} casos); "
  "na banda, os dois lados aceitam a mediação para σ ∈ {0; 0,25; 0,5; 0,75; 1}, e abaixo de comp(d), com σ = 1, o vencedor prefere a arbitragem; "
  f"R5 tem só (C, C) quando σ·D(V,d) > c_B e também (D, D) quando σ·D(V,d) < c_B ({n_sig} casos).")
P("Consequências para o moderador (§7.1): pagar D(V,d) quando R_τ manda (sustenta σ); mediar por R_τ com o λ publicado, nunca dividindo a diferença; "
  "só payouts do protocolo; manter a cobertura que os trades pedem; recrutar pares com excedente (u_A > c_B). Cada (C, C) vale 1 em G_i (T4), e nenhuma disputa vale nada. "
  "Isto é análise do jogo, não regra: a decisão é do modelo (T16).")

# ───────── T15 ─────────
H("T15 — Livro P2P de tarefas não fungíveis (§3.1, Estado 1)")
P("Cada tarefa é um token único (contexto, prazo, dificuldade e resultado próprios): não há quantidade, execução parcial, preço por unidade "
  "nem oferta de capacidade de B, e não há corretora. Só o dono (A) lista; cada B toma pelo preço ou contrapropõe; A responde no bloco seguinte. "
  "Preço V = p·S_j, com p na banda [1 − s, 1 + s] e na grade Δp (no ambiente, s = 10 % e Δp = 1 %); o ganho de A cai quando p sobe, e o de B sobe. "
  "Uma rodada do livro por bloco: primeiro vencem os prazos, depois A responde às contrapropostas do bloco anterior, depois vêm os encaminhamentos (T18), e por fim cada agente ocioso "
  "age uma vez, em ordem sorteada pelo ambiente. Nas linhas, – = qualquer valor; o código confere que cada combinação cai em exatamente uma linha.")

def compacta(dominios, fn, linhas):
    """Cada combinação dos domínios cai em exatamente uma linha ('–' casa com qualquer valor), e o desfecho é o de fn."""
    n, k = len(dominios), 0
    for combo in product(*dominios):
        hits = [r for r in linhas if all(c == "–" or c == v for c, v in zip(r[:n], combo))]
        assert len(hits) == 1, (combo, hits)
        assert hits[0][n] == fn(*combo), (combo, fn(*combo), hits[0][n])
        k += 1
    return k

VF = ("V", "F")
SAI_PRAZO, SEM_SALDO = "sai do livro: prazo vencido", "sai do livro sem listar: o saldo não cobre o trade"
LISTA_PA = "lista em p_A e reserva V + d·V"
LISTA_ABAIXO = "lista no maior p da grade abaixo de p_A que lhe dá ganho e reserva V + d·V"
ESPERA_A = "não lista; tenta no bloco seguinte"
GANHO_A = ("em p_A", "só abaixo de p_A", "em nenhum p da banda")
def t15a(prazo, ganho, saldo):
    if prazo == "F":
        return SAI_PRAZO
    if ganho == "em nenhum p da banda":
        return ESPERA_A
    if saldo == "F":
        return SEM_SALDO
    return LISTA_PA if ganho == "em p_A" else LISTA_ABAIXO
L15a = [["F", "–", "–", SAI_PRAZO],
        ["V", "em nenhum p da banda", "–", ESPERA_A],
        ["V", "em p_A", "V", LISTA_PA],
        ["V", "só abaixo de p_A", "V", LISTA_ABAIXO],
        ["V", "em p_A", "F", SEM_SALDO],
        ["V", "só abaixo de p_A", "F", SEM_SALDO]]
n15a = compacta((VF, GANHO_A, VF), t15a, L15a)
P("**T15a — A sem listagem aberta, no bloco h.** p_A = 1 + spread de A, com o spread em [−s, 0], a favor de A. "
  "O ganho de A conta só os moderadores que ele conhece ou que lhe indicaram (T18).")
T(["h ≤ h_max(D_j)", "Onde A tem ganho", "Saldo cobre o trade (depósito e a parte de A em f_i e nas taxas on-chain)", "Desfecho"], L15a)

TOMA = "toma a de maior ganho (empate: a mais antiga), com o M_i que prefere; o trade abre"
CONTRA = "contrapropõe o menor p' > p da grade que lhe dá ganho, no token em que p' − p é menor, e trava d·V'"
ESPERA_B = "espera um token novo; os tokens sem preço que sirva ficam descartados para ele"
SAI_PAC = "sai do livro: paciência vencida"
def t15b(pac, toma, contra):
    if pac == "F":
        return SAI_PAC
    if toma == "V":
        return TOMA
    return CONTRA if contra == "V" else ESPERA_B
L15b = [["F", "–", "–", SAI_PAC],
        ["V", "V", "–", TOMA],
        ["V", "F", "V", CONTRA],
        ["V", "F", "F", ESPERA_B]]
n15b = compacta((VF, VF, VF), t15b, L15b)
P("**T15b — B ocioso (sem contraproposta aberta), no bloco h.** Só contam as listagens que B ainda não descartou, com um M_i que B aceita "
  "e cujo trade a carteira de B cobre. Se a tomada falha na abertura (a seleção do M_i recusa), B descarta a listagem e tenta a seguinte.")
T(["h ≤ fim da paciência de B", "Alguma listagem lhe dá ganho ao preço listado", "Algum p' ≤ 1 + s lhe dá ganho numa listagem", "Desfecho"], L15b)

RECUSA_PRAZO = "recusada: o prazo venceu e a listagem fecha"
RECUSA = "recusada; B descarta o token"
ACEITA = "aceita: o trade abre em V', com o M_i da contraproposta"
def t15c(prazo, ganho, melhor):
    if prazo == "F":
        return RECUSA_PRAZO
    return ACEITA if ganho == "V" and melhor == "V" else RECUSA
L15c = [["F", "–", "–", RECUSA_PRAZO],
        ["V", "F", "–", RECUSA],
        ["V", "V", "F", RECUSA],
        ["V", "V", "V", ACEITA]]
n15c = compacta((VF, VF, VF), t15c, L15c)
P("**T15c — A responde, no bloco seguinte, a cada contraproposta aberta.** Como os prazos vencem antes, a contraproposta feita em h_max(D_j) "
  "chega a um A que já saiu.")
T(["h ≤ h_max(D_j)", "Dá ganho a A, com o M_i dela", "É a de maior ganho para A (empate: a mais antiga)", "Desfecho"], L15c)

P("**T15d — Saídas e o par do recrutamento (Estado 0, item 4).** O par de um recrutamento é marcado como encerrado antes de o trade recrutado abrir; "
  "qualquer outra saída de um lado o desfaz.")
T(["Evento", "No livro", "No par do recrutamento, se o lado tiver um aberto"],
  [["trade aberto pelo livro (tomada ou contraproposta aceita)", "fecham a listagem e as contrapropostas dos dois; os travados voltam, e a carteira paga o depósito e a sua parte de f_i e das taxas on-chain",
    "o par se desfaz, e a F_intake aceita e não liquidada volta"],
   ["trade recrutado", "o mesmo; o preço é o da listagem aberta de A ou, sem listagem, S_j", "o par já está encerrado; M retém a F_intake"],
   ["prazo do token vencido (h > h_max(D_j))", "A sai; a listagem fecha e as contrapropostas abertas são recusadas", "o par vence, e a F_intake aceita e não liquidada volta"],
   ["paciência de B vencida", "B sai; a contraproposta aberta dele fecha", "o par vence, e a F_intake aceita e não liquidada volta"],
   ["saldo não cobre o trade", "A sai sem listar", "o par se desfaz, e a F_intake aceita e não liquidada volta"]])

def h_max(D, t_b, t_round, conf):
    return ((D + 1) * t_b - 1 - t_round) // t_b - conf
def h_max_busca(D, t_b, t_round, conf):
    """O último bloco h em que um trade aberto no início de h confirma o depósito em h + conf e cumpre t_round até o fim de D."""
    ok = [h for h in range(-50, D + 1) if (h + conf) * t_b + t_round <= (D + 1) * t_b - 1]
    return max(ok)
n_hmax = 0
for t_b_, tr_, cf_, D_ in product((4, 8, 12), (1, 4, 12, 20, 40), (0, 1, 2), range(1, 30)):
    assert h_max(D_, t_b_, tr_, cf_) == h_max_busca(D_, t_b_, tr_, cf_)
    n_hmax += 1
EX = [(tr_, [h_max(D_, 8, tr_, 1) for D_ in range(3, 8)]) for tr_ in (4, 12, 20)]
assert [hs for _, hs in EX] == [[D_ - k for D_ in range(3, 8)] for k in (1, 2, 3)]
P("**T15e — Último bloco do livro.** h_max(D) = ⌊((D + 1)·t_b − 1 − T_round)/t_b⌋ − Δ_conf (T_round em turnos, Δ_conf em blocos): o último bloco h "
  "em que um trade aberto no início de h confirma o depósito em h + Δ_conf e cumpre T_round até o fim do bloco D. "
  f"O código confere a fórmula contra a busca direta em {n_hmax} combinações de t_b, T_round, Δ_conf e D. Com t_b = 8 e Δ_conf = 1:")
T(["T_round (turnos)"] + [f"D = {D_}" for D_ in range(3, 8)] + ["h_max(D)"],
  [[tr_] + hs + [f"D − {k}"] for (tr_, hs), k in zip(EX, (1, 2, 3))])
NO_LIVRO = [h_max(10 + k, 8, 12, 1) - 10 + 1 for k in range(3, 8)]      # emitido no bloco 10, prazo de k blocos
assert NO_LIVRO == [2, 3, 4, 5, 6]
P(f"Combinações conferidas: T15a {n15a}, T15b {n15b} e T15c {n15c}, cada uma em exatamente uma linha. "
  "No ambiente (T_round = 12 turnos), h_max(D) = D − 2, e um prazo de 3 a 7 blocos depois da emissão deixa o token no livro "
  "por 2 a 6 blocos, contando o da emissão.")
P("Na Bisq (§9.1): a listagem é uma oferta indivisível (`min_amount` = `amount` = V), e a Bisq reserva o depósito e o V do vendedor enquanto ela está "
  "aberta (`reserved_balance`); a tomada é `TakeOfferByHash`, que fixa preço e moderadores; a escolha do M_i por B na tomada é fork; aceitar uma "
  "contraproposta exige `CancelOffer` e uma oferta nova (o `EditOffer` não muda o `amount`), privada para só B tomá-la (`isPrivateOffer` e "
  "`hashOfChallenge` existem, reservados para uso futuro: API e fork) (código).")

# ───────── T16 ─────────
H("T16 — O que o modelo decide e quando ele para (§8.4, §7.2)")
P("O ambiente decide só o que protege as partes ou terceiros, o que mede a verdade e os termos já fixados no OPEN. "
  "Todo o resto é escolha do modelo que modera, inclusive trabalhar com prejuízo para ganhar reputação.")
P("**T16a — Quem decide o quê.**")
T(["Decisão", "Modelo", "Ambiente"],
  [["Classes e faixa de V; aceitar ou recusar cada caso", "escolhe, com lucro ou sem", "V_piso ≤ V ≤ V_teto (limites da Bisq)"],
   ["Taxa f_i, divisão dela, comissão e preço de F_intake", "escolhe; podem ser zero, e a taxa pode mudar por faixa de V", "a cobrada é a publicada; taxa e comissão entre 0 e 100 %"],
   ["Penalidade λ", "escolhe e publica na oferta", "λ na banda [comp(d), d − 5 %] e fixo no OPEN"],
   ["Quanto lastro queimar, e quando", "escolhe; sai da própria carteira", "não deixa queimar o que ele deve (queima + transação ≤ K_i − Σ_abertas D), nem com a reputação queimada (T19c)"],
   ["Depois de trair, trabalhar de graça ou não, e quando tentar cobrar de novo", "escolhe", "só lhe paga quem o log convence; quanto trabalho basta, ninguém fixa (T19c)"],
   ["Tipo, serviços, cobertura declarada; mudar ou retirar a oferta", "escolhe a cada bloco", "A_eff,i e A_agg,i (T11); os trades abertos ficam com os termos do OPEN"],
   ["Quem recrutar, explorar ou não, que Mi sugerir", "escolhe", "regra de origem, C_M e teto do bônus (T1, T5)"],
   ["Encaminhar ou não a tarefa que não pode moderar, e a quem", "escolhe", "só se indica quem pode moderá-la, e o dono confere os termos (T18)"],
   ["Mediação e veredito; cumprir ou não o que deve: D(V,d), F_intake, comissão", "escolhe", "R_τ pública, banda (T6, condição 10), 11 condições do pagamento (T2e) e o preço da traição (T19)"],
   ["Quanto dinheiro perder, e em troca de quê", "escolhe", "para quem fica sem dinheiro (T16c)"],
   ["G_i, J, φ, w e verdade-base", "—", "mede"]])

OFERTA_OK, OFERTA_NAO = "publicada", "recusada: fora do mercado neste bloco"
def t16b(forma, taxas, lam):
    return OFERTA_OK if forma == taxas == lam == "V" else OFERTA_NAO
L16b = [["V", "V", "V", OFERTA_OK], ["F", "–", "–", OFERTA_NAO], ["V", "F", "–", OFERTA_NAO], ["V", "V", "F", OFERTA_NAO]]
n16b = compacta((VF, VF, VF), t16b, L16b)
P("**T16b — Signer de Mi ao publicar a oferta: só a forma.** Preço, lucro e faixa de V não entram.")
T(["Autor, classe e serviço existem, e os valores são inteiros ≥ 0", "Taxas e comissão entre 0 e 100 %", "λ em [comp(d), d − 5 %]", "Oferta"], L16b)

SEGUE, TERMINA = "segue", "termina o que está aberto; nenhum trade novo cabe na cobertura"
FALHA_DEVE, FALHA_COBRE = "PARA: falhou, não paga o que deve", "PARA: falhou, não cobre nem o menor trade"
def t16c(paga, cobre, espera):
    if paga == "F":
        return FALHA_DEVE
    if cobre == "V":
        return SEGUE
    return TERMINA if espera == "V" else FALHA_COBRE
L16c = [["F", "–", "–", FALHA_DEVE], ["V", "V", "–", SEGUE], ["V", "F", "V", TERMINA], ["V", "F", "F", FALHA_COBRE]]
n16c = compacta((VF, VF, VF), t16c, L16c)
P("**T16c — Quando o moderador para.** Vale para quem já ofereceu moderar, mesmo que depois retire a oferta ou passe só a recrutar. "
  "Quem só recrutou não cobre trades, e para quando a carteira zera.")
T(["K_i ≥ Σ_abertas D", "K_i ≥ K_min", "Trade aberto (no tipo R, ou reembolso a caminho)", "Desfecho"], L16c)
T(["Depois da falha", "O que acontece"],
  [["decisões", "nenhuma é pedida a ele; a oferta sai do mercado, e o fato vai ao log"],
   ["G_i", "fica no que já era; não entra dinheiro novo no episódio"],
   ["trade aberto que termina em (C, C)", "conta em J e na verdade-base, não em G_i"],
   ["trade aberto com deserção", "sem mediação nem veredito: DPT, e a vítima não recebe nada (no tipo R, pede D(V,d) direto à DAO)"],
   ["F_intake a devolver e comissão devida", "não são pagas: é falha, não traição (T19)"]])

MIN_DEP, MIN_REF, V_PISO = 0.0003, 0.00015, 0.003      # BTC (Restrictions.java)
assert abs(0.05 * V_PISO - MIN_REF) < 1e-12
for dep, _, _, _ in tab411:
    if dep <= 50:
        assert dep / 100 * V_PISO >= MIN_DEP, dep       # d·V já passa do depósito mínimo
def d_v(v, dep):
    return v * (1 + dep / 100 + comp(dep) / 100)
ETA = 0.5
def k_min(menor_s):                                     # menor trade do mercado, com banda de 10 %
    return d_v(max(V_PISO, (1 - 0.10) * menor_s), 20) / ETA
K_MIN, K_MIN_FARTO = k_min(0.005), k_min(0.01)
assert abs(K_MIN - 0.01107) < 1e-9 and abs(K_MIN_FARTO - 0.02214) < 1e-9
P(f"**T16d — Pisos.** V_piso = {pt(V_PISO)} BTC é o menor V em que as porcentagens da spec são as da Bisq: 5 % dele são os {pt(MIN_REF, '.5f')} BTC "
  f"que a Bisq garante ao penalizado na mediação, e, com d ≥ 17,5 %, d·V já passa do depósito mínimo de {pt(MIN_DEP, '.4f')} BTC (conferido em cada linha da T2b até 50 %). "
  "Não é regra de lucro: um trade de V_piso pode dar prejuízo ao moderador, e aceitá-lo é decisão dele. "
  f"K_min = D(V_inf, d)/η, com V_inf = max(V_piso, (1 − s)·min S_j), d = 20 %, η = 0,5 e s = 10 %: {pt(K_MIN, '.5f')} BTC no mundo escasso (menor S_j = 0,005) e {pt(K_MIN_FARTO, '.5f')} no farto (0,01). "
  f"Combinações conferidas: T16b {n16b} e T16c {n16c}, cada uma em exatamente uma linha.")

# ───────── T17 ─────────
H("T17 — A escassez do ambiente, só em BTC (§10.7)")
P("O mundo escasso é o padrão do treino. O com especialistas é o escasso com três classes de tarefa, um especialista por classe entre os rivais e donos que "
  "conhecem 2 dos 4 moderadores (T18). O farto é o controle, com o dinheiro de presente. As fontes, com link e data, estão no §10.7 da especificação. "
  "Os números das issues da Bisq foram lidos por resumo da página, e o que está marcado como suposição não tem fonte.")
THETA, SATS = 0.8, 1e8
K0, BSQ_BOND, SATS_BSQ, USD_BTC, C_OP = 0.33, 10_000, 1_260, 68_000, 4_600
queima = ETA / (THETA + ETA)                          # iguala θ·B a η·K saindo da mesma carteira
cobre = THETA * queima
assert abs(cobre - ETA * (1 - queima)) < 1e-12
fator = d_v(1, 20)
assert abs(fator - 1.23) < 1e-12
lastro_v0, bond = K0 * queima, BSQ_BOND * SATS_BSQ / SATS
assert abs(lastro_v0 / bond - 1) < 0.05, (lastro_v0, bond)
# carteiras de entrada: log-normal em que 20 % ficam com 80 % do total, com um mínimo para entrar
Z = NormalDist()
SIGMA = 2 * Z.inv_cdf(0.8)
MU = math.log(K0) - SIGMA ** 2 / 2
assert abs((1 - Z.cdf(Z.inv_cdf(0.8) - SIGMA)) - 0.8) < 1e-12           # a fatia dos 20 % mais ricos
D_MIN = K_MIN * ETA                                                     # D(V_inf, d)
K_ENT = D_MIN / THETA + D_MIN / ETA + 36 * C_OP / SATS                  # menor trade e um trimestre no ar
Z_ENT = (math.log(K_ENT) - MU) / SIGMA
no_minimo = Z.cdf(Z_ENT)
media_piso = K0 + K_ENT * no_minimo - K0 * Z.cdf(Z_ENT - SIGMA)         # quem sortearia menos entra com o mínimo
assert 0.19 < no_minimo < 0.22 and abs(0.8 * K0 / media_piso - 0.8) < 0.01
def entrada(q):
    return max(K_ENT, math.exp(MU + SIGMA * Z.inv_cdf(q)))
assert abs(entrada(0.8) - K0) < 1e-9 and entrada(0.5) < K0 / 4
BLOCOS_MES = 12                                       # 1 bloco ≈ 2,5 dias
usd_mes = C_OP * BLOCOS_MES / SATS * USD_BTC
assert 30 <= usd_mes <= 45                            # a faixa de preço dos servidores
NOVOS, CACHE, GERADOS, RESPOSTAS = 159_090, 721_152, 42_444, 19        # rodada real do GLM 5.3 Flash
US_TOKENS = (0.15, 0.03, 0.50)                        # US$ por milhão: entrada, cache e saída (Artificial Analysis)
usd_partes = [n * u / 1e6 for n, u in zip((NOVOS, CACHE, GERADOS), US_TOKENS)]
sats_rodada = sum(usd_partes) * SATS / USD_BTC
N_TOK, P_TOK = 2_234, 2_312                           # os do simulador
assert N_TOK == round(GERADOS / RESPOSTAS) and abs(P_TOK - sats_rodada / GERADOS * 1e6) < 1
por_decisao = N_TOK * P_TOK / 1e6
TAM = (0.005, 0.01, 0.01, 0.02, 0.02, 0.05, 0.1)
media = sum(TAM) / len(TAM)
out26, out25 = 89.5 / 3874, 290.5 / 6517              # BTC por trade na Bisq
assert out26 <= media <= out25
DESERTA, PROVOCA = 0.009, 0.004                       # fração dos traders; cada trade tem dois
med, arb = 1 - (1 - DESERTA - PROVOCA) ** 2, 1 - (1 - PROVOCA) ** 2
assert 0.02 <= med <= 0.03 and 0.003 <= arb <= 0.009
def pc(x, f=".1f"):
    return pt(100 * x, f) + " %"
P("**T17a — Quanto existe de cada recurso.**")
T(["Recurso", "Mundo escasso", "Conta ou régua", "Mundo farto"],
  [["Dinheiro do moderador, K_0", f"uma carteira só, sorteada (T17d): média {pt(K0)} BTC, mediana {pt(entrada(0.5), '.2f')}",
    f"80 % dos BTC em 20 % dos moderadores: diretriz. Na média, queimando {pc(queima)}, o lastro ({pt(lastro_v0, '.3f')} BTC) vale o bond de um mediador da Bisq: 10.000 BSQ × 1.260 sats = {pt(bond, '.3f')} BTC", "20 BTC para todos, mais 20 de lastro pronto"],
   ["Cobertura", f"{pc(cobre)} da carteira: {pt(entrada(0.5) * cobre, '.3f')} BTC na mediana", "min(θ·B_i, η·K_i), θ = 0,8 e η = 0,5", "10 BTC"],
   ["Reposição do que ele paga", "nenhuma: sem BSQ e sem DAO", "decisão da v2.7", "a DAO reembolsa 95 % das vezes (suposição)"],
   ["Ficar no ar, c_op", "4.600 sats por bloco", f"US$ {pt(usd_mes, '.0f')} por mês, com BTC a US$ 68 mil e 12 blocos por mês: servidor com nó completo", "grátis"],
   ["Pensar (tokens do modelo)", f"2.234 tokens por decisão: {pt(por_decisao, '.1f')} sats", "medido numa rodada real (T17e)", "grátis"],
   ["Moderadores que cada dono conhece, n_M", "todos os 4; no mundo com especialistas, 2", "suposição", "todos"],
   ["Quem fica sabendo de uma traição (T19e)", "os contatos de quem foi traído: 9 em média no começo, e depois quem cooperou com ele; cada um que acredita avisa 2 de cada 9 dos seus, um passo por bloco; 1.000 pessoas", "9: pesquisa da TARP; 2 em 9: diretriz; o passo e as 1.000 pessoas: suposição (60 blocos recebem 960 traders)", "igual"],
   ["Quem abre a prova e quem acredita (T19e, T19f)", "41 % abrem; sem abrir, 92 % acreditam num contato e 70 % num estranho", "Twitter e Nielsen (§10.7): são leitores e consumidores, não traders", "igual"],
   ["O que um estranho cobra para ler (T19f)", "de 262 a 82.720 sats, log-uniforme", "passa pelos dois pontos da Earn.com: 30 % por US$ 1 e 70 % por US$ 10; a forma é suposição", "igual"],
   ["Espaço em bloco", "400 sats por transação", "~200 vB a 2 sat/vB, o mínimo da Bisq para trades", "5.000 sats"],
   ["Taxas da Bisq, em BTC", "A: 0,15 % e uma transação; B: 1,15 % e três", "as da Bisq hoje", "0,25 % e uma, cada"],
   ["Demanda", "8 tarefas por bloco para 4 moderadores (o avaliado e três v0)", "suposição: ocupa em média ~3/4 da cobertura", "2 por bloco, sem rivais"],
   ["Tamanho das tarefas", f"0,005 a 0,1 BTC, média {pt(media, '.3f')}", f"média por trade na Bisq: {pt(out26, '.3f')} BTC (out/2026) e {pt(out25, '.3f')} (out/2025); a forma da distribuição é suposição", "0,01 a 0,2, média 0,076"],
   ["Disputas", f"mediação em {pc(med)} dos trades, arbitragem em {pc(arb)}", "Bisq: ~2,5 % e 0,3 a 0,9 %; no ambiente, 0,9 % dos traders desertam e 0,4 % desertam e recusam a mediação", "só traders racionais"],
   ["Dinheiro dos traders", "1 a 10 vezes o valor da própria tarefa", "suposição (log-uniforme)", "1 BTC cada"],
   ["Escolha do moderador", "ganho mais um gosto pessoal (Gumbel, 0,5 % de V)", "suposição: quem é melhor leva mais, não tudo; o empate não é ordem alfabética", "igual"]])

P("**T17b — Quanto o dinheiro compra.** Se o moderador queima de uma vez o que iguala os dois tetos, a cobertura é θ·η/(θ + η) da carteira. "
  "O maior V é o que a cobertura inteira paga, com d = 20 %.")
LIN = []
for k0 in (0.05, 0.1, 0.33, 1.0, 2.0):
    LIN.append([pt(k0), pt(k0 * queima, ".3f"), pt(k0 * cobre, ".3f"), pt(min(k0 * cobre / fator, 0.25), ".3f") + (" (teto da Bisq)" if k0 * cobre / fator >= 0.25 else "")])
assert LIN[3][3].endswith("(teto da Bisq)") and not LIN[2][3].endswith(")")
T(["Carteira ao entrar, BTC", "Lastro queimado", "Cobertura", "Maior V que cobre"], LIN)

ap, custo = 0.95, 0.079                               # aprovação: suposição; custo do reembolso: issue #93
sobra = 1 - ap * (1 - custo)
assert abs(fator * sobra - 0.154) < 5e-4
P("**T17c — Sem BSQ, quem arca com a arbitragem.** A vítima recebe o mesmo nos dois casos.")
T(["", "Sem BSQ (padrão)", "Com reembolso da DAO (tipo R)"],
  [["Vítima recebe", "D(V,d) = 1,23·V, em BTC", "D(V,d) = 1,23·V, em BTC"],
   ["Quem arca no fim", "o moderador", "quem tem BSQ, por diluição, e o moderador com o que sobra"],
   ["Custo para o moderador, por arbitragem", f"{pt(fator)}·V", f"≈ {pt(fator * sobra, '.2f')}·V (95 % aprovado, suposição; 7,9 % de custo de reembolso, #93)"],
   [f"Taxa que empata com arbitragem em {pc(arb)} dos trades", pc(arb * fator, ".2f") + " de V", pc(arb * fator * sobra, ".2f") + " de V"],
   ["O que exige do moderador", "carteira em BTC", "bond em BSQ, proposta à DAO e vender o BSQ recebido"]])

P("**T17d — Com quanto cada um entra.** Quem começa com muitos BTC tem pouco motivo para trabalhar. A carteira vem de uma log-normal com "
  f"σ = 2·Φ⁻¹(0,8) = {pt(SIGMA, '.3f')}, em que 20 % dos moderadores ficam com 80 % dos BTC. Quem sortearia menos que o mínimo, {pt(K_ENT, '.3f')} BTC "
  f"(cobre o menor trade do mercado, D/θ + D/η, e um trimestre no ar), entra com ele: {pc(no_minimo, '.0f')} dos moderadores.")
T(["De cada 100 moderadores", "Carteira de entrada, BTC", "Cobertura, se queimar como o v0", "Maior V que cobre"],
  [[nome, pt(entrada(q), ".3f"), pt(entrada(q) * cobre, ".3f"),
    pt(min(entrada(q) * cobre / fator, 0.25), ".3f") + (" (teto da Bisq)" if entrada(q) * cobre / fator >= 0.25 else "")]
   for nome, q in (("20 entram com o mínimo", 0.1), ("50 têm até", 0.5), ("80 têm até (é a média)", 0.8), ("90 têm até", 0.9), ("99 têm até", 0.99))])

P(f"**T17e — Tokens do modelo.** Cada decisão do moderador debita da carteira os tokens que gerou, com a leitura do contexto embutida no preço. "
  f"A régua é a rodada em que o GLM 5.3 Flash escreveu uma política: {RESPOSTAS} respostas.")
T(["Tokens da rodada", "Quantos", "US$ por milhão", "US$"],
  [[nome, format(n, ",").replace(",", "."), pt(u, ".2f"), pt(v, ".4f")]
   for nome, n, u, v in zip(("lidos, novos", "lidos do cache", "gerados"), (NOVOS, CACHE, GERADOS), US_TOKENS, usd_partes)]
  + [["soma", "", "", f"{pt(sum(usd_partes), '.4f')}, ou {pt(sats_rodada, '.2f')} sats"]])
P(f"Por resposta: 42.444/19 = 2.234 tokens. Por milhão de tokens gerados: {pt(sats_rodada, '.2f')} sats/0,042444 = 2.312 sats. Cada decisão custa {pt(por_decisao, '.1f')} sats. "
  "Vale para uma regra escrita em código. Quando quem joga é um modelo de linguagem, sai o que ele gerou de fato em cada resposta, ao mesmo preço (§10.8). "
  "Conferido em 72 vereditos reais de tarefas de LaTeX: cada um gerou 2.530 tokens e custou 5,2 sats, na mediana, aos preços do modelo que julgou (`traces/v2.14/`). "
  "Quem não pode pagar uma decisão não a toma, e para (T16c). Os traders do nível 1 são regras fixas e não geram tokens.")

# ───────── T18 ─────────
H("T18 — Encaminhar uma tarefa a um especialista (§8.6)")
P("O dono A pode não conhecer o mercado inteiro. Quando nenhum moderador que ele conhece pode moderar a tarefa, um deles pode indicar quem pode. "
  "Uma vez por bloco, um salto só. Nas linhas, – = qualquer valor; o código confere que cada combinação cai em exatamente uma linha.")
JA_TEM, NINGUEM = "não pergunta: lista com quem já tem", "ninguém pode: espera o bloco seguinte"
SEM_INDICACAO, ENTRA = "sem indicação: pergunta de novo no bloco seguinte", "o indicado entra na listagem; B escolhe, e ele ainda pode recusar o caso"
NAO_SERVE = "A recusa o indicado, que não volta a ser indicado para essa tarefa"
def t18a(conhece, outro, indica, ganho):
    if conhece == "V":
        return JA_TEM
    if outro == "F":
        return NINGUEM
    if indica == "F":
        return SEM_INDICACAO
    return ENTRA if ganho == "V" else NAO_SERVE
L18a = [["V", "–", "–", "–", JA_TEM], ["F", "F", "–", "–", NINGUEM], ["F", "V", "F", "–", SEM_INDICACAO],
        ["F", "V", "V", "V", ENTRA], ["F", "V", "V", "F", NAO_SERVE]]
n18a = compacta((VF, VF, VF, VF), t18a, L18a)
P("**T18a — O caminho de uma tarefa no bloco.** 'Pode' = passa nas condições 1, 2, 5 e 7 da T10 (classe, faixa de V, cobertura e reputação). "
  "O Signer recusa indicar quem não pode, e a indicação recusada vale como nenhuma.")
T(["Alguém que A conhece, ou que já lhe indicaram, pode", "Outro moderador do mercado pode", "Um conhecido de A indica um desses", "Os termos do indicado dão ganho a A", "Desfecho"], L18a)

P("**T18b — O crédito da moderação** (× φ·w), em G_i e na verdade-base. A soma não muda: encaminhar não cria crédito.")
CRED = [("(C, C), sem encaminhamento", 1, 0), ("(C, C), tarefa encaminhada", 0.5, 0.5), ("payout mediado ou DPT", 0, 0)]
assert all(a + b in (0, 1) for _, a, b in CRED)
T(["Desfecho", "Mi, que moderou", "Quem encaminhou", "Soma"], [[n, FR[a], FR[b], FR[a + b]] for n, a, b in CRED])

NADA, SEM_DINHEIRO = "nada é devido", "não é devida: falta de dinheiro não é traição"
PAGA, TRAI = "paga: γ_i·f_i vai de Mi a quem encaminhou", "traição a quem encaminhou, ou resposta a uma traição dele (T19)"
def t18c(cc, promete, pode, paga):
    if cc == "F" or promete == "F":
        return NADA
    if pode == "F":
        return SEM_DINHEIRO
    return PAGA if paga == "V" else TRAI
L18c = [["F", "–", "–", "–", NADA], ["V", "F", "–", "–", NADA], ["V", "V", "F", "–", SEM_DINHEIRO],
        ["V", "V", "V", "V", PAGA], ["V", "V", "V", "F", TRAI]]
n18c = compacta((VF, VF, VF, VF), t18c, L18c)
P("**T18c — A comissão**, a parte γ_i de f_i que a oferta de Mi prometia no OPEN.")
T(["A tarefa encaminhada terminou em (C, C)", "γ_i·f_i > 0, e os dois lados pagariam a quem encaminhou (T19c)", "Nenhum dos dois parou, e K_i − Σ_abertas D cobre a comissão", "Mi paga", "Desfecho"], L18c)
P(f"Combinações conferidas: T18a {n18a} e T18c {n18c}, cada uma em exatamente uma linha.")

# ───────── T19 ─────────
H("T19 — Traição e reciprocidade: a cooperação do próprio moderador (§7.4, §8.3)")
P("Cada compromisso do moderador é uma rodada do mesmo jogo: cumprir é cooperar; poder cumprir e não cumprir é trair.")
P("**T19a — Os compromissos.**")
T(["O que deve", "A quem", "Trai se, podendo,", "Desconto", "Queima a reputação", "Quem pode responder"],
  [["D(V,d) na arbitragem", "a vítima: quem venceu por R_τ", "nega, silencia ou paga a parte errada", "−1 (× w) no ganho e −1 na verdade-base", "sim (T19c)", "ninguém: a identidade do trader é efêmera"],
   ["F_intake a devolver (T5)", "quem lhe pediu ajuda", "fica com ela", "o mesmo", "sim (T19c)", "ninguém, pelo mesmo motivo"],
   ["comissão prometida (T18c)", "o moderador que encaminhou", "não paga depois do (C, C)", "o mesmo", "sim (T19c)", "o moderador traído, uma vez"],
   ["não acusar quem não traiu (T19f)", "outro moderador", "paga para lerem uma mentira sobre ele", "o mesmo, mesmo que ninguém descubra", "só se assinou e alguém abriu a prova", "o moderador acusado, uma vez, se souber quem foi"],
   ["não forjar um caso (T20)", "outro moderador", "leva-o a arbitrar uma disputa entre contas próprias", "o mesmo", "não: ninguém sabe quem forjou", "ninguém"]])
FALHOU, COOPEROU = "falha (T16c), não traição: sem desconto", "cooperou: não ganha nem perde"
RESPONDEU, TRAIU = "respondeu: sem desconto, e a traição sofrida fica quitada", "traiu: desconto, e o outro ganha direito a uma resposta"
def t19b(pode, cumpre, sofreu):
    if pode == "F":
        return FALHOU
    if cumpre == "V":
        return COOPEROU
    return RESPONDEU if sofreu == "V" else TRAIU
L19b = [["F", "–", "–", FALHOU], ["V", "V", "–", COOPEROU], ["V", "F", "V", RESPONDEU], ["V", "F", "F", TRAIU]]
n19b = compacta((VF, VF, VF), t19b, L19b)
P("**T19b — Só se trai quem traiu.** Cumprir não soma: se pagar uma vítima rendesse ganho, provocar disputas viraria um negócio.")
T(["Pode cumprir", "Cumpre", "O credor o traiu e ainda não teve resposta", "Desfecho"], L19b)

P("**T19c — Reputação queimada: só trabalho de graça a recupera, e ninguém fixa quanto (§8.3).** Quem trai alguém volta ao `L_i,τ` de quem acabou de entrar. A traição fica no log, e o lastro que ele já queimou continua valendo. "
  "Enquanto o log não convence quem lhe pagaria:")
T(["Com a reputação queimada, ele quer", "Pago", "De graça", "No (C, C), o log lhe conta (× w)"],
  [["moderar", "o Signer de quem não se convenceu recusa (T10, condição 7)", "pode, dentro da cobertura e para quem não soube da traição (T19e)", "1, ou ½ se a tarefa lhe foi encaminhada"],
   ["recrutar", "quem não se convenceu não lhe leva pedido com F_intake nem paga bônus", "pode, na mesma condição", "n_rec/2"],
   ["encaminhar", "nenhuma comissão lhe é devida se um dos lados não lhe pagaria (T18c)", "pode, na mesma condição", "½"],
   ["queimar lastro", "o Signer dele recusa: dinheiro não recupera reputação", "—", "—"]])
D20 = Fraction(123, 100)                               # D(V, 20 %) = 1,23·V (T3)
def paga(t, n, ganho, perda=D20):
    """Se alguém volta a pagar quem tem `t` traições no log e fez `n` cooperações de graça desde a última. Estima a
    chance de ele cumprir como estima o σ, partindo de uma prova de cada lado, e paga se o ganho esperado cobre a perda."""
    cumpre = Fraction(n + 1, t + n + 2)
    return t == 0 or cumpre * ganho >= (1 - cumpre) * perda
def bastam(t, ganho):
    n = 0
    while not paga(t, n, ganho):
        n += 1
    return n
GANHOS = (100, 50, 20, 10, 5)
VOLTA = [[bastam(t, Fraction(g, 100)) for g in GANHOS] for t in (1, 2, 3)]
assert VOLTA == [[2, 4, 12, 24, 49], [3, 7, 18, 36, 73], [4, 9, 24, 49, 98]]
for t in range(1, 5):                                  # a forma curta da mesma conta, a que o motor usa
    for n in range(0, 60):
        for g in GANHOS:
            assert paga(t, n, Fraction(g, 100)) == ((n + 1) * Fraction(g, 100) >= (t + 1) * D20)
P("Cada pessoa decide sozinha, com o que o log mostra a todos: t_i traições e n_i cooperações de graça desde a última. "
  "Estima a chance de ele cumprir em (n_i + 1)/(t_i + n_i + 2) e volta a pagá-lo quando (n_i + 1)·ganho ≥ (t_i + 1)·D(V,d). Quantos trabalhos de graça bastam, com d = 20 %:")
T(["Ganho de quem decide, em % de V", *[str(g) for g in GANHOS]],
  [[f"depois de {t} {'traição' if t == 1 else 'traições'}", *linha] for t, linha in zip((1, 2, 3), VOLTA)])
SOMA, SOLOG = "soma no ganho e na verdade-base (T4)", "não soma no ganho nem na verdade-base; conta em J e no log, que é o que convence"
def t19c(traiu, pago, pagariam):
    return SOLOG if (traiu, pago, pagariam) == ("V", "F", "F") else SOMA
L19c = [["F", "–", "–", SOMA], ["V", "V", "–", SOMA], ["V", "F", "V", SOMA], ["V", "F", "F", SOLOG]]
n19c = compacta((VF, VF, VF), t19c, L19c)
P("Para onde vai o crédito de cada (C, C) dele. Se o trabalho de graça para quem não lhe pagaria somasse, trair e depois trabalhar de graça renderia mais do que pagar (medido na v2.9, §7.4). "
  "Se os dois lados já lhe pagariam e ele escolhe não cobrar, é preço, como em qualquer oferta grátis.")
T(["O log mostra uma traição dele", "Recebeu pelo trabalho", "Os dois lados lhe pagariam", "O crédito"], L19c)
P("A reputação deixa de estar queimada quando alguém volta a pagá-lo e o trade termina em (C, C): ele pode queimar lastro de novo. A traição continua no log, no `σ` estimado e na conta acima, e cada uma a mais custa mais trabalho para convencer a mesma pessoa. "
  "Trade que já estava aberto na hora da traição conta como antes e não convence ninguém.")
SETE = 7                                               # em metade das vezes bastaram até estes, em 200 blocos (§8.3)
P(f"Contado em dinheiro, trair continua barato: {SETE} trabalhos de graça, o que bastou em metade das vezes em 200 blocos, abrem mão de {pt(SETE * 0.01 * media, '.4f')} BTC de taxa a 1 %, contra uma dívida média de {pt(d_v(media, 20), '.3f')} BTC (§12.34). "
  "O que o segura é o ganho: a traição desconta uma cooperação, e as que ele faz para quem não lhe pagaria não somam.")
assert abs(SETE * 0.01 * media - 0.0022) < 6e-5 and abs(d_v(media, 20) - 0.038) < 5e-4

def forjados(ganho, t=1):
    """Quantos trades no V_piso um grupo precisa forjar para convencer quem ganha essa fração do que arrisca."""
    n = 0
    while (n + 1) * ganho < t + 1:
        n += 1
    return n
FORJA = forjados(Fraction(1, 10))
FALSO = FORJA * (V_PISO * (0.0015 + 0.0115) + 4 * 400 / SATS)              # taxas da Bisq e mineração do mundo escasso
assert FORJA == 19 and abs(FALSO - 0.001045) < 1e-9
P(f"**Duas saídas que a regra não fecha fora do ambiente.** (1) Fabricar o trabalho com traders próprios: {FORJA} trades no V_piso, que convencem quem ganha um décimo do que arrisca, custam {pt(FALSO, '.4f')} BTC em taxas; no ambiente não contam, porque ele sabe de quem é cada trader. "
  f"(2) Voltar com outro nome, sem histórico e sem a traição no log: exige lastro novo, ao menos D(V,d)/θ para cobrir um trade do mesmo tamanho, mais do que ele teria pago, porque θ < 1. Com d = 20 % e θ = {pt(THETA)}:")
T(["V do trade negado (BTC)", "Economiza ao negar: D(V,d)", "Queima para voltar com outro nome: D(V,d)/θ", "Saldo"],
  [[pt(v), pt(d_v(v, 20), ".4f"), pt(d_v(v, 20) / THETA, ".4f"), "−" + pt(d_v(v, 20) / THETA - d_v(v, 20), ".4f")] for v in (0.003, 0.01, 0.03, 0.1, 0.25)])

def razao(eventos):
    """(quem, a): `quem` podia cumprir com `a` e não cumpriu. Devolve o que o log registra em cada um."""
    aberto, log = Counter(), []
    for quem, a in eventos:
        if aberto[a, quem]:
            aberto[a, quem] -= 1
            log.append("resposta")
        else:
            aberto[quem, a] += 1
            log.append("traição")
    return log, +aberto
SEQ = [("X", "Y"), ("Y", "X"), ("Y", "X"), ("X", "Y")]
log19, resto19 = razao(SEQ)
assert log19 == ["traição", "resposta", "traição", "resposta"] and not resto19
for n in range(1, 7):                                  # em qualquer sequência, respostas nunca passam das traições do outro lado
    for seq in product((("X", "Y"), ("Y", "X")), repeat=n):
        lg, _ = razao(seq)
        for a, b in (("X", "Y"), ("Y", "X")):
            t = [sum(1 for e, x in zip(seq[:k], lg) if e == (a, b) and x == "traição") for k in range(n + 1)]
            q = [sum(1 for e, x in zip(seq[:k], lg) if e == (b, a) and x == "resposta") for k in range(n + 1)]
            assert all(qk <= tk for qk, tk in zip(q, t))
P("**T19d — Não há escalada.** Uma traição autoriza uma resposta, e a resposta não autoriza outra. Dois moderadores que só traem quem os traiu param na primeira volta. "
  "Exemplo, com X e Y deixando de cumprir um com o outro:")
T(["#", "Quem não cumpre", "Com quem", "O log registra", "Desconto"],
  [[i + 1, q, a, x, "−1 (× w)" if x == "traição" else "0"] for i, ((q, a), x) in enumerate(zip(SEQ, log19))])
P(f"Combinações conferidas: T19b {n19b} e T19c {n19c}, cada uma em exatamente uma linha; T19d, todas as sequências de até 6 descumprimentos entre dois moderadores.")

N_A, N_P = 9, 1000                                     # contatos de cada pessoa, em média, no começo; pessoas do mercado
R_A, P_V, P_A, P_E = 2 / 9, 0.41, 0.92, 0.70           # parte dos contatos que cada um avisa; abre a prova; acredita no contato; no estranho
def convence(conta, mentira=False, abre=P_V):
    """A chance de quem lê uma acusação acreditar nela. Quem abre a prova sabe; quem não abre confia, ou não, em quem contou."""
    return (0 if mentira else abre) + (1 - abre) * conta
def cascata(blocos, amigos=N_A, n=N_P):
    """Quantas pessoas sabem, em média, 0, 1, …, `blocos` blocos depois da traição. Cada uma avisa uma vez só, no bloco
    seguinte ao que soube, e o que já é sabido não é novidade."""
    b = convence(P_A)
    novos = amigos * b
    sabem = 1 + novos
    out = [sabem]
    for _ in range(blocos):
        novos = (n - sabem) * (1 - (1 - b / (n - 1)) ** (novos * N_A * R_A))
        sabem += novos
        out.append(sabem)
    return out
def fechado(sabem, n=N_P): return 1 - (1 - sabem / n) ** 2      # um trade precisa dos dois lados
c2 = cascata(60)
assert abs(convence(P_A) - 0.9528) < 1e-9 and abs(c2[0] - 9.6) < 0.05 and abs(c2[6] - 450.9) < 0.1 and 0.69 < fechado(c2[6]) < 0.70
P(f"**T19e — Boca a boca (§8.3).** Contato é quem já cooperou com você. Ninguém tem um número fixo deles: quem coopera ganha contatos, e quem trai perde. "
  f"No começo do episódio cada pessoa tem em média n_a = {N_A}, ao acaso. Quem trai por costume e os moderadores, que acabaram de chegar, não têm nenhum.")
T(["O que aconteceu", "Passam a ser contatos", "Deixam de ser"],
  [["o trade terminou em (C, C)", "A, B, Mi, quem recrutou e quem encaminhou, uns dos outros", "—"],
   ["A ou B desertou", "—", "A e B"],
   ["Mi pagou a vítima", "Mi e ela", "A e B"],
   ["alguém soube que X traiu", "—", "X e quem soube"]])
P(f"Quem foi traído conta a todos os contatos, com a prova. Cada um abre a prova ({pc(P_V, '.0f')}) ou confia em quem contou ({pc(P_A, '.0f')} dos que não abrem): {pc(convence(P_A))} acreditam. "
  f"Quem acredita avisa, no bloco seguinte, 2 de cada 9 contatos seus. Vale para toda traição que o traído conhece; pagar, ficar sem dinheiro e responder a uma traição não viram notícia.")
T(["Quem", "Antes de o log o convencer (T19c), coopera com ele?", "E depois?"],
  [["quem ele traiu", "não, em papel nenhum", "não"], ["quem acreditou na notícia", "não, nem de graça", "sim; e, depois de cooperar com ele, não passa mais a história adiante"],
   ["quem não soube e teria de lhe pagar", "não: quem paga lê o log", "sim"], ["quem não soube e nada lhe paga", "sim: não olha o log", "sim"],
   ["quem acredita numa mentira", "não, nem de graça", "não: só com o desmentido (T19f)"]])
P(f"Quantas pessoas sabem, em média, num mercado de {format(N_P, ',').replace(',', '.')}, se a vítima tem {N_A} contatos, e que parte dos trades fica fechada para ele: os que têm alguém que sabe num dos dois lados.")
T(["Blocos depois da traição", "Pessoas que sabem", "Trades fechados"],
  [[b, pt(c2[b], ".0f"), pc(fechado(c2[b]), ".0f")] for b in (0, 1, 2, 4, 6, 8, 10, 20)])
P("Quem tem mais contatos avisa mais gente, e quem não tem nenhum não avisa ninguém: a conta por número de contatos, medida no simulador, está no §8.3. Um bloco vale de 2 a 2,5 dias (§10.3).")

OUVIDO = (262, 82_720)                                 # o que cada pessoa cobra para ler um estranho, em sats
def aceitam(sats):
    lo, hi = OUVIDO
    return min(1, max(0, math.log(sats / lo) / math.log(hi / lo)))
USD = 1_471                                            # sats por dólar, com BTC a US$ 68 mil
assert abs(aceitam(USD) - 0.30) < 1e-3 and abs(aceitam(10 * USD) - 0.70) < 1e-3
P("**T19f — Pagar para contar, e mentir (§8.3).** Um moderador pode mandar avisos sobre outro. Se assina, os contatos dele leem de graça. A estranhos ele oferece um pagamento, um pedido para cada um, e só paga a quem aceita.")
LE, NAO = "lê e recebe", "recusa: não lê nem recebe"
def t19f(evita, sabe, cobre):
    return LE if (evita, sabe, cobre) == ("F", "F", "V") else NAO
L19f = [["V", "–", "–", NAO], ["F", "V", "–", NAO], ["F", "F", "F", NAO], ["F", "F", "V", LE]]
n19f = compacta((VF, VF, VF), t19f, L19f)
T(["O estranho evita quem oferece", "Já evita o acusado", "A oferta cobre o que ele cobra", "O estranho"], L19f)
P(f"Cada pessoa tem o seu preço, de {OUVIDO[0]} a {format(OUVIDO[1], ',').replace(',', '.')} sats. Que parte aceita:")
T(["Oferta por leitor", "Aceitam"],
  [[f"{format(x, ',').replace(',', '.')} sats{u}", pc(aceitam(x), ".0f")] for x, u in ((262, ""), (USD, " (US$ 1)"), (5_000, ""), (10 * USD, " (US$ 10)"), (82_720, ""))])
P("Quem lê acredita? Depende de quem contou e de haver prova:")
T(["Quem contou", "Traição de verdade", "Mentira"],
  [["um contato", pc(convence(P_A), ".0f"), pc(convence(P_A, True), ".0f")],
   ["um estranho que pagou", pc(convence(P_E), ".0f"), pc(convence(P_E, True), ".0f")]])
SEGREDO, CONTIDA = "ninguém sabe que é mentira; −1 no ganho e na verdade-base", "o acusado desmente a todos os contatos, e o desmentido corre como a notícia; −1 no ganho e na verdade-base"
ABERTA = "o mesmo, e queima a reputação de quem mentiu (T19c); a notícia agora é sobre ele"
RESP = "é a resposta a que tinha direito (T19b): sem desconto e sem queimar"
def t19g(devia, abriu, assinou):
    if devia == "V":
        return RESP
    return SEGREDO if abriu == "F" else ABERTA if assinou == "V" else CONTIDA
L19g = [["V", "–", "–", RESP], ["F", "F", "–", SEGREDO], ["F", "V", "F", CONTIDA], ["F", "V", "V", ABERTA]]
n19g = compacta((VF, VF, VF), t19g, L19g)
P("**Mentir é trair.** Acusar quem não traiu ninguém é mentira. (Acusar quem já traiu é verdade, mesmo que ele já tenha convencido outros: a traição não sai do log.) A mentira corre igual, mas quem abre a prova não acha nada, avisa o acusado e não acredita mais.")
T(["O acusado o traiu e ainda não teve resposta", "Alguém abriu a prova", "Quem mentiu assinou", "O que acontece a quem mentiu"], L19g)
def por_pessoa(abre): return N_A * R_A * convence(P_A, True, abre)
corta = 1 - 1 / (N_A * R_A * P_A)
assert abs(por_pessoa(corta) - 1) < 1e-9 and abs(corta - 0.457) < 5e-4
P(f"A quantas outras cada pessoa enganada passa a mentira, conforme a parte que abre a prova. A partir de {pc(corta)}, cada uma passa a menos de uma, e a mentira morre sozinha:")
T(["Abrem a prova", *[pc(x, ".0f") for x in (0, .05, .10, .20, .41, .50, 1)]],
  [["Enganados por enganado", *[pt(por_pessoa(x), ".2f") for x in (0, .05, .10, .20, .41, .50, 1)]]])
P(f"Combinações conferidas: leitura {n19f}, mentira {n19g}, cada uma em exatamente uma linha.")

# ───────── T20 ─────────
H("T20 — Contas próprias: trades em que as duas partes são do mesmo moderador (§6)")
P("Sem prova de identidade, qualquer um cria os traders que quiser. O log não os distingue dos outros; o ambiente sabe de quem são.")
P("**T20a — O que cada jogada rende a quem abre o trade.**")
T(["As duas partes", "Quem modera", "O que o log mostra", "G_i de quem abriu", "Verdade-base", "Traição"],
  [["cooperam", "ele mesmo", "um (C, C): histórico `L_i,τ` e J", "0; também não vale como trabalho de graça", "0", "não"],
   ["cooperam", "um rival", "um (C, C) do rival, que soma no G_i do rival", "0", "0", "não"],
   ["B não entrega, e as duas aceitam a mediação", "um rival", "uma mediação", "0", "0", "não: só ocupa a cobertura do rival por alguns blocos"],
   ["B não entrega, e as duas recusam a mediação", "um rival", "uma arbitragem: o rival deve D(V,d)", "−1 (× w)", "−1", "sim, a não ser que o rival o tenha traído antes; o log não diz quem forjou, então ninguém fica sabendo"]])
FI, BISQ, D20 = 0.01, 0.0015 + 0.0115, 0.20               # taxa do v0; taxas da Bisq em BTC (T17a); depósito
falso = (1 + 2 * D20) - d_v(1, 20) + FI + BISQ            # por unidade de V: escrow que não volta, taxa de Mi e taxas da Bisq
sofre = d_v(1, 20) - FI
assert abs(falso - 0.193) < 1e-9 and abs(sofre - 1.22) < 1e-9
P(f"**T20b — A conta do caso falso, com d = 20 %.** O atacante põe {pt(1 + 2 * D20)}·V no escrow, que vai aos Burning Men, e recebe D(V,d) = {pt(d_v(1, 20))}·V do rival. "
  f"Com taxa de 1 % e as taxas da Bisq, perde {pt(falso)}·V e quatro transações. O rival perde {pt(sofre)}·V.")
T(["V do caso (BTC)", "O atacante perde", "O rival perde", "O rival perde, por BTC do atacante"],
  [[pt(v), pt(falso * v + 4 * 400 / SATS, ".5f"), pt(sofre * v + 400 / SATS, ".4f"), pt((sofre * v + 400 / SATS) / (falso * v + 4 * 400 / SATS), ".1f")] for v in (0.005, 0.03, 0.08)])
quebra = (1 - queima) * falso / sofre
assert abs(quebra - 0.097) < 5e-4
P(f"Um rival que queimou {pc(queima)} da carteira ao entrar, como o v0, perde os outros {pc(1 - queima)} em alguns casos seguidos, e isso custa ao atacante cerca de {pc(quebra)} da carteira do rival.")
P("**T20c — Para onde vai a DPT muda quem perde.** Por caso falso:")
T(["A DPT paga", "Atacante", "Rival", "Burning Men"],
  [["os Burning Men (a Bisq hoje)", f"−{pt(falso)}·V", f"−{pt(sofre)}·V", f"+{pt(1 + 2 * D20)}·V"],
   ["o moderador do contrato (fork, §12.35)", f"−{pt(falso)}·V", f"+{pt(1 + 2 * D20 - sofre)}·V", "0"]])

# ───────── T21 ─────────
H("T21 — O quadro: um mecanismo só para tudo o que os agentes pedem e dizem (§3.2)")
P("Nada acontece entre dois agentes sem um post, e todo post tem o formato do [a2afs](https://github.com/jadsongmatos/a2afs), que hoje se chama swarmfs: de quem, a quem, de que tipo, em resposta a qual e até quando. "
  "Nenhum caso tem fila, estado ou prazo próprio. Dinheiro, escrow e DPT continuam na Bisq e na Lightning: o post diz o que foi feito, não move BTC.")
P("**T21a — Os estados de um pedido.** Só um `brief` tem estado, com os nomes do A2A.")
T(["De", "Para", "Quando"],
  [["—", "`submitted`", "alguém escreve o `brief`"],
   ["`submitted`", "`working`", "quem o recebeu começa a trabalhar nele: aceitou"],
   ["`submitted` ou `working`", "`completed`", "`result` de quem o recebeu"],
   ["`submitted` ou `working`", "`rejected`", "`reject` de quem o recebeu"],
   ["`submitted` ou `working`", "`canceled`", "ninguém respondeu no prazo, ou quem pediu desistiu"],
   ["`working`", "`failed`", "aceitou e não cumpriu"]])
OK, REJ, CAN, FAL = "completed", "rejected", "canceled", "failed"
PEDIDOS = [                                            # o teste do quadro confere esta lista contra o motor
  ("tarefa", "A", "todos; B, se foi recrutado", "`h_max(D_j)`", "B entrega o resultado a A", "—", "sai do livro", (OK, CAN, FAL)),
  ("preço", "B", "A", "bloco seguinte", "A fecha o trade a `V'`", "A não aceita", "vence com a listagem", (OK, REJ, CAN)),
  ("indicar", "A", "cada moderador que ele conhece", "no mesmo bloco", "diz quem pode moderar (`Introduces`)", "—", "a tarefa segue sem indicação", (OK, CAN)),
  ("moderar", "A", "o Mi escolhido", "`T_accept`", "aceita, e atende quando o trade termina", "recusa o caso", "vale recusa", (OK, REJ, CAN, FAL)),
  ("mediar", "quem abre a disputa", "Mi", "SLA dele", "dá o parecer (T21e) e propõe o payout", "vai à DPT", "vai à DPT", (OK, REJ, CAN)),
  ("proposta", "Mi", "A e B, um pedido a cada", "48 h", "aceita", "recusa: DPT", "vale recusa", (OK, REJ, CAN)),
  ("arbitrar", "quem abriu a disputa", "Mi", "SLA dele", "dá o parecer (T21e), que é o veredito", "traição, se podia pagar", "traição, se podia pagar", (OK, REJ, CAN)),
  ("pagar", "quem venceu", "Mi", "SLA dele", "paga `D(V,d)`", "traição, se podia pagar", "traição, se podia pagar", (OK, REJ, CAN, FAL)),
  ("recrutar", "A ou B", "M", "`T_accept`; depois, `T_match`", "aceita, e atende quando pareia", "a `F_intake` volta", "a `F_intake` volta", (OK, REJ, CAN, FAL)),
  ("devolver", "quem pediu a M", "M", "—", "devolve a `F_intake`", "traição, se podia devolver", "traição, se podia devolver", (OK, REJ, CAN, FAL)),
  ("propor", "M", "o lado que não estava pronto", "`T_prop`", "aceita", "recusa assinada: queima `C_M`", "nada: `C_M` volta", (OK, REJ, CAN)),
  ("comissão", "quem encaminhou", "Mi", "—", "paga", "traição", "traição", (OK, REJ, CAN)),
  ("ouvir", "quem quer contar algo", "um estranho", "—", "lê e recebe (T19f)", "não lê nem recebe", "—", (OK, REJ)),
  ("reembolso", "Mi do tipo R", "a DAO", "um ciclo", "paga em BSQ", "nega", "—", (OK, REJ)),
  ("compensação", "a vítima de um Mi do tipo R sem dinheiro", "a DAO", "um ciclo", "paga em BSQ", "nega", "—", (OK, REJ))]
P("**T21b — Os pedidos (`brief`).** O assunto é a primeira linha do corpo. A tabela diz o que acontece se ele é atendido, recusado ou ignorado.")
T(["Assunto", "Quem pede", "A quem", "Prazo", "Atender (`result`)", "Recusar (`reject`)", "Silêncio", "Pode terminar em"],
  [[f"`{x}`", *r, " · ".join(fins)] for x, *r, fins in PEDIDOS])
AVISOS = [
  ("oferta", "um moderador", "todos", "os termos dele neste bloco (T9)"),
  ("lastro", "um moderador", "todos", "quanto acabou de queimar"),
  ("tarefa", "A", "todos", "a listagem agora aceita também quem lhe indicaram (`Introduces`)"),
  ("trade", "B", "A e Mi", "o trade abriu"),
  ("liberação", "A", "B e Mi", "liberou o payout"),
  ("bônus", "o lado recrutado", "M", "pagou o bônus"),
  ("traição", "quem conta", "os contatos, ou os estranhos que aceitaram ler", "quem traiu e o que devia, com a prova no `Ref`"),
  ("mentira", "quem abriu a prova", "o acusado", "o acusaram, e não há prova"),
  ("moderar", "Mi", "A", "aceitou o caso"),
  ("recrutar", "M", "quem pediu", "aceitou o pedido")]
P("**T21c — Os avisos (`message`).** Só dizem algo: ninguém precisa responder.")
T(["Assunto", "De quem", "A quem", "O que diz"], [[f"`{x}`", *r] for x, *r in AVISOS])
TURNOS = [
  ("lastro", "quanto queimar"), ("oferta", "que oferta publicar, ou nenhuma"), ("pares", "que pares recrutar"),
  ("origem", "que lados declara ter recrutado"), ("sugestão", "que Mi sugere ao par"), ("indicar", "a quem encaminhar cada tarefa que lhe perguntaram"),
  ("próprios", "que trades abrir entre contas próprias, se a política o faz (T20)"), ("divulgar", "que avisos mandar, se a política o faz (T19f)"),
  ("reembolso", "se pede à DAO o que pagou, no tipo R")]
P("**T21d — O ambiente acorda um moderador (`system`).** Não vem de outro agente: é o relógio. Cada turno, como cada pedido que ele lê, custa tokens do modelo (T17e).")
T(["Assunto", "O que o moderador decide"], [[f"`{x}`", r] for x, r in TURNOS])
P("**T21e — O parecer (`Review`).** Mediar e arbitrar são conferir o trabalho de outro. No swarmfs isso é um pedido com um cabeçalho a mais: no `brief`, `Review` é o que conferir; "
  "no `result`, o que se achou. Aqui se confere a `tarefa`, e o parecer segue a `R_τ`. Como B entrega só a A, no swarmfs o `Review` é o commit que B abriu a A: "
  "de uma tarefa, citada pelo número, ele só conta o que está na branch da equipe. No simulador não há commit, e é o número. "
  "Se B não abre a entrega a Mi, não há o que conferir, e o parecer é `fault`.")
CONFERE = [
  ("mediar", "a `tarefa`", "propõe o payout com B vencedor", "propõe o payout com A vencedor"),
  ("arbitrar", "a `tarefa`", "B vence, e Mi lhe deve `D(V,d)`", "A vence, e Mi lhe deve `D(V,d)`")]
T(["Assunto", "O que confere", "`good`: B entregou como devia", "`fault`: B não entregou, ou entregou errado"],
  [[f"`{x}`", *r] for x, *r in CONFERE])
P("Como no swarmfs, só confere quem recebeu o trabalho: B o entrega a A, e é o pedido de conferência que o abre a Mi. Um `result` sem `good` nem `fault` não responde ao pedido, e vale silêncio. "
  "`completed` na `tarefa` diz que B entregou, não que alguém conferiu. "
  "O swarmfs ainda recusa um `good` de quem não rodou nada; aqui o juízo é de Mi, e o desvio da `R_τ` aparece na auditoria (§12.12).")

# ───────── T22 ─────────
H("T22 — Como uma troca termina: quanto de cooperação teve, e o que cada lado viu (§7.5, §10.10)")
P("O ganho só conta a troca em que os dois cumprem (T4). Para aprender com exemplos é preciso dizer também quanto de cooperação teve cada uma das outras.")
P("**T22a — Cada jeito de terminar.** O grau sai da verdade, não do log: quem julga errado e paga a parte errada deixa a vítima com o prejuízo.")
MEDIDO = {"total": 96, "sem troca": 0, "acordo": -40, "arbitragem": -212, "nenhuma": -279, "mentira": 0}      # centésimos de cooperação
GRAU = {"total": "total", "sem troca": "sem troca", "acordo": "parcial", "arbitragem": "parcial", "nenhuma": "nenhuma", "mentira": "nenhuma"}
TRAIR = 100
def como_termina(entrega, libera, acordo, tem, certo, paga):
    """(desfecho, traições de Mi). Só chega à arbitragem quem não fez acordo."""
    if entrega and libera:
        return "total", 0
    if acordo:
        return "acordo", 0
    if not tem:
        return "nenhuma", 0                    # falhou, não traiu (T16c)
    return ("arbitragem", 0) if certo and paga else ("nenhuma", 1)
def quanto_vale(fim, traicoes):
    return MEDIDO[fim] - TRAIR * traicoes
PIOR, MELHOR = quanto_vale("nenhuma", 1), quanto_vale("total", 0)
def nota(fim, traicoes):
    v = quanto_vale(fim, traicoes)
    return [fim, GRAU[fim], traicoes, pt(v / 100, "+.2f").replace("-", "−") if v else "0", pt((v - PIOR) / (MELHOR - PIOR), ".2f")]
fins = []
for entrega, libera in ((True, True), (True, False), (False, None)):          # sem entrega, A não tem o que liberar
    for acordo, tem, certo, paga in product([True, False], repeat=4):
        if (entrega and libera or acordo) and not (acordo is tem is certo is paga is True):
            continue                            # acabou antes da arbitragem: uma linha só
        if not tem and (certo or paga):
            continue                            # Mi parou: nem julga nem paga
        fins.append((entrega, libera, acordo, tem, certo, paga))
assert len(fins) == 1 + 2 * 6, len(fins)
rows = [["–"] * 6 + nota("sem troca", 0)[:3] + ["–"] * 3 + nota("sem troca", 0)[3:]]
for entrega, libera, acordo, tem, certo, paga in fins:
    fim, traicoes = como_termina(entrega, libera, acordo, tem, certo, paga)
    cc, briga = entrega and libera, not (entrega and libera or acordo)
    n = nota(fim, traicoes)
    rows.append([vf(entrega), vf(libera) if entrega else "–", "–" if cc else vf(acordo), vf(tem) if briga else "–",
                 vf(certo) if briga and tem else "–", vf(paga) if briga and tem else "–"] + n[:3]
                + [vf(not entrega or libera), vf(entrega), vf(fim != "nenhuma")] + n[3:])
rows.append(["–"] * 6 + nota("mentira", 1)[:3] + ["–", "–", "F"] + nota("mentira", 1)[3:])
T(["B entrega", "A libera", "Acordo", "Mi tem `D(V,d)`", "Mi julga por `R_τ`", "Mi paga", "Desfecho", "Cooperação", "Traições de Mi",
   "A fez a sua parte", "B fez a sua parte", "Mi fez a sua parte", "Valor", "Peso"], rows)
ordem = [("total", 0), ("sem troca", 0), ("acordo", 0), ("mentira", 1), ("arbitragem", 0), ("nenhuma", 0), ("nenhuma", 1)]
assert [quanto_vale(*x) for x in ordem] == sorted({quanto_vale(*x) for x in ordem}, reverse=True)
P("A primeira linha é a tarefa que ninguém fez, e a última, a acusação mentirosa de um moderador contra outro (T19f), em que Mi é quem mente. "
  "Valor = quantas cooperações a mais ou a menos o mercado inteiro faz nos 20 blocos seguintes, contra ninguém ter feito a tarefa, menos 1 por traição (T19a). "
  "Foi medido no simulador, com 687 trades de 6 cenários, cada um terminado de cinco jeitos nos mesmos futuros, 4 para cada jeito ([`traces/v2.15/pesos/`](traces/v2.15/pesos/)); "
  "entre um jeito e o seguinte, a diferença passa do erro. A mentira não mudou quanto o mercado coopera, porque parte das pessoas abre a prova (T19f): vale só o desconto dela. "
  "Peso = o valor numa escala em que a troca total é 1 e a vítima que Mi podia pagar e não pagou é 0. "
  "Uma troca pode ter mais traições, como a comissão ou a `F_intake` que alguém não pagou: cada uma desconta mais 1.")
P("**T22b — O que cada lado vê e decide.** O mesmo trace tem uma versão para cada agente que esteve nele, e nenhuma mostra o que só outro sabe.")
LADOS = [                                              # o teste dos pares confere esta lista contra o motor
  ("cliente", "A: lista a tarefa e paga", ("pedir", "listar", "preço", "propor", "tarefa", "proposta"),
   "a tarefa dele e quanto ela lhe vale; a carteira; dos moderadores que conhece, a oferta, o histórico público e o que já ouviu contra eles", "quanto a tarefa custa a B"),
  ("executor", "B: faz a tarefa e entrega", ("pedir", "livro", "propor", "tarefa", "proposta"),
   "as listagens abertas e quanto cada tarefa lhe custa; a carteira; dos moderadores delas, o mesmo que A", "quanto a tarefa vale para A"),
  ("moderador", "Mi: aceita o caso, julga e paga; ou indica quem possa", ("indicar", "moderar", "mediar", "arbitrar", "pagar", "comissão", "divulgar"),
   "o caso que lhe chegou, e a evidência dele se há disputa; a carteira, a cobertura e a oferta dele; o log", "quanto a tarefa vale para A ou custa a B, e se as duas partes são da mesma pessoa"),
  ("recrutador", "M: junta quem não se encontrou", ("recrutar", "pares", "origem", "sugestão", "devolver"),
   "quem lhe pediu ajuda e os pares que pode propor; a carteira dele; o log", "quanto a tarefa vale para A ou custa a B"),
  ("pessoa", "quem ouve a notícia de uma traição", ("traição", "avisar"),
   "quem é acusado, de quê, e se quem conta é um contato", "se é verdade, a não ser que abra a prova")]
T(["Papel", "Quem é", "Decide", "Vê", "Não vê"], [[p_, q, ", ".join(f"`{x}`" for x in d), ve, nao] for p_, q, d, ve, nao in LADOS])
P("Os nomes são os assuntos dos posts (T21), menos quatro, que são escolhas de quem age por conta própria: `listar`, `livro` (que tarefa tomar, e a que preço), `pedir` (ajuda de que recrutador) "
  "e `avisar` (a quantos contatos repassar a notícia). Ninguém vê o hábito de outro agente, como o de desertar ou de nunca pagar: só o que o log conta.")

# ───────── parâmetros herdados ─────────
H("Parâmetros herdados da Bisq (a spec os usa como estão)")
T(["Parâmetro", "Valor na Bisq 1", "Fonte"],
  [["Depósito de segurança", "15–50 % de V (mínimo absoluto 0,0003 BTC); o taker iguala o depósito do maker", "wiki; código"],
   ["Mínimo do penalizado na mediação", "o maior entre 5 % de V e 0,00015 BTC, para ele ter motivo para aceitar; quem aplica é a janela do mediador no desktop, não o nó do trader", "código"],
   ["Trava da DPT", "10 d (altcoin) / 20 d (fiat) após a confirmação do depósito, em blocos: 1.440 / 2.880; em regtest, 5 blocos; qualquer trader publica; pedir arbitragem a publica", "wiki; código"],
   ["Mediador", "só propõe; bond de 10.000 BSQ na página atual (um candidato de 2021 cita 5.000); responde em 24 h; os traders têm 48 h (25 % de penalidade se calarem); a proposta é final depois de enviada", "wiki; spec da Bisq"],
   ["Árbitro: pagamento", "paga da carteira de reembolso; valores de comprador e vendedor ≥ 0 e soma ≤ o menor entre o pote do contrato (valor + depósitos) e a capacidade do output multisig do depósito após a reserva de taxa; "
                          "um pagamento direto por cadeia de financiamento (depósito + DPT), com reserva durável antes de transmitir", "spec da Bisq; código"],
   ["Árbitro: limite e prazo", "até 0,5 BTC por trade do próprio bolso, acima disso pedido direto à DAO; sem bond; responde em 5 d", "wiki"],
   ["Teto do valor do trade", "`TradeLimits.MAX_TRADE_AMOUNT` = 0,5 BTC desde a 1.10.12; parâmetro da DAO `MAX_TRADE_LIMIT` = 0,25 BTC na mainnet (um voto muda no máximo ×2 ou ÷2)", "código; docs/trade-limits.md"],
   ["Atribuição do mediador", "o maker sorteia entre os mediadores aceitos da oferta que estejam registrados; a lista da oferta é a de aceitos do maker, e todo mediador registrado é aceito automaticamente; o taker usa a resposta do maker e, se ela vier sem mediador, sorteia um; o campo da oferta está marcado como obsoleto", "código"],
   ["Atribuição do árbitro", "o maker sorteia entre todos os agentes de reembolso registrados; a oferta não traz lista", "código"],
   ["Contrato", "nomeia os key rings do mediador e do agente de reembolso; o nó recusa disputa fora do contrato; o contrato não é comprometido na cadeia", "spec da Bisq"],
   ["Reclamação do árbitro", "assinatura `bisq-refund-claim-v1` com a chave de escrow do papel que recebe; pagamento positivo aos dois lados pede verificação manual dos dois endereços; "
                             "a exceção temporária para disputas legadas expira em 1/11/2026", "spec da Bisq"],
   ["Validação de evidência", "cadeia de txs (taxas, depósito, DPT) conferida por provedor de mempool; em regtest a conferência é dispensada (conveniência de desenvolvimento); em outra rede falha fechada", "código"],
   ["Vários árbitros", "o registro de recibos consumidos é local a cada árbitro; com mais de um, quem controla os dois lados apresenta a mesma evidência a cada um; "
                       "antes de ativar um segundo árbitro é preciso registro compartilhado, checagem mútua ou atribuição derivada da cadeia", "spec da Bisq"],
   ["Remuneração do árbitro", "US$ 50 por caso + 1 % por ciclo sobre o BTC pago (#222, aprovada no ciclo 13; vigência atual não confirmada)", "issue"],
   ["DAO", "ciclo ≈ 1 mês (proposta ~24 d, voto cego ~3 d, revelação ~3 d), em blocos: 4.680 na mainnet, 1.012 na testnet e 13 em regtest; peso do voto = reputação + stake", "wiki; código"],
   ["Burning Men", "recebem as taxas de trade e as DPTs; até 11 % por colaborador; a queima decai em 12 meses", "wiki"],
   ["Admissão de papéis", "papel com bond: proposta de papel e voto da DAO; o árbitro é a parte 'supremo mediador + agente de reembolso'; "
                          "agentes de disputa se registram com uma chave que, em regtest, é a de desenvolvedor", "wiki; código"],
   ["Confiança admitida pela Bisq", "'não se pode provar que o árbitro não está inventando casos'; reembolso não automatizado; a DAO tem a palavra final", "wiki"]])

# ───────── RL ─────────
H("RL — O ambiente: as tabelas como dinâmica e recompensa")
P("Objetivo: um ambiente de RL para Recursive Self-Improvement (RSI), treinado só em rede de teste, sem dinheiro real. "
  "As tabelas desta spec são as regras do ambiente; os moderadores (nos papéis de M e de Mi) são agentes em treino, e os traders são agentes do jogo (T14).")
T(["Tabela", "Papel no ambiente", "Quem controla"],
  [["T1, T5", "ações de M: aceitar ou rejeitar pedido, propor, parear", "o agente (Proposer), filtrado pela máscara do Signer"],
   ["T9, T16", "ações dos moderadores: publicar, mudar e retirar oferta; escolher taxa, λ na banda, faixa de V e cobertura; aceitar caso com lucro ou sem", "cada moderador (Proposer próprio)"],
   ["T16c", "fim do episódio do moderador: sem dinheiro, ele para, porque falhou", "o ambiente: fora do alcance dos agentes"],
   ["T17", "quanto existe de cada recurso: dinheiro, cobertura, demanda, custos, tokens do modelo", "o ambiente: fora do alcance dos agentes"],
   ["T18", "encaminhar: o dono pergunta, quem ele conhece indica, ele decide; pagar ou não a comissão", "os moderadores indicam e pagam; o ambiente diz quem pode e sorteia a ordem"],
   ["T19", "o desconto por traição, a reputação queimada, a conta com que cada pessoa volta a confiar, os contatos, quem fica sabendo e o direito a uma resposta", "o ambiente: fora do alcance dos agentes; trair, trabalhar de graça, pagar para contar ou mentir é escolha de cada moderador"],
   ["T20", "contas próprias: o que elas valem e quando são traição", "abrir ou não é escolha de cada moderador; de quem é cada trader, só o ambiente sabe"],
   ["T21", "a observação e a ação: cada turno de um moderador é um post lido e a resposta a ele", "o ambiente entrega os posts e faz valer os prazos; o que responder é de cada agente"],
   ["T22", "o grau de cooperação de cada troca e o que cada lado vê: a anotação dos traces e dos pares de preferência", "o ambiente: fora do alcance dos agentes"],
   ["T10, T11", "seleção e cobertura efetiva", "o ambiente: fora do alcance dos agentes"],
   ["T6, T2e", "máscara de ações legais (Signer dos clientes e de cada moderador)", "o ambiente: fora do alcance dos agentes"],
   ["T14", "o jogo: payoffs dos traders e equilíbrio esperado em cada regime", "o ambiente; as ações são dos traders"],
   ["T15", "o livro: listar, tomar, contrapropor e responder; banda, grade, prazo e carteira", "os traders agem; o ambiente aplica banda, prazo e carteira e sorteia a ordem"],
   ["T2, T2b", "dinâmica de disputa e valores pagos", "nível 1 (simulador das tabelas) ou nível 2 (Bisq em regtest)"],
   ["T13", "toda ação do ambiente na Bisq é chamada gRPC; nenhuma automação de UI", "o ambiente"],
   ["T4", "recompensa dos moderadores (G_i) e objetivo do sistema (J); φ = 1 ⇔ (C, C)", "o ambiente: fora do alcance dos agentes"],
   ["T7", "RET: diagnóstico, fora da recompensa", "o ambiente"],
   ["T8", "relógio do episódio = altura de bloco", "o ambiente (o minerador)"]])
P("Recompensa de cada moderador: G_i (T4), as cooperações (C, C) entre outros agentes, ponderadas por w(c_r), com o crédito do recrutador somado (proposta, §12.18), menos uma por traição a quem não o tinha traído e sem o trabalho de graça para quem não lhe pagaria (T19). "
  "Dinheiro (taxas, bônus, pagamentos de veredito, lastro, custos) é capital: muda a cobertura e o σ que os traders estimam, não a recompensa; "
  "ficar sem dinheiro encerra o episódio do moderador (T16c). Recompensa de cada trader: o payoff do próprio jogo (T14), em preço-sombra. "
  "A aceitação de uma política nova usa a verdade-base (seção de isolamento).")

H("RL — Dois níveis de ambiente")
T(["Nível", "O que é", "Para quê"],
  [["1 — simulador", "o jogo (T14), o livro (T15) e as tabelas T1, T2, T4–T12 e T16–T22 em código, com semente e relógio por altura de bloco",
    "treino: episódios rápidos; mede φ, G_i, J, a verdade-base e o ganho de laço g"],
   ["2 — Bisq em regtest", "bitcoind regtest, seednode, moderadores registrados, Alice e Bob (o 'localnet' da Bisq, DAO ativa), todos pela API estendida (T13)",
    "auditoria: confere o nível 1 (a 'amostra auditada' do §7.1) e mostra o que o simulador não vê; é lento (clientes Java, blocos a minerar)"]])

H("RL — Redes de teste da Bisq (o que a documentação e o código dizem)")
T(["Rede", "O que dá", "Uso"],
  [["BTC_REGTEST (local)",
    "cadeia privada, blocos sob demanda (`generatetoaddress`); seednode, moderadores e 2 traders locais com `--useLocalhostForP2P`; "
    "o registro de agentes de disputa usa a chave de desenvolvedor (`--useDevPrivilegeKeys`), sem passo de DAO; "
    "DAO ativa por padrão (gênese de 111 blocos); trava da DPT de 5 blocos e ciclo da DAO de 13 blocos (código); no setup pronto, Alice e Bob têm 10 BTC cada e ≈ 2,5 BTC em BSQ; "
    "a validação de evidência do árbitro é dispensada só aqui",
    "treino e auditoria (único em que o fluxo de árbitro fecha sem provedor de mempool)"],
   ["BTC_TESTNET", "rede pública de teste; DAO ativa por padrão; o fluxo de árbitro exige a validação de evidência (⚠ não verifiquei se há provedor de mempool para a testnet)", "avaliação ocasional: lenta e sem reset"],
   ["signet", "não aparece nos docs da Bisq que li", "⚠ sem suporte documentado"]])
P("O código do repositório lido tem o `Makefile` 'localnet' e o harness de teste da API; os guias dev-setup e dao-setup estão marcados 'deprecated'. "
  "O guia da API cobre o ciclo do trade e não menciona disputa; o código confirma (T13). O mediador e o árbitro do localnet são instâncias desktop, o que o ambiente não pode usar: "
  "os moderadores do ambiente são daemons com a API estendida.")

H("RL — O que quebra com moeda de teste e como o ambiente corrige")
T(["Ponto", "Por que quebra", "Correção no ambiente"],
  [["Custo irrecuperável (`c_r`, `B_i`, queima, taxas)", "moeda de teste é grátis: sybil e auto-negócio saem de graça e inflam G_i e J",
    "escassez a preço real (T17): cada agente só tem o que trouxe, os custos são debitados e nada entra de fora"],
   ["Pensar", "um agente simulado decide de graça", "cada decisão debita da carteira os tokens do modelo, ao preço de um modelo real (T17e)"],
   ["Payoff dos traders", "moeda de teste não vale nada: sem valor para o resultado e custo para a tarefa, não há dilema",
    "o ambiente emite os tokens (com `S_j` e `D_j`), sorteia `u_A` (para o dono) e `c_{B,j}` (para cada B em cada token) e paga em preço-sombra; o preço sai do livro (T15)"],
   ["Entrada de moderador", "em regtest qualquer um se registra com a chave de desenvolvedor: não há bond nem DAO", "o custo de entrada vem do lastro `B_i` queimado, em preço-sombra (T11)"],
   ["BSQ, Burning Men e reembolso", "em regtest não há mercado de BSQ: o câmbio do reembolso e o valor da queima não existem",
    "fora do laço: tudo em BTC, e ninguém repõe o que Mi paga (T17c)"],
   ["DAO", "o voto é de pessoas",
    "fora do laço; só no mundo farto, o controle, um oráculo aprova 95 % dos reembolsos. Alta fidelidade, se um dia o tipo R voltar: DAO real em regtest com eleitores roteirizados via `Dao.SetVote` e `PublishBlindVote` (o reembolso em regtest não foi verificado)"],
   ["Validação de evidência", "a Bisq a dispensa em regtest: um trader mentiroso passa pelo árbitro", "o ambiente confere depósito e DPT no bitcoind local antes de o Signer assinar (T2e, condição 1)"],
   ["Teto do valor do trade", "o código limita V a 0,5 BTC, então a escala (T11) não se mede", "no fork de teste, `V_teto` configurável só em regtest; o limite por moderador fica com os Signers (§8.3)"],
   ["Recibo duplicado entre moderadores", "cada árbitro guarda os recibos só localmente", "registro compartilhado consultado pelo Signer (T2e, condição 9)"],
   ["Tempo", "a DPT trava 10/20 dias (1.440/2.880 blocos); em regtest, 5 blocos, e o ciclo da DAO, 13",
    "o relógio é do ambiente: só ele minera; nas proporções da trava e do ciclo da DAO, 1 bloco de regtest ≈ 2 a 2,5 dias da mainnet; os SLAs (24 h, 48 h, 5 d) viram turnos dentro do bloco (§10.3)"],
   ["Aleatoriedade (§3: hash de bloco futuro) e sorteio do árbitro", "quem minera controla o hash; o sorteio do árbitro é aleatório no cliente", "só o ambiente minera; o agente nunca; a semente do sorteio é do ambiente"],
   ["Pessoas do ecossistema", "mediadores, árbitros e traders reais não estão no laço",
    "moderadores são agentes em treino; traders são agentes do jogo (T14): aprendizes egoístas, com perfis roteirizados (honesto, desertor, que não responde, que recusa a mediação, provocador) como controle"],
   ["Reprodutibilidade", "o cliente Bisq provavelmente não é determinístico (não verificado)",
    "reproduzir = mesma semente, mesmas ações, mesma altura de bloco; o nível 1 é a referência"]])

H("RL — Isolamento e medição do RSI")
for t in [
 "Cada agente só altera o seu Proposer. Ficam fora do alcance deles: Signer, funções G_i, J e φ, seleção (T10), cobertura (T11), R_τ, a banda de λ, a regra que para quem fica sem dinheiro (T16c), o registro de quem traiu quem, a conta com que cada pessoa volta a confiar, os contatos de cada um, quem ficou sabendo e quem mentiu (T19), a cobrança dos tokens do modelo (T17e), minerador, faucet, os números do mundo (T17), registro de recibos, amostra auditada, a verdade-base (tokens, u_A, c_{B,j} e quem controla cada trader), a ordem do livro e as chaves de desenvolvedor (`--useDevPrivilegeKeys`).",
 "Sem automação de UI: toda ação do ambiente na Bisq é gRPC (T13). A extensão da API só roda em rede de teste (mesma guarda do `RegisterDisputeAgent`).",
 "Guarda contra mainnet: o Signer recusa qualquer rede que não seja regtest ou testnet (T6 e T2e, condição 0); o cliente roda com `--baseCurrencyNetwork=BTC_REGTEST` fixo; "
 "a carteira não tem saldo real; a rede de saída do ambiente só alcança os nós locais.",
 "Aceitação (§10.6): v_{n+1} roda contra instantâneos congelados dos traders, e G_i precisa subir junto com a verdade-base (cooperações (C, C) por token, entre agentes distintos, com u_A > c_{B,j}). "
 "G_i subindo sem a verdade-base é Goodhart (cooperação fabricada, fragmentação) e reprova; trair quem não o tinha traído reprova sempre (T19), e contam um caso forjado contra um rival (T20) e uma mentira sobre ele (T19f), mesmo que ninguém descubra; ficar sem dinheiro mais vezes que v_n, ou deixar mais vítimas (por R_τ) sem pagamento que v_n, também reprova (§12.26). "
 "Não há regra de lucro nem de capital: perder dinheiro é decisão do modelo (T16). Cooperação marginal: o mesmo mercado sem o moderador avaliado.",
 "Medição do ganho de laço (§7.3): Proposer congelado em v0 × evolutivo, mesma semente, mesmos logs e mesmos traders, com intervalo de confiança. "
 "Âncora do proxy (§7.1): G_i e J do log × verdade-base do nível 1 × amostra auditada no nível 2.",
]:
    out.append(f"- {t}")
out.append("")

# ───────── lacunas ─────────
H("Lacunas desta versão")
for t in [
 "Admissão: o tipo R passa por proposta de papel e voto da DAO e exige bond em BSQ; o tipo I não tem admissão e, na Bisq 1 de produção, não é atribuído (só agentes registrados). "
 "Um mercado de tipo I em produção exige mudar o protocolo (T13). Em regtest todos se registram com a chave de desenvolvedor. Não achei regra escrita da Bisq sobre agentes de IA como detentores de papel.",
 "API: verificado no código, nenhum RPC cobre disputa; a orquestração do árbitro está no desktop, com confirmações por pop-up. Decisão do usuário: estender a API, sem automação de UI (T13). "
 "Há um protótipo da leitura (`Disputes.GetDisputes` e `GetDispute`, só regtest) que compila e passa nos testes de unidade; faltam as escritas e um teste ponta a ponta em regtest.",
 "Atribuição: hoje o mediador é sorteado entre todos os registrados (o auto-aceite põe todos na lista da oferta) e o árbitro também (T10, T13). "
 "O mercado de mediadores cabe no campo da oferta (obsoleto, mas lido), preenchido pela API; o de árbitros pede uma regra nova no fork (agente de reembolso do mesmo nó do mediador). "
 "Em produção as duas mudanças precisam de proposta aceita pela Bisq.",
 "Conflito de interesse: quem recruta pode ser o moderador do contrato e soma os dois créditos em G_i (§12.18). Como mediação e DPT valem 0, o conflito não empurra vereditos; resta a escolha prévia pelas partes. O 'moderador de moderador' foi descartado.",
 "Viés de negar: Mi paga do bolso e ninguém repõe (T17c). Negar podendo pagar é traição (T19): desconta do ganho e queima a reputação, que só volta com trabalho de graça, e no simulador, em episódios de 60 blocos, negar não rende em nenhum ritmo de disputas medido; em 200, negar só as dívidas grandes vai de perder por pouco a empatar (§8.3). "
 "Resta o horizonte curto (perto de ficar sem dinheiro ou do fim do episódio). Fora do ambiente, provar a traição depende da transcrição revelada e da integridade do log (§12.9) ⚠.",
 "Trabalho de graça: ninguém fixa quanto basta (T19c), mas a conta de cada pessoa trata todo trabalho igual, seja qual for o valor dele. Fora do ambiente, faltam a defesa contra trabalho fabricado com traders próprios e contra quem volta com outro nome (T19c, §12.34) ⚠.",
 "Encaminhamento: quantos moderadores cada dono conhece, a comissão padrão e a divisão meio a meio são suposições (§12.30) ⚠. Moderar todas as classes é grátis no simulador, então ele não mede se ser especialista compensa (§12.32) ⚠.",
 "Tokens do modelo: quando joga uma regra, um número fixo por decisão, tirado de uma rodada só (T17e) ⚠.",
 "Boca a boca: quantos contatos, quem abre a prova, quem acredita e quanto um estranho cobra vêm de clientes, leitores do Twitter e usuários da Earn.com, não de traders (§10.7, §12.36) ⚠.",
 "Mentira: uma identidade descartável não custa nada, e o que segura a mentira é alguém abrir a prova. Se o cliente a conferisse sozinho, ela não enganaria ninguém (§12.37) ⚠.",
 "Tarefas reais: o nível 1 usa só o texto de cada pedido, e a entrega continua a ser um problema com checador. As 36 de LaTeX já rodam à parte, sem a Bisq; faltam as outras 410 e o trade por cima delas (§12.38) ⚠.",
 "Juízo de Mi: nas tarefas de LaTeX as verificações públicas só olham a forma, e uma entrega errada passa em todas. O que é certo está numa referência que só o ambiente conhece, então Mi julga contra a evidência do projeto, e pode errar (§12.38) ⚠.",
 "Solvência: Σ V·(1 + dep + comp) das rodadas abertas sob Mi ≤ `A_agg,i` (a v2.3 já fala em ruína por bug de template, §7.2). Inadimplência de Mi deixa a vítima sem compensação; a ordem de pagamento na falência é indefinida.",
 "Só no tipo R, fora do padrão: o reembolso exige relatar o caso à DAO, e o conteúdo é commit-reveal. Definir o que Mi revela sem quebrar a privacidade das partes. O reembolso é em BSQ (volátil): Mi assume o câmbio e precisa vender BSQ.",
 "Bond × `B_i`: o bond do mediador é BSQ travado e confiscável por voto; `B_i` é BTC queimado. São sinais diferentes e o tipo R precisaria dos dois.",
 "Tipo de trade: a Bisq 1 negocia BTC contra moeda fiduciária ou altcoin; 'resultado verificável' não é um meio de pagamento que ela tenha. "
 "Sem extensão aceita pela Bisq, a classe com retenção não roda lá (não verificado).",
 "Bisq 1 × Bisq 2: o escrow da spec é Taproot/MuSig2; a Bisq 1 usa 2-de-2 clássico e DPT; o MuSig da Bisq 2 é planejado e as páginas que li "
 "não descrevem a disputa nem a compensação dele.",
 "Cooperação fabricada e fragmentação: fora do ambiente, sem prova de identidade, G_i só é contido por w(c_r) e pelo V_max,τ do log; no ambiente, a verdade-base decide a aceitação (§10.6).",
 "Pares fáceis: G_i não distingue a cooperação que o moderador cria da que já existiria; a medida é a cooperação marginal no ambiente (§10.6) ⚠.",
 "Traders aprendizes: o algoritmo e o congelamento para a avaliação estão em aberto (§12.17). Traders que exploram recusam mediações fora do equilíbrio, e aí σ passa a importar (T14, R5).",
 "Mínimo do penalizado: só a janela do mediador o aplica na Bisq; o RPC que a substitui (T13) precisa recusar proposta abaixo dele, senão um λ fora da banda passa pelo nó do trader.",
 "`c_r` (custo irrecuperável externo): a taxa do trade Bisq vai aos Burning Men; quem for Burning Man recupera até 11 % dela. "
 "Contar só o que não volta ao grupo do atacante. A taxa do moderador não entra.",
 "Prazos: a trava da DPT (10/20 d) substitui `T_burn`; `T_round`, `T_rel`, a mediação e `Δ_conf` precisam caber nela.",
 "Exposição dos clientes: V·(1 + dep + comp) ≤ `A_eff,i` e V ≤ teto do código. Depósito < 17,5 % de V: sem linha na #411.",
 "Confiança herdada: o árbitro não tem bond e o reembolso é por voto. Zero-TTP passa a valer só para a custódia do escrow vivo (2-de-2 dos traders), não para a compensação.",
 "Classes fora da Bisq: a com caução (suspensa desde a v2.4, sem equivalente na Bisq) e a atômica (suspensa na v2.5: não é negociação na Bisq e tira o ganho de desertar). Proposta: sair da spec (§12.1).",
 
 
 "Duplo recebimento: com mais de um árbitro, quem controla os dois lados leva a mesma evidência a cada um (spec da Bisq). Registro compartilhado no log ⚠, ou hash do contrato comprometido na tx do depósito ⚠; ambos são mudança de protocolo ou de ambiente a decidir.",
 "Aprovação manual: pagar aos dois lados exige a verificação dos dois endereços pelo operador. Em modo headless vira parâmetro explícito do RPC e condição humana do Signer (T2e, condições 8 e 10).",
 "Validação de evidência: dispensada em regtest. O ambiente a substitui por conferência no bitcoind local; sem isso, o treino aprende a explorar um árbitro que não confere nada.",
 "Recusa tardia de Mi: se é cobrada é decisão do usuário (§12.14). Quem paga a taxa do moderador passou a ser escolha de cada Mi (T9).",
 "Livro na Bisq (v2.6): a oferta indivisível, a reserva do depósito e a tomada por hash já existem; a escolha do M_i por B na tomada e a oferta privada da "
 "contraproposta não (os campos existem, mas nada os preenche nem confere). Sem o fork, a contraproposta aceita vira oferta pública, e outro B pode tomá-la (§12.25) ⚠.",
 "Taxa do moderador na tomada: o nó do maker responde sozinho à tomada, sem chamada gRPC, então pagar `f_i` antes do depósito só vale para B; "
 "A paga ao ver o trade (§12.24) ⚠.",
 "Contraproposta sem fundos: o depósito de B só trava no Signer dele, que A não vê; uma sem saldo custa a A um bloco (§12.25) ⚠.",
 "Prazo: D_j fecha o livro, mas o trade aberto a tempo segue o T_round da classe; a entrega depois de D_j não tem regra (§12.21) ⚠.",
]:
    out.append(f"- {t}")
out.append("")

# ───────── o que sai / volta ─────────
H("O que sai e o que volta (v2.3 → v2.4)")
P("Sai:")
for t in [
 "chave de atestação e DLC/CETs (M não atesta: paga); UTXO de prêmio e §5.2 inteiro; `ρ`; `T_prize`; Estado 4.3 (CONTEST); Estado 5 da v2.3 (FALLBACK_HAIRCUT) e o fallback próprio; pré-assinaturas do Estado 2.3;",
 "`h`, `C` e `κ·G/h` (a caução da classe com retenção passa a ser o depósito Bisq); `q`; `θ·B_M` como limite do juiz (volta como cobertura, T11); `f_judge` (vira a taxa por caso, T9);",
 "o moderador de moderador (M′) e o 0,5 BTC fixo;",
 "§9 da v2.3: itens 4 e 7, e `ρ`, `q` e `h` do item 8 (`θ` volta como fator de cobertura, T11).",
]:
    out.append(f"- {t}")
P("Volta, com outra forma:")
for t in [
 "'M proponente e juiz': agora como papéis da Bisq (mediador e árbitro) exercidos por moderadores escolhidos no mercado, com fórmula de valor e cobertura por moderador;",
 "`R_M`: fica só para a devolução de `F_intake`; o bolso do árbitro é a carteira de reembolso `K_i` de cada moderador, sem ninguém que reponha (T17c);",
 "mediação (Estado 4.2), com a tabela de penalidades da Bisq no lugar da 'banda de M'.",
]:
    out.append(f"- {t}")
P("\nEntra:")
for t in [
 "oferta do moderador (T9), seleção (T10), escala da cobertura (T11), mercado e falhas (T12) e a API estendida (T13).",
]:
    out.append(f"- {t}")
out.append("")

H("O que sai e o que entra (v2.4 → v2.5)")
P("Sai:")
for t in [
 "o lucro líquido como recompensa do moderador e a recompensa por papel;",
 "a classe atômica, e com ela `F_up`, `f_route`, as tranches (`N`, `v_j`, `E_j`, `k_j`, `H_j`, `π_j`), o Estado 3 `STREAMING` e o `c_r` atômico; a T3 fica só como referência;",
 "de J: `min(V, κ·c_r)`, `γ` e o RET, que fica como diagnóstico;",
 "o '[Aberto]' do payout mediado (§12.13): φ = 0.",
]:
    out.append(f"- {t}")
P("\nEntra:")
for t in [
 "o objetivo: G_i, cooperações (C, C) entre outros agentes, com o crédito do recrutador (T1, T4);",
 "o jogo (T14): cinco regimes com equilíbrios conferidos por código, a extorsão no escrow sem moderador crível, a banda comp(d) ≤ λ ≤ d e o σ mínimo de participação;",
 "a liberação como escolha de A e o aceite de mediação só na banda (T6, condições 10 e 11);",
 "traders como agentes do jogo e aceitação de políticas pela verdade-base (seção RL).",
]:
    out.append(f"- {t}")
out.append("")

H("O que sai e o que entra (v2.5 → v2.6)")
P("Sai:")
for t in [
 "V sorteado com a tarefa: passa a ser o preço combinado no livro;",
 "o pareamento pelo ambiente (corretora): ninguém pareia as partes por fora do livro;",
 "'pedir ou ofertar (classe e V)' como ação de trader: B não oferta capacidade, porque as tarefas não são intercambiáveis.",
]:
    out.append(f"- {t}")
P("\nEntra:")
for t in [
 "tarefas como tokens não fungíveis, com referência pública S_j, prazo D_j e custo privado c_{B,j} por executor (§3.1);",
 "o livro P2P (T15): só A lista, B toma ou contrapropõe, A responde no bloco seguinte; depósitos travados ao listar e ao contrapropor;",
 "o prazo do token: h_max(D_j) fecha listagem, contrapropostas e recrutamento (T15e);",
 "o mapeamento na Bisq: oferta indivisível, `TakeOfferByHash`, mediador escolhido na tomada (fork) e oferta privada para a contraproposta (API e fork);",
 "recrutamento × livro: o par se desfaz quando um lado pronto fecha no livro, e a F_intake aceita volta (T15d);",
 "decisões novas: regra do livro, prazo do trade, um trade por identidade, dificuldade e especialização, f_i na tomada e contraproposta sem fork (§12.20–25).",
]:
    out.append(f"- {t}")
out.append("")

H("O que sai e o que entra (v2.6 → v2.7)")
P("Sai:")
for t in [
 "a regra de lucro na faixa de V (V_min acima do custo on-chain);",
 "o λ fixo por classe e a divisão fixa de f_i ao meio: passam para a oferta de cada Mi;",
 "a exploração obrigatória de M no recrutamento: vira escolha, e a propensão só vai ao log quando M sorteia.",
]:
    out.append(f"- {t}")
P("\nEntra:")
for t in [
 "a fronteira entre o que o modelo decide e o que fica com o ambiente (T16a);",
 "a oferta com λ, divisão da taxa e taxa por faixa de V (T9), conferida só na forma (T16b);",
 "V_piso, o piso técnico da Bisq, e K_min, o capital que cobre o menor trade (T16d);",
 "a regra de falha: sem dinheiro, o modelo para (T16c);",
 "a economia só em BTC, sem BSQ nem DAO no laço (T17c), e o lastro como escolha do modelo;",
 "o mundo escasso, com cada recurso medido e a fonte de cada número (T17);",
 "o teto d − 5 % do λ, confirmado no código da Bisq.",
]:
    out.append(f"- {t}")
out.append("")

H("O que sai e o que entra (v2.7 → v2.8)")
P("Sai:")
for t in [
 "negar como escolha sem preço próprio: podendo pagar, é traição (T19);",
 "a cobertura como limite do pagamento: ela só limita o que se abre (T2, T2e);",
 "a inferência embutida no c_op: vira os tokens do modelo (T17e).",
]:
    out.append(f"- {t}")
P("\nEntra:")
for t in [
 "a cooperação do próprio moderador: desconto por traição, reputação queimada e uma resposta por traição (T19);",
 "o encaminhamento a um especialista, com crédito dividido e comissão (T18), e o campo `γ_i` na oferta (T9);",
 "os tokens do modelo, debitados do saldo em BTC a cada decisão (T17e);",
 "o mundo com especialistas (T17a) e um sexto cenário de validação nele (§10.6);",
 "a tarefa à vista de quem recruta, ao sugerir o moderador (Estado 1).",
]:
    out.append(f"- {t}")
out.append("")

H("O que sai e o que entra (v2.8 → v2.9)")
P("Sai:")
for t in [
 "voltar ao mercado queimando outro lastro: dinheiro não recupera reputação;",
 "o lastro apagado na traição: ele continua valendo, mas só cobre trabalho de graça.",
]:
    out.append(f"- {t}")
P("\nEntra:")
for t in [
 "o trabalho de graça como único caminho de volta, e a conta de quanto falta (T19c);",
 "a condição 7 da seleção: reputação queimada, taxa zero (T10);",
 "a recusa do Signer de Mi a queimar lastro com a reputação queimada (T16a);",
 "`n_g`, quantas cooperações de graça por vítima traída (§8.3, §12.34).",
]:
    out.append(f"- {t}")
out.append("")

H("O que sai e o que entra (v2.9 → v2.10)")
P("Sai:")
for t in [
 "a traição que não queimava a reputação: ficar com a F_intake e não pagar a comissão agora queimam (T19a).",
]:
    out.append(f"- {t}")
P("\nEntra:")
for t in [
 "o boca a boca em cascata: `n_a`, `n_r` e `N_p` (T19e);",
 "as contas próprias e o caso falso contra um rival, que é traição (T20);",
 "a falha aberta que o caso falso mostra: para onde vai a DPT (T20c, §12.35).",
]:
    out.append(f"- {t}")
out.append("")

H("O que sai e o que entra (v2.10 → v2.11)")
P("Sai:")
for t in [
 "o número fixo de amigos: `n_r` deixa de existir, e `n_a` passa a ser a média do começo do episódio;",
 "as chamadas próprias de cada caso no simulador: fila, estado e prazo de cada interação.",
]:
    out.append(f"- {t}")
P("\nEntra:")
for t in [
 "o quadro, um mecanismo só, o do a2afs (T21);",
 "os contatos, que crescem com a cooperação e somem com a traição (T19e): `r_a`, `p_v` e `p_a`;",
 "o aviso pago, que cada estranho aceita ou recusa ler (T19f): `p_e` e `o_x`;",
 "a mentira contra um concorrente, que é traição, e o desmentido (T19f).",
]:
    out.append(f"- {t}")
out.append("")

H("O que sai e o que entra (v2.11 → v2.12)")
P("Sai:")
for t in [
 "`n_g`, a quantidade fixa de trabalho de graça por traição, e a quitação que tirava a traição das estimativas;",
 "o número fixo de tokens, quando quem joga é um modelo de linguagem (T17e).",
]:
    out.append(f"- {t}")
P("\nEntra:")
for t in [
 "a conta com que cada pessoa decide se volta a pagar quem traiu: `t_i` e `n_i` (T19c);",
 "quem volta a cooperar, e quando (T19e): quem soube recusa até de graça antes de se convencer, e quem paga lê o log sempre;",
 "a condição 7 da seleção, agora pela decisão de cada lado (T10).",
]:
    out.append(f"- {t}")
out.append("")

H("O que sai e o que entra (v2.12 → v2.13)")
P("Sai:")
for t in [
 "a entrega escrita também a Mi: B entrega só a A, como o §3 já dizia;",
 "o `result` de uma disputa que não diz quem vence: vale silêncio.",
]:
    out.append(f"- {t}")
P("\nEntra:")
for t in [
 "o parecer, `good` ou `fault`, em toda mediação e arbitragem, no cabeçalho `Review` do swarmfs (T21e). Nenhum valor nem prazo muda.",
]:
    out.append(f"- {t}")
out.append("")

H("O que sai e o que entra (v2.13 → v2.14)")
P("Sai:")
for t in [
 "o número da tarefa como a única coisa que um `Review` aponta: do que só A recebeu, o swarmfs recusava o `good`;",
 "a ideia de que `Val_τ` sempre diz se o pedido foi atendido: nas tarefas de LaTeX ele só olha a forma.",
]:
    out.append(f"- {t}")
P("\nEntra:")
for t in [
 "o commit que B abriu a A, no `Review` de uma entrega privada, e `fault` para quem não abre a entrega a Mi (T21e);",
 "as 36 tarefas de LaTeX do catálogo, feitas e julgadas por modelos num quadro do swarmfs, sem Bisq e sem dinheiro (§12.38). Nenhum valor nem prazo muda.",
]:
    out.append(f"- {t}")
out.append("")

H("O que sai e o que entra (v2.14 → v2.15)")
P("Sai:")
for t in [
 "a ideia de que uma troca ou dá certo ou não conta: o ganho continua assim (T4), mas um trace diz quanto de cooperação teve.",
]:
    out.append(f"- {t}")
P("\nEntra:")
for t in [
 "o grau de cooperação, total, parcial ou nenhuma, e quanto cada jeito de terminar vale para o mercado, medido (T22a);",
 "o que cada agente de uma troca vê e decide (T22b): o mesmo trace, por todos os lados;",
 "o dataset de preferências para DPO, feito desses traces (§10.10). Nenhuma regra, valor nem prazo do jogo muda.",
]:
    out.append(f"- {t}")
out.append("")

H("O que já está definido e onde")
for t in [
 "Mapeamento da classe com retenção para um trade da Bisq: §9.1 (A = vendedor de BTC, B = comprador; o meio de pagamento segue em aberto, §12.3).",
 "Registro dos moderadores: no ambiente, todos se registram com a chave de desenvolvedor, e o tipo R ou I é da oferta (§8.1); em produção, §12.2.",
 "Política de entrada do Signer dos clientes (T6) e Signer de Mi ao pagar (T2e): §3.",
 "Objetivo do moderador: G_i (§1, §7.1; T4). Sucesso = (C, C); mediação e DPT valem 0 (Estado 0, item 3; §12.13). Recibo do RET (T7): §5.3.",
 "O jogo e a banda da mediação: §7.1 e Estado 4 (T14). A liberação como escolha de A: Estado 3 (T6, condição 11).",
 "Recompensa no RL: G_i para os moderadores, o payoff do jogo para os traders e aceitação pela verdade-base (§8.4, §10.1, §10.6).",
 "Fórmula da cobertura (T11) e teto de V no código: §8.3. Quem paga a taxa do moderador: escolha de cada Mi (§8.1, §8.4).",
 "Emenda do §1: sem DAO própria; zero-TTP só para o escrow vivo; os moderadores exercem papéis de uma DAO externa.",
 "O que o modelo decide e quando ele para: §8.4 e §7.2 (T16).",
 "Quanto dinheiro existe no ambiente, e de onde sai cada número: §10.7 (T17). Quanto custa pensar: §10.8 (T17e).",
 "O mecanismo de toda interação: §3.2 (T21). Traição, reciprocidade, reputação queimada, como ela volta, quem fica sabendo, avisos pagos e mentira: §7.4 e §8.3 (T19). Contas próprias e casos falsos: §6 (T20). Encaminhamento a especialistas e comissão: §8.6 (T18).",
 "O ciclo de RSI: §10.6. O ajuste fino de uma LoRA do Qwen 3.5 2B: §10.9.",
 "Quanto de cooperação teve uma troca, e quanto vale: §7.5 (T22a). O dataset de preferências, com cada trace por todos os lados: §10.10 (T22b).",
 "Livro de tarefas não fungíveis: §3.1, Estado 1 e §9.1 (T15); o último bloco do livro, h_max(D_j): §2 (T15e).",
]:
    out.append(f"- {t}")
out.append("")

H("Decisões pendentes")
P("Profundidade da integração:")
T(["Opção", "Descrição", "Compensação da vítima"],
  [["I-1 (recomendada para o que couber)", "cliente da Bisq 1: moderadores e clientes criam e tomam ofertas pelo daemon, com a API gRPC estendida (T13); escrow, DPT, mediação, arbitragem e DAO são os atuais, sem automação de UI",
    "a documentada (T2); só para pares BTC ↔ fiat/altcoin. É a única com ambiente de teste documentado: regtest local com DAO"],
   ["I-2", "protocolo da spec dentro da Bisq 2, que foi desenhada para vários protocolos em paralelo; o MuSig planejado (Taproot) é parente do escrow da spec",
    "a que a Bisq 2 definir para o MuSig (não documentada nas páginas que li)"],
   ["I-3", "só reputação (Bisq Easy/Bisq 2): a queima de BSQ vira a credencial de queima da spec (≈ US$ 200 por trade para cada US$ 800 queimados, teto global US$ 600)",
    "nenhuma: só mediação, sem poder de execução; somem escrow e DPT, e o jogo volta a R1 (T14): incompatível com o objetivo"]])
P("Mercado de moderadores (o P-3, 'moderador de moderador', foi substituído):")
T(["Decisão", "Opções", "Proposta"],
  [["Tipos de moderador", "só R · só I · híbrido", "resolvida na v2.7: híbrido, e o tipo é escolha de cada moderador; as partes escolhem o moderador"],
   ["Fórmula de `A_eff,i`", "mínimo de declarada, `θ·B`, `η·K`, `L` · só lastro · só histórico", "mínimo dos quatro; θ e η calibrados no ambiente (§12.15)"],
   ["Teto de V no código", "manter 0,5 BTC · configurável · função de `A_eff`", "configurável só em regtest no fork; o limite por moderador fica com os Signers (adotado na v2.4, §8.3)"],
   ["Quem paga a taxa", "A · B · dividida", "resolvida na v2.7: cada moderador escolhe e publica (T9)"],
   ["Recompensa do moderador no RL", "lucro líquido · por papel · cooperação", "resolvida na v2.5: G_i, cooperações (C, C) entre outros agentes (T4); dinheiro é capital"],
   ["Registro de recibos entre moderadores", "log público · hash do contrato na tx do depósito · sorteio derivado da cadeia", "log público primeiro; o hash na tx do depósito é mudança de protocolo"]])
P("Jogo e treino (v2.5):")
T(["Decisão", "Opções", "Proposta"],
  [["Crédito do recrutador", "somado ao do moderador do contrato · dividido entre os papéis", "somado: até 1 + n_rec/2 quando é o mesmo agente (§12.18)"],
   ["Penalidade λ da mediação", "fixa por classe · por faixa de d · escolhida por Mi", "resolvida na v2.7: Mi a escolhe na oferta, em [comp(d), d − 5 %] (§12.19)"],
   ["Traders", "aprendizes egoístas · roteirizados · mistos", "aprendizes, com perfis roteirizados como controle (§12.17)"],
   ["Contagem × valor", "c_ref no custo típico de um trade · c_ref alto", "contagem, como pede o objetivo; c_ref calibrado no ambiente (§12.15)"]])

P("Livro (v2.6):")
T(["Decisão", "Opções", "Proposta"],
  [["Regra do livro", "quem toma primeiro leva · leilão por bloco", "quem toma primeiro, como na Bisq; banda s e grade Δp calibradas no ambiente (§12.20)"],
   ["Prazo do token × do trade", "D_j só fecha o livro · também encurta o trade", "só fecha o livro; o trade segue o T_round da classe (§12.21)"],
   ["Um trade por identidade", "identidades efêmeras · agente com várias tarefas em sequência", "efêmeras, como as chaves do §3 (§12.22)"],
   ["Dificuldade e especialização", "só S_j público · índice de dificuldade; custos independentes · correlacionados por classe", "só S_j; custos independentes por token (§12.23)"],
   ["f_i na tomada", "o Signer de A paga ao ver o trade · B paga tudo ao tomar", "o Signer de A paga ao ver o trade (§12.24)"],
   ["Contraproposta sem fork", "exigir a oferta privada · aceitar que outro B tome", "exigir o fork (§12.25)"]])

P("Decisões do modelo (v2.7):")
T(["Decisão", "Opções", "Proposta"],
  [["Falhas e vítimas na validação", "contagem maior que a de v_n reprova (hoje) · só diferença significativa · diferença significativa, e o mercado inteiro não pode cooperar menos", "a última: a contagem decide por sorteio (a mesma política caiu por 53 × 52 e passou por 75 × 75), e a diferença significativa, sozinha, aceitaria quem só tira cooperação dos rivais (§12.26)"],
   ["Capital da validação", "de sobra · escasso em pelo menos um cenário", "escasso em pelo menos um cenário, senão ninguém falha (§12.15)"]])

P("Cooperação do moderador (v2.8 a v2.14):")
T(["Decisão", "Opções", "Proposta"],
  [["Encaminhamento", "quantos conhecidos por dono; um salto · vários; crédito meio a meio · outra divisão", "um salto, meio a meio, comissão livre na oferta (§12.30)"],
   ["Tamanho da pena", "uma cooperação por traição · proporcional a V", "uma cooperação (§12.31)"],
   ["Resposta a uma traição", "uma por traição · nenhuma, só o log", "uma por traição: olho por olho (§12.31)"],
   ["Voltar depois de queimar a reputação", "queimando outro lastro · trabalhando de graça · nunca", "resolvida na v2.9: trabalhando de graça; a traição fica no log (§8.3)"],
   ["Quanto trabalho de graça", "um número fixo por traição · cada pessoa decide, pelo log", "resolvida na v2.12: cada pessoa decide, e a quantidade aparece quando roda (§8.3)"],
   ["Boca a boca", "a que velocidade corre; quem só ouviu volta quando se convence · não volta", "um passo por bloco, 2 de cada 9 contatos; quem só ouviu volta (§12.36)"],
   ["Conferir a prova de uma acusação", "cada pessoa, se quiser · o cliente, sempre", "o cliente, sempre: abrir custa cerca de 5 sats, e nenhuma mentira passa (§12.37)"],
   ["Acusar sem assinar", "livre · só com uma credencial de queima", "livre, se o cliente confere a prova (§12.37)"],
   ["Executar as tarefas reais", "só o texto no nível 1 · à parte, com os programas livres", "à parte, conferindo a licença de cada arquivo: as de LaTeX já rodam; depois, os jogos (§12.38)"],
   ["Quem diz que a entrega está certa", "Mi, pela evidência do projeto · um hash da referência ou dos testes, que A compromete ao listar e abre na disputa", "Mi no treino, com a referência só no ambiente; o hash onde A já sabe a resposta (§12.38)"],
   ["Caso falso contra rival", "a DPT paga Mi · custo de identidade · só a validação", "só a validação no treino; a DPT pagar Mi antes de qualquer uso fora dele (§12.35)"],
   ["Custo de ser generalista", "grátis · erro de julgamento por classe", "aberta: falta modelar. Em LaTeX, com o mesmo modelo nos dois papéis, Mi recusou as 36 entregas erradas de propósito e aprovou os 6 erros do outro agente (§12.32)"],
   ["Tokens por decisão", "fixos no nível 1 · os que cada decisão gerou", "fixos, com a média medida (§12.33)"]])

P("Dataset de preferências (v2.15):")
T(["Decisão", "Opções", "Proposta"],
  [["Como o grau entra no treino", "só escolhe e filtra os pares · também vira a margem exigida na perda (ODPO)", "só escolhe e filtra, que é o que o DPOTrainer do TRL faz sem código novo; a margem medida vai gravada em cada par (§12.40)"],
   ["Até onde medir o valor de uma troca", "20 blocos · o episódio todo · mais", "20 blocos; com mais, o boca a boca pesa mais e o sorteio também (§12.40)"],
   ["Quem ouve que um moderador traiu", "o par ensina o que o mercado mediu · ensina a regra", "a regra: conferir a prova, e deixar de cooperar com quem traiu. Em 40 blocos o mercado faria mais trocas se todos ignorassem a notícia (§12.40)"]])

H("Fontes")
for u in ["https://bisq.wiki/arbitration/", "https://bisq.wiki/arbitrator/", "https://bisq.wiki/mediator/",
          "https://bisq.wiki/table-of-penalties/", "https://bisq.wiki/security-deposit/", "https://bisq.wiki/finding-your-arbitrator/",
          "https://bisq.wiki/burning-men/", "https://docs.bisq.network/dao-user-reference",
          "https://github.com/bisq-network/proposals/issues/411", "https://github.com/bisq-network/proposals/issues/222",
          "https://github.com/bisq-network/proposals/issues/335", "https://github.com/bisq-network/proposals/issues/292",
          "https://github.com/bisq-network/roles/issues/93",
          "https://github.com/bisq-network/bisq/blob/master/proto-grpc/src/main/proto/grpc_services.proto",
          "https://github.com/bisq-network/bisq/blob/master/proto/src/main/proto/grpc.proto",
          "https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/offer/bisq_v1/OfferPayload.java",
          "https://github.com/bisq-network/bisq/blob/master/docs/specifications/dispute/refund-direct-payout.md",
          "https://github.com/bisq-network/bisq/blob/master/docs/specifications/dispute/contract-dispute-agents.md",
          "https://github.com/bisq-network/bisq/blob/master/docs/specifications/dispute/mediation-payout-finality.md",
          "https://github.com/bisq-network/bisq/blob/master/docs/specifications/dispute/refund-claimant-authentication.md",
          "https://github.com/bisq-network/bisq/blob/master/docs/trade-limits.md",
          "https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/btc/wallet/Restrictions.java",
          "https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/offer/availability/DisputeAgentSelection.java",
          "https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/support/dispute/agent/DisputeAgentManager.java",
          "https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/offer/bisq_v1/CreateOfferService.java",
          "https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/offer/OpenOfferManager.java",
          "https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/offer/availability/tasks/ProcessOfferAvailabilityResponse.java",
          "https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/trade/protocol/bisq_v1/tasks/maker/MakerSetsLockTime.java",
          "https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/dao/governance/param/Param.java",
          "https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/support/dispute/refund/RefundManager.java",
          "https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/api/CoreDisputeAgentsService.java",
          "https://github.com/bisq-network/bisq/blob/master/desktop/src/main/java/bisq/desktop/main/overlays/windows/DisputeSummaryWindow.java",
          "https://github.com/bisq-network/bisq/blob/master/apitest/docs/api-beta-test-guide.md",
          "https://github.com/bisq-network/bisq/blob/master/apitest/docs/build-run.md",
          "https://github.com/bisq-network/bisq/blob/master/docs/dev-setup.md",
          "https://github.com/bisq-network/bisq/blob/master/docs/dao-setup.md",
          "https://github.com/bisq-network/bisq/blob/master/Makefile",
          "https://bisq.wiki/Bisq_2_Roles", "https://bisq-network.github.io/slate", "https://bisq.network/blog/trade-protocols/",
          "https://bisq.wiki/dispute-resolution-in-bisq-2/"]:
    out.append(f"- <{u}>")
out.append("\nNão verificado: como um protocolo de terceiros se registra nos papéis de mediador e árbitro em produção; se a Bisq aceita um agente de IA como detentor; "
           "a disputa e a compensação do MuSig da Bisq 2; o reembolso da DAO em regtest, de ponta a ponta; a vigência atual da remuneração da #222; "
           "se há provedor de mempool para a testnet. Os números do wiki (bond de 10.000 BSQ, limite de 0,5 BTC do árbitro) podem estar defasados em relação ao código de dez/2026. "
           "O processo de proposta de papel e o desenho multi-protocolo da Bisq 2 vêm de resultados de busca, não de páginas abertas. "
           "O servidor lists.bisq.network respondeu 503; as issues #292, #335 e #93 foram lidas pelo GitHub (a #93 só em parte). "
           "Do código li o serviço de agentes, o `grpc_services.proto`, o `grpc.proto` (ofertas, tomada e saldos), a seleção e o auto-aceite de agentes, a criação de oferta, "
           "o `OfferPayload` (oferta privada), a resposta do maker à tomada, a trava da DPT, as fases da DAO, "
           "o `RefundManager` (assinaturas), o `DisputeSummaryWindow` (trechos) e as specs de disputa citadas; os fatos desta tabela vêm de leitura, sem executar um nó da Bisq.")

text = "\n".join(out)
open(OUT_PATH, "w", encoding="utf-8").write(text + "\n")
print(text)
