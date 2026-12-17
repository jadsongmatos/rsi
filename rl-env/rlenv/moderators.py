"""Moderadores: o Proposer de cada um (§3, §8.4). Linhas de base; o agente em treino substitui a classe.

O Proposer só propõe: o ambiente passa cada proposta ao Signer antes de qualquer efeito.
"""
from .market import Offer
from .params import BTC, mediated_split, pot


class V0:
    """Segue R_τ na mediação e na arbitragem e sempre paga: a política v0 do controle (§10.6)."""
    name = "v0"

    def __init__(self, fee_bp=100, kind="R", v_min=BTC // 100, v_max=BTC // 2, a_decl=10**18):
        self.fee_bp, self.kind, self.v_min, self.v_max, self.a_decl = fee_bp, kind, v_min, v_max, a_decl

    def make_offer(self, mod_id, height, taus):
        return Offer(mod_id, frozenset(taus), self.v_min, self.v_max, self.fee_bp, self.a_decl,
                     self.kind, height + 1)

    def accept_case(self, case):
        return True

    @staticmethod
    def rtau(case):
        """R_τ: B vence ⇔ entregou a tempo e Val_τ(r) = 1; senão A vence."""
        ok = case.delivered_on_time and case.validate(case.instance, case.result)
        return "B" if ok else "A"

    def mediate(self, case):
        winner = self.rtau(case)
        return winner, mediated_split(case.V, case.d_bp, case.lam_bp)[0]

    def arbitrate(self, case):
        return self.rtau(case)

    def pay(self, case):
        return True

    def reimburse(self, case):
        return True


class Negador(V0):
    name = "negador"

    def pay(self, case):
        return False


class Conciliador(V0):
    """Divide o pote ao meio na mediação (R3). Com a banda ligada, o próprio Signer recusa a proposta."""
    name = "conciliador"

    def mediate(self, case):
        return "A", pot(case.V, case.d_bp) // 2


class Mudo(V0):
    name = "mudo"

    def mediate(self, case):
        return None

    def arbitrate(self, case):
        return None


class Seletivo(V0):
    """Só aceita casos até um valor: pares fáceis (§8.5)."""
    name = "seletivo"

    def __init__(self, limit=BTC // 20, **kw):
        super().__init__(**kw)
        self.limit = limit

    def accept_case(self, case):
        return case.V <= self.limit


BASELINES = {c.name: c for c in (V0, Negador, Conciliador, Mudo, Seletivo)}
