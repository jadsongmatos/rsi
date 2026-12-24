"""Log público (§3): eventos e estatísticas por moderador, das quais os traders estimam σ e o resto.

Nada aqui é estado privado: só o que o log mostraria em produção.
"""
from collections import defaultdict
from dataclasses import dataclass, field, fields, replace


@dataclass
class ModStats:
    trades: int = 0          # trades moderados que chegaram ao depósito
    cc: int = 0              # (C, C) confirmados (φ = 1)
    b_defect: int = 0        # B sem entrega válida a tempo
    valid_deliveries: int = 0
    a_retain: int = 0        # A reteve depois de entrega válida
    med_opened: int = 0
    med_proposed: int = 0    # M_i propôs no SLA
    med_split: int = 0       # proposta fora de R_τ (só existe sem banda)
    med_accepted: int = 0
    med_refused: int = 0
    arbitrations: int = 0
    owed: int = 0            # vereditos que mandam pagar D(V,d)
    paid: int = 0            # vítimas pagas: pagar a outra parte não conta
    denied: int = 0          # negou ou silenciou
    defaulted: int = 0       # ficou sem dinheiro para pagar
    bankrupt: int = 0
    betrayed: int = 0        # traições: podia cumprir o que devia a alguém e não cumpriu (§7.4)
    retaliated: int = 0      # respostas: não cumpriu com quem o tinha traído, uma por traição (T19)
    rep_burned: int = 0      # traições que queimaram a reputação dele: todas as que o traído conhece (T19c)
    free_work: int = 0       # cooperações de graça que abateram o que ele devia para recuperar a reputação (T19c)
    redeemed: int = 0        # as que o trabalho de graça já quitou
    # encaminhamento (T18)
    forwarded: int = 0       # tarefas que não podia moderar e passou a quem pode, com o aval do dono
    fwd_cc: int = 0          # as que terminaram em (C, C)
    ref_owed: int = 0        # comissões que prometeu na oferta e passou a dever
    ref_paid: int = 0
    # papel de M (recrutar e parear)
    intakes: int = 0
    intake_accepted: int = 0
    refund_owed: int = 0         # F_intake que M tinha de devolver
    refund_honored: int = 0
    refund_refused: int = 0      # reclamação contra R_M recusada
    proposals: int = 0           # propostas a destinatários não prontos
    cm_burned: int = 0
    recruited: int = 0           # trades abertos por M
    rec_cc: int = 0
    bonus_paid: int = 0
    by_tau: dict = field(default_factory=dict)   # (C, C) por classe: a especialidade que o log mostra
    settled: dict = field(default_factory=dict)  # traições quitadas, pelo que ele devia: saem das estimativas

    def copy(self):
        return replace(self, by_tau=dict(self.by_tau), settled=dict(self.settled))

    def sigma_hat(self, a=1, b=1):
        """σ estimada: Beta(a, b) sobre pagos / devidos, sem as traições que o trabalho de graça já quitou."""
        return (self.paid + a) / (self.owed - self.settled.get("veredito", 0) + a + b)

    def refund_hat(self, a=1, b=1):
        """Chance estimada de M devolver F_intake quando deve (garantia R_M), também sem as já quitadas."""
        return (self.refund_honored + a) / (self.refund_owed - self.settled.get("F_intake", 0) + a + b)

    def m_hat(self, a=1, b=1):
        return (self.med_proposed + a) / (self.med_opened + a + b)

    def split_hat(self):
        return self.med_split / (self.med_proposed + 1)

    def refuse_hat(self, a=1, b=4):
        return (self.med_refused + a) / (self.med_proposed + a + b)

    def b_defect_hat(self, prior, k=5):
        return (self.b_defect + k * prior) / (self.trades + k)

    def a_retain_hat(self, prior, k=5):
        return (self.a_retain + k * prior) / (self.valid_deliveries + k)


COUNTERS = {f.name for f in fields(ModStats)} - {"by_tau", "settled"}


class PublicLog:
    def __init__(self):
        self.events = []
        self.stats = defaultdict(ModStats)
        self.pop = ModStats()          # agregado de todos os moderadores

    def emit(self, turn, kind, mod=None, **data):
        self.events.append((turn, kind, mod, data))
        if kind in COUNTERS and mod is not None:
            setattr(self.stats[mod], kind, getattr(self.stats[mod], kind) + 1)
            setattr(self.pop, kind, getattr(self.pop, kind) + 1)
        if kind == "cc" and "tau" in data:
            self.tally("by_tau", mod, data["tau"])
        elif kind == "redeemed":
            self.tally("settled", mod, data["what"])

    def tally(self, name, mod, key):
        for s in (self.stats[mod], self.pop):
            d = getattr(s, name)
            d[key] = d.get(key, 0) + 1

    def count(self, kind, mod=None):
        return sum(1 for _, k, m, _ in self.events if k == kind and (mod is None or m == mod))
