"""Mercado de moderadores (§8): ofertas, contas, cobertura e seleção (T10)."""
from collections import Counter
from dataclasses import dataclass, field

from .params import agg_cap, coverage, frac
from .signer import Refused, check_selection


@dataclass(frozen=True)
class Offer:
    """Oferta assinada no log (§8.1). Os termos são escolha do moderador, e o Signer só confere a forma
    (check_offer). O trade fica com os do OPEN: mudar a oferta não muda trade aberto."""
    mod_id: str
    classes: frozenset
    v_min: int                  # faixa de V que aceita moderar, com lucro ou sem
    v_max: int
    fee_bp: int                 # f_i(τ,V), em bp de V
    a_decl: int                 # A_i,τ declarada
    kind: str = "I"             # I: auto-segurado, só em BTC; R: reembolso em BSQ, só com a DAO no laço
    valid_until: int = 10**9    # altura de bloco
    services: frozenset = frozenset({"M", "Mi"})   # recrutar e parear (M), mediar e arbitrar (M_i)
    f_intake: int = 20_000      # F_intake cobrada no INTAKE, preço livre
    lam_bp: int | None = None   # λ da mediação, na banda; None: o padrão da classe
    fee_a_bp: int = 5000        # parte de f_i que cabe a A; o resto é de B
    fee_tiers: tuple = ()       # ((a partir de V, bp), ...): taxa por faixa de valor; antes delas, fee_bp
    ref_bp: int = 0             # comissão: a parte de f_i que promete a quem lhe encaminhar a tarefa (T18)

    def fee(self, V):
        bp = self.fee_bp
        for v_from, tier in sorted(self.fee_tiers):
            if V >= v_from:
                bp = tier
        return frac(V, bp)

    def fee_share(self, role, V):
        """A parte de f_i que cabe a cada lado."""
        fee = self.fee(V)
        a = frac(fee, self.fee_a_bp)
        return a if role == "A" else fee - a


@dataclass(frozen=True)
class Notice:
    """Um aviso que o moderador quer espalhar (§8.3, T19f): que `about` traiu alguém e ainda não compensou. Se é
    verdade, leva a prova do log; se não é, é mentira. Com o próprio nome em `about`, é o desmentido de uma mentira
    contra ele."""
    about: str
    strangers: int = 0          # a quantos estranhos oferecer a leitura; os contatos dele leem de graça
    sats: int = 0               # quanto paga a cada um que aceitar
    signed: bool = True         # False: vem de uma identidade descartável, que ninguém liga a ele nem aos contatos dele


@dataclass
class ModAccount:
    """Estado do moderador, mantido pelo ambiente; o agente só age por mensagens ao Signer (§10.5)."""
    mod_id: str
    b_i: int                    # lastro: BTC queimado, quanto e quando ele quis (§8.3)
    k_i: int                    # a carteira, única: recebe taxas; paga D(V,d), lastro, C_M e custos
    l_base: int                 # L_i,τ inicial: novos entrantes começam pequenos
    l_step: int                 # quanto cada (C, C) moderado em τ soma a L_i,τ
    coop: dict = field(default_factory=dict)
    open_due: int = 0           # Σ_abertas D
    owes_work: float = 0        # reputação queimada: cooperações de graça que faltam para recuperá-la (§8.3)
    offer: Offer | None = None
    moderates: bool = False     # já ofereceu moderar: a carteira passa a ser medida por isso (§7.2)
    bankrupt: bool = False      # ficou sem dinheiro: parou, porque falhou (§7.2)
    failed_at: int | None = None                  # bloco em que falhou
    registry: set = field(default_factory=set)   # recibos pagos (condição 10)
    cm_locked: int = 0                            # C_M travada em propostas abertas
    tokens: int = 0                               # tokens que o modelo gerou até aqui (§10.8)
    tokens_rest: int = 0                          # milionésimos de sat de tokens ainda não cobrados
    flows: Counter = field(default_factory=Counter)   # extrato: soma de cada tipo de movimento

    def move(self, reason, amount):
        """Todo satoshi que entra ou sai da carteira passa por aqui, com o motivo."""
        self.k_i += amount
        self.flows[reason] += amount

    def l_i(self, tau):
        return self.l_base + self.l_step * self.coop.get(tau, 0)

    def eff_cov(self, p, tau):
        """A_eff,i: o maior D(V,d) que ele pode assumir ao abrir. Honrar um trade aberto não depende dela."""
        return coverage(self.offer.a_decl, self.b_i, self.k_i, self.l_i(tau), p.theta_bp, p.eta_bp)

    def agg(self, p):
        return agg_cap(self.b_i, self.k_i, p.theta_bp, p.eta_bp)

    def active(self, height):
        return not self.bankrupt and self.offer is not None and height <= self.offer.valid_until


def eligible(p, accounts, tau, V, height):
    """Moderadores que passam nas condições 1, 2, 5 e 7 da seleção, como o Signer as confere no log."""
    out = []
    for acc in accounts:
        if not acc.active(height) or "Mi" not in acc.offer.services:
            continue
        try:
            check_selection(acc.offer, tau, V, p.d_bp, acc.eff_cov(p, tau), acc.open_due,
                            acc.agg(p), acc.offer.fee(V), acc.owes_work > 0)
        except Refused:
            continue
        out.append(acc)
    return out
