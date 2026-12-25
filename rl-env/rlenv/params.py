"""Parâmetros e fórmulas da spec (§2), em inteiros: satoshis e pontos-base (bp; 10.000 bp = 100 %)."""
from dataclasses import dataclass

BTC = 100_000_000
BP = 10_000

# Proposta #411 da Bisq (T2b): depósito d -> comp(d), ambos em bp de V; vale a linha mais alta <= d.
COMP_TABLE = ((1750, 150), (2000, 300), (2500, 400), (3000, 600),
              (3500, 800), (4000, 1000), (4500, 1200), (5000, 1400))
D_MIN_BP, D_MAX_BP = 1750, 5000
LOSER_FLOOR_BP = 500  # convenção da Bisq: o penalizado fica com >= 5 % de V (Estado 4)


def frac(v, bp):
    """bp de v, arredondado para baixo."""
    return v * bp // BP


def comp_bp(d_bp):
    if not D_MIN_BP <= d_bp <= D_MAX_BP:
        raise ValueError(f"d fora de 17,5–50 %: {d_bp} bp")
    return max(c for d, c in COMP_TABLE if d <= d_bp)


def due(v, d_bp):
    """D(V,d) = V·(1 + d + comp(d)): o que M_i paga ao vencedor depois da DPT."""
    return v + frac(v, d_bp) + frac(v, comp_bp(d_bp))


def pot(v, d_bp):
    """Escrow da Bisq: A trava V + dV e B trava dV."""
    return v + 2 * frac(v, d_bp)


def lam_band(d_bp, loser_floor=True):
    """Banda da penalidade da mediação: comp(d) <= λ <= d (ou d − 5 % com a convenção da Bisq)."""
    hi = d_bp - (LOSER_FLOOR_BP if loser_floor else 0)
    return comp_bp(d_bp), hi


def mediated_split(v, d_bp, lam_bp):
    """Proposta por R_τ: o vencedor recebe V + dV + λV e o desertor fica com o resto (dV − λV)."""
    win = v + frac(v, d_bp) + frac(v, lam_bp)
    return win, pot(v, d_bp) - win


def coverage(a_decl, b_i, k_i, l_i, theta_bp, eta_bp):
    """A_eff,i = min(A_i,τ, θ·B_i, η·K_i, L_i,τ) (§8.3)."""
    return min(a_decl, frac(b_i, theta_bp), frac(max(k_i, 0), eta_bp), l_i)


def agg_cap(b_i, k_i, theta_bp, eta_bp):
    """Teto agregado: A_agg,i <= min(θ·B_i, η·K_i) (§8.3)."""
    return min(frac(b_i, theta_bp), frac(max(k_i, 0), eta_bp))


def trusts(betrayals, free, gain, loss):
    """Se alguém volta a pagar quem já traiu (§8.3, T19c). Cada traição no log pesa como uma prova de má-fé, e cada
    cooperação que ele fez de graça desde a última, como uma de boa-fé, a partir de uma de cada: a mesma conta de σ̂.
    Paga se o ganho esperado do trade cobre a perda esperada. Quantas de graça bastam depende de quem escolhe."""
    return not betrayals or (free + 1) * gain >= (betrayals + 1) * loss


def weight(c_r, c_ref):
    """w(c) = min(c/c_ref, 1), como fração exata em bp."""
    return min(BP, c_r * BP // c_ref)


@dataclass(frozen=True)
class Params:
    """Padrões do ambiente (§10.3); a calibração é decisão aberta (§12.15)."""
    t_b: int = 8                   # turnos por bloco
    lock_blocks: int = 5           # trava da DPT em regtest
    dao_cycle_blocks: int = 13     # ciclo da DAO em regtest
    conf_blocks: int = 1           # Δ_conf
    t_round: int = 12              # prazo de entrega de B, em turnos desde o depósito confirmado
    t_rel: int = 20                # prazo de liberação de A
    sla_mediator: int = 4
    sla_parties: int = 8
    sla_arbitrator: int = 20
    t_accept: int = 4              # resposta de M ao INTAKE (silêncio vale REJECT)
    t_match: int = 16              # pareamento depois do ACCEPT, senão F_intake volta
    t_prop: int = 8                # resposta à proposta proativa
    patience_blocks: int = 3       # quanto um par não pronto espera um recrutador e B fica no livro
    deadline_blocks: tuple = (3, 7)   # prazo de cada tarefa, em blocos depois da emissão (sorteado)
    ready_a_bp: int = BP           # chance de A já ter pedido ou oferta aberta (pronto)
    ready_b_bp: int = BP
    intake_bp: int = 5000          # chance de o lado pronto de um par meio pronto pedir a um M
    bonus_p_bp: int = 50           # p: teto do bônus por lado recrutado (P = 2p na proativa)
    c_m_bp: int = 20               # C_M por destinatário, em bp de V
    c_m_cap_bp: int = 1000         # C_M travada no total <= esta fração da carteira de M
    d_bp: int = 2000
    lam_bp: int = 1000             # λ padrão da classe; a oferta de cada M_i pode publicar outro na banda
    loser_floor: bool = True
    band_enforced: bool = True     # Signer das partes só aceita proposta na banda (desligar = controle R3)
    v_teto: int = BTC // 2         # TradeLimits.MAX_TRADE_AMOUNT; configurável só em regtest [Fork]
    v_piso: int = 300_000          # abaixo de 0,003 BTC a Bisq troca d·V e os 5 % de quem perde por mínimos fixos
    theta_bp: int = 8000
    eta_bp: int = 5000
    mining_fee: int = 5_000        # por transação, a preço-sombra
    maker_fee_bp: int = 25         # taxas de negociação da Bisq, em BTC: de A, que lista,
    taker_fee_bp: int = 25         # e de B, que toma
    maker_txs: int = 1             # transações que cada lado paga por trade
    taker_txs: int = 1
    op_cost: int = 0               # nó do moderador, em sats por bloco
    decision_tokens: int = 0       # tokens que cada decisão do moderador gera
    token_price: int = 0           # sats por milhão de tokens gerados, com a leitura do contexto embutida
    friends: int = 9               # contatos que cada pessoa tem em média no começo; 0 desliga o boca a boca
    relay_bp: int = 2_222          # quem ouve avisa esta parte dos contatos no bloco seguinte: 2 de cada 9
    check_bp: int = 4_100          # chance de quem lê uma acusação abrir a prova,
    trust_bp: int = 9_200          # e a de acreditar num contato sem abrir,
    stranger_bp: int = 7_000       # ou num estranho que pagou para ser lido
    ear: tuple = (262, 82_720)     # o que cada um cobra para ler um estranho, em sats: log-uniforme entre os dois
    forgive: bool = True           # quem só ouviu falar volta quando o trabalho de graça o convence
    community: int = 1000          # de quantas pessoas saem os traders do mercado
    fake_work: bool = False        # trabalho de graça entre traders próprios também convence (sem prova de identidade)
    c_ref: int = 10_000            # satura w: com o padrão, cada trade pesa 1 (contagem)
    dao: bool = False              # DAO da Bisq (e BSQ) no laço: só com ela existe o tipo R
    dao_approve_bp: int = 9500
    dao_detect_fake_bp: int = 5000
    bsq_price_bp: int = BP         # preço do BSQ modelado: 10.000 = sem risco de câmbio
    trader_budget: int = BTC       # carteira de cada agente do livro, se wallet_x não a sorteia
    wallet_x: tuple | None = None  # carteira desigual: S vezes um fator log-uniforme nesta faixa
    taste_bp: int = 50             # dispersão do gosto dos traders por M_i, em bp de V (demanda logit)
    spread_max_bp: int = 1000      # banda de preço do livro: S·(1 ± 10 %), como o simulador P2P
    price_step_bp: int = 100       # grade de preços das ofertas e contrapropostas
    known_mods: int = 0            # quantos moderadores cada agente conhece; 0: o mercado inteiro
    forwarding: bool = True        # M_i pode encaminhar a tarefa que não pode moderar (desligar = controle)

    @property
    def t_lock(self):
        return self.lock_blocks * self.t_b

    @property
    def delta_conf(self):
        return self.conf_blocks * self.t_b

    def onchain(self, role, V):
        """O que o lado gasta fora do escrow para abrir um trade: mineração e taxa de negociação."""
        if role == "A":
            return self.maker_txs * self.mining_fee + frac(V, self.maker_fee_bp)
        return self.taker_txs * self.mining_fee + frac(V, self.taker_fee_bp)

    def __post_init__(self):
        lo, hi = lam_band(self.d_bp, self.loser_floor)
        if not lo <= self.lam_bp <= hi:
            raise ValueError(f"λ fora da banda [{lo}, {hi}] bp")
        if not 0 < self.t_round < self.t_rel:
            raise ValueError("exige 0 < T_round < T_rel")
        if self.t_rel + self.sla_mediator + self.sla_parties > self.t_lock - self.delta_conf:
            raise ValueError("a mediação não cabe antes de T_lock − Δ_conf")
        if not (0 < self.theta_bp < BP and 0 < self.eta_bp < BP):
            raise ValueError("θ e η precisam estar em (0, 1)")
        if not 1 <= self.deadline_blocks[0] <= self.deadline_blocks[1]:
            raise ValueError("exige 1 <= prazo mínimo <= prazo máximo")
        if not (0 < self.price_step_bp and 0 <= self.spread_max_bp < BP):
            raise ValueError("exige passo de preço > 0 e banda em [0, 100 %)")
        if min(self.mining_fee, self.maker_fee_bp, self.taker_fee_bp, self.op_cost, self.taste_bp,
               self.decision_tokens, self.token_price, self.known_mods, self.friends) < 0:
            raise ValueError("custos, gosto, moderadores conhecidos e amigos não são negativos")
        if self.friends >= self.community:
            raise ValueError("exige menos amigos do que pessoas na comunidade")
        if not all(0 <= bp <= BP for bp in (self.relay_bp, self.check_bp, self.trust_bp, self.stranger_bp)):
            raise ValueError("repasse, conferência e confiança ficam entre 0 e 100 %")
        if not 0 < self.ear[0] <= self.ear[1]:
            raise ValueError("ear vai do menor ao maior preço, os dois acima de zero")
        if self.wallet_x and not 0 < self.wallet_x[0] <= self.wallet_x[1]:
            raise ValueError("exige 0 < menor carteira <= maior carteira")
