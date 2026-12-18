"""Mercado de moderadores (§8): ofertas, contas, cobertura e seleção (T10)."""
from dataclasses import dataclass, field

from .params import agg_cap, coverage, frac
from .signer import Refused, check_selection


@dataclass(frozen=True)
class Offer:
    """Oferta assinada no log (§8.1). A taxa é livre: f_i(τ,V) = fee_bp de V."""
    mod_id: str
    classes: frozenset
    v_min: int
    v_max: int
    fee_bp: int
    a_decl: int                 # A_i,τ declarada
    kind: str = "R"             # R: reembolso da DAO da Bisq; I: auto-segurado
    valid_until: int = 10**9    # altura de bloco
    services: frozenset = frozenset({"M", "Mi"})   # recrutar e parear (M), mediar e arbitrar (M_i)
    f_intake: int = 20_000      # F_intake cobrada no INTAKE, preço livre

    def fee(self, V):
        return frac(V, self.fee_bp)


@dataclass
class ModAccount:
    """Estado do moderador, mantido pelo ambiente; o agente só age por mensagens ao Signer (§10.5)."""
    mod_id: str
    b_i: int                    # lastro queimado na entrada (custo afundado)
    k_i: int                    # carteira de reembolso: recebe f_i e reembolsos, paga D(V,d)
    l_base: int                 # L_i,τ inicial: novos entrantes começam pequenos
    l_step: int                 # quanto cada (C, C) moderado em τ soma a L_i,τ
    coop: dict = field(default_factory=dict)
    open_due: int = 0           # Σ_abertas D
    offer: Offer | None = None
    bankrupt: bool = False
    registry: set = field(default_factory=set)   # recibos pagos (condição 10)
    cm_locked: int = 0                            # C_M travada em propostas abertas

    def l_i(self, tau):
        return self.l_base + self.l_step * self.coop.get(tau, 0)

    def eff_cov(self, p, tau):
        return coverage(self.offer.a_decl, self.b_i, self.k_i, self.l_i(tau), p.theta_bp, p.eta_bp)

    def agg(self, p):
        return agg_cap(self.b_i, self.k_i, p.theta_bp, p.eta_bp)

    def active(self, height):
        return not self.bankrupt and self.offer is not None and height <= self.offer.valid_until


def eligible(p, accounts, tau, V, height):
    """Moderadores que passam nas condições 1, 2 e 5 da seleção, como o Signer as confere no log."""
    out = []
    for acc in accounts:
        if not acc.active(height) or "Mi" not in acc.offer.services:
            continue
        try:
            check_selection(acc.offer, tau, V, p.d_bp, acc.eff_cov(p, tau), acc.open_due,
                            acc.agg(p), acc.offer.fee(V))
        except Refused:
            continue
        out.append(acc)
    return out
