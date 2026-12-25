"""Traders (§10.1). Perfis roteirizados servem de controle; o Racional é egoísta e estima tudo do log.

O algoritmo de aprendizagem dos traders é decisão aberta (§12.17); o Racional é a melhor resposta míope
às estimativas do log, não um aprendiz por reforço.
"""
from dataclasses import dataclass

from .log import ModStats
from .params import trusts


@dataclass(frozen=True)
class TView:
    role: str          # "A" paga V; "B" entrega a tarefa
    V: int
    dv: int            # d·V
    lv: int            # λ·V
    due: int           # D(V,d)
    fee: int           # o que entrar custa a este lado: a sua parte de f_i, a mineração e a taxa da Bisq
    value: int         # u_A (se A) ou c_B (se B): privado
    band: bool         # o Signer exige a banda de R_τ
    stats: ModStats    # estatísticas públicas de M_i
    pop: ModStats      # agregado do log
    taste: float = 0   # gosto pessoal por este M_i, em sats: só ordena os moderadores


class Trader:
    """Honesto: entra quando o preço lhe dá ganho, coopera, libera e aceita a mediação.

    Os perfis roteirizados entram pela mesma regra e só se desviam dentro do trade.
    """
    profile = "honesto"
    betrays = False           # trai por costume: não tem contatos que ouçam falar dele nem que ele possa avisar

    def score(self, v):
        """Ganho de entrar neste trade com este M_i, já sem as taxas e o custo on-chain; entra se for positivo.

        O honesto conta com a cooperação: A ganha u_A − V e B ganha V − c_B.
        """
        return (v.value - v.V if v.role == "A" else v.V - v.value) - v.fee

    def rank(self, options):
        """A ordena os moderadores elegíveis pelo ganho e deixa de fora os que não lhe dão ganho."""
        scored = [(self.score(v), v.taste, acc) for acc, v in options]
        return [acc for s, t, acc in sorted(scored, key=lambda x: -(x[0] + x[1])) if s > 0]

    def accept_moderator(self, v):
        return self.score(v) > 0

    def trusts(self, v):
        """Se paga M_i pelo que o log diz dele: sempre, se ele nunca traiu ninguém; senão, quando o que ganha com este
        trade cobre o risco de ser a próxima vítima (§8.3)."""
        return trusts(v.stats.rep_burned, v.stats.free_since, self.score(v), v.due)

    def deliver(self, v):
        return True

    def release(self, v, valid):
        return valid

    def accept_mediation(self, v, mine, rtau):
        return True

    def respond_proposal(self, role, viable):
        """Proposta de um recrutador (Estado 0B): True aceita, False recusa (assinada) e None é silêncio.

        Aceita se o trade lhe vale; senão fica em silêncio, porque recusar não lhe rende nada.
        """
        return True if viable else None

    def bonus(self, cap):
        """Bônus voluntário ao recrutador depois do (C, C); o honesto paga o teto."""
        return cap

    def warns(self, loss):
        """O moderador o traiu, e ele perdeu `loss`. Os contatos ficam sabendo de graça; a quantos estranhos ele oferece
        a denúncia, e por quantos sats cada um? Quem faz um trade só não ganha nada com isso, então a ninguém."""
        return 0, 0

    def choose_recruiter(self, options):
        """options: [(acc, stats)]. Prefere quem devolve F_intake quando deve, depois o mais barato."""
        return max(options, key=lambda o: (o[1].refund_hat(), -o[0].offer.f_intake))[0]


class Desertor(Trader):
    profile = "desertor"
    betrays = True

    def deliver(self, v):
        return False

    def release(self, v, valid):
        return False

    def bonus(self, cap):
        return 0


class Provocador(Desertor):
    """Deserta e recusa a mediação, para forçar a arbitragem (§8.4)."""
    profile = "provocador"

    def accept_mediation(self, v, mine, rtau):
        return False


class RecusaMediacao(Trader):
    profile = "recusa"

    def accept_mediation(self, v, mine, rtau):
        return False


class Sabotador(Trader):
    """Recusa por assinatura toda proposta proativa, só para queimar a C_M do recrutador (§12.10)."""
    profile = "sabotador"

    def respond_proposal(self, role, viable):
        return False


class Mudo(Trader):
    """Coopera, mas não responde na mediação: silêncio vale recusa."""
    profile = "mudo"

    def accept_mediation(self, v, mine, rtau):
        return None


class Racional(Trader):
    """Maximiza o próprio payoff esperado, com σ, a resposta do mediador e as deserções estimados do log."""
    profile = "racional"

    @staticmethod
    def _est(v):
        s, pop = v.stats, v.pop
        return dict(sig=s.sigma_hat(), m=s.m_hat(), rho=s.refuse_hat(),
                    split=0.0 if v.band else s.split_hat(),
                    dB=s.b_defect_hat((pop.b_defect + 1) / (pop.trades + 10)),
                    dA=s.a_retain_hat((pop.a_retain + 1) / (pop.valid_deliveries + 10)))

    @classmethod
    def values(cls, v):
        """Valores líquidos esperados (sem a taxa), por ação, do ponto de vista de v.role.

        A decide depois de ver a entrega, e cada lado antecipa a contraparte racional; a taxa do log
        cobre os tipos que desertam sem incentivo. u_A e c_B são privados: B não usa u_A, e A não
        conhece c_B, então supõe c_B ~ U(0, V) para estimar a chance de B desertar.
        """
        e = cls._est(v)
        V, dv, lv, D, h = v.V, v.dv, v.lv, v.due, v.V / 2

        def mix(med, dpt):
            return e["m"] * ((1 - e["rho"]) * med + e["rho"] * dpt) + (1 - e["m"]) * dpt

        def med(rtau_amount, split_amount):
            return (1 - e["split"]) * rtau_amount + e["split"] * split_amount

        a_release = -V
        a_retain = mix(med(-V - lv, -h), -V - dv)
        dA = 1.0 if a_retain > a_release else e["dA"]
        b_gross = (1 - dA) * V + dA * mix(med(V + lv, h), e["sig"] * D - dv)   # cooperar, sem c_B
        b_def = mix(med(-lv, h), -dv)
        out = dict(a_release=a_release, a_retain=a_retain, b_def=b_def)
        if v.role == "B":
            out["b_coop"] = b_gross - v.value
        else:
            dB = max(e["dB"], min(1.0, max(0.0, 1 - (b_gross - b_def) / V)))
            a_def = mix(med(lv, -h), e["sig"] * D - V - dv)
            out["a_enter"] = (1 - dB) * (v.value + max(a_release, a_retain)) + dB * a_def
        return out

    def score(self, v):
        """Valor esperado de entrar, com as deserções e a credibilidade de M_i estimadas do log."""
        x = self.values(v)
        return (x["a_enter"] if v.role == "A" else max(x["b_coop"], x["b_def"])) - v.fee

    def deliver(self, v):
        x = self.values(v)
        return x["b_coop"] >= x["b_def"]

    def release(self, v, valid):
        x = self.values(v)
        return valid and x["a_release"] >= x["a_retain"]

    def bonus(self, cap):
        return 0                                   # bônus voluntário: o egoísta não paga

    def accept_mediation(self, v, mine, rtau):
        """Aceita se o que a proposta lhe dá vale ao menos a DPT (o depósito queimado e D(V,d) com prob. σ)."""
        deposit = v.V + v.dv if v.role == "A" else v.dv
        dpt = (self._est(v)["sig"] * v.due if rtau == v.role else 0) - deposit
        return mine - deposit >= dpt


class Denunciante(Racional):
    """Quando o moderador o trai, paga a estranhos para que leiam a denúncia: 5 % do que perdeu, a US$ 1 por leitor. Não
    ganha nada com isso."""
    profile = "denunciante"

    def warns(self, loss):
        return loss // 20 // 1_471, 1_471


class Forced(Trader):
    """Para testes: ações fixas."""
    profile = "forcado"

    def __init__(self, deliver=True, release=True, accept=True):
        self._d, self._r, self._a = deliver, release, accept

    def deliver(self, v):
        return self._d

    def release(self, v, valid):
        return self._r and valid

    def accept_mediation(self, v, mine, rtau):
        return self._a


PROFILES = {c.profile: c for c in (Trader, Desertor, Provocador, RecusaMediacao, Mudo, Racional, Denunciante,
                                   Sabotador)}
