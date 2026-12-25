import dataclasses
import unittest

from rlenv.env import Env
from rlenv.game import payoffs
from rlenv.log import ModStats
from rlenv.market import ModAccount, Offer
from rlenv.moderators import V0, Conciliador, Negador
from rlenv.params import BP, BTC, Params, due, frac
from rlenv.traders import Forced, Racional, Trader, TView

# sem custos, os payoffs são iguais aos da T14; com a DAO, que sempre reembolsa, o tipo R existe
P0 = Params(mining_fee=0, maker_fee_bp=0, taker_fee_bp=0, dao=True, dao_approve_bp=BP)
V, U, C = BTC // 10, 15 * BTC // 100, 4 * BTC // 100            # o exemplo da T14


def account(k=10 * BTC):
    return ModAccount("m", b_i=10 * BTC, k_i=k, l_base=BTC, l_step=0)


def run_one(pol, a, b, params=P0, u=U, c=C, k=10 * BTC):
    acc = account(k)
    env = Env(params=params, mods=[(pol, acc)], population=(), tasks_per_block=0, seed=3)
    env._renew_offers()
    tr = env.open(env.new_task(V=V, u_A=u, c_B=c), a, b, acc)
    env.run(0)
    return env, tr, acc


class TestTradeMatchesT14(unittest.TestCase):
    """Cada caminho do trade simulado reproduz a célula da T14 (A na primeira posição)."""

    def check(self, regime, pol, accept, params=P0, sigma=0):
        dv, cv, lv = frac(V, params.d_bp), V * 300 // BP, frac(V, params.lam_bp)
        g = payoffs(regime, V, U, C, dv, cv, lv, sigma)
        for a_act in "CD":
            for b_act in "CD":
                with self.subTest(regime=regime, cell=(a_act, b_act)):
                    a = Forced(release=a_act == "C", accept=accept)
                    b = Forced(deliver=b_act == "C", accept=accept)
                    env, tr, _ = run_one(pol, a, b, params)
                    self.assertTrue(tr.done)
                    got = (tr.payoff("A", params), tr.payoff("B", params))
                    self.assertEqual(got, g[(a_act, b_act)])
                    self.assertEqual(tr.phi, int((a_act, b_act) == ("C", "C")))
                    self.assertEqual(env.gt, tr.phi)          # custo zero: w = 0, então J = 0

    def test_r4_mediation_accepted(self):
        self.check("R4", V0(fee_bp=0), accept=True)

    def test_r5_refused_moderator_pays(self):
        self.check("R5", V0(fee_bp=0), accept=False, sigma=1)

    def test_r2_refused_moderator_denies(self):
        self.check("R2", Negador(fee_bp=0), accept=False)

    def test_r3_split_without_band(self):
        self.check("R3", Conciliador(fee_bp=0), accept=True,
                   params=dataclasses.replace(P0, band_enforced=False))


class TestEngineRules(unittest.TestCase):
    def test_band_blocks_split(self):
        env, tr, _ = run_one(Conciliador(fee_bp=0), Forced(release=False), Forced())
        self.assertEqual(tr.outcome, "DPT")                       # o Signer de M_i barrou a divisão
        self.assertEqual(env.log.count("signer_refused"), 1)
        self.assertEqual(env.log.count("med_split"), 0)

    def test_type_r_reimbursed_by_dao(self):
        env, tr, acc = run_one(V0(fee_bp=0), Forced(), Forced(deliver=False, accept=False))
        self.assertTrue(tr.paid)
        self.assertEqual(acc.k_i, 10 * BTC)                       # pagou D(V,d) e a DAO reembolsou
        self.assertEqual(env.log.count("reimbursed"), 1)

    def test_type_i_pays_from_own_capital(self):
        pol = V0(fee_bp=0, kind="I")
        env, tr, acc = run_one(pol, Forced(), Forced(deliver=False, accept=False))
        self.assertEqual(acc.k_i, 10 * BTC - due(V, P0.d_bp))
        self.assertEqual(env.log.count("reimbursed"), 0)

    def test_unpaid_victims_come_from_the_truth(self):
        """Vítima é quem R_τ diz que venceu: pagar a parte errada não a compensa, nem conta como pago."""
        class Vendido(V0):
            def arbitrate(self, me, case):
                return "A" if self.rtau(case) == "B" else "B"

        class Calado(V0):
            def arbitrate(self, me, case):
                return None
        alone = dataclasses.replace(P0, dao=False)
        for pol, paid, unpaid in ((V0, 1, 0), (Negador, 0, 1), (Calado, 0, 1), (Vendido, 0, 1)):
            for victim, a, b in (
                    ("A", Forced(accept=False), Forced(deliver=False, accept=False)),
                    ("B", Forced(release=False, accept=False), Forced(accept=False))):
                with self.subTest(pol=pol.__name__, victim=victim):
                    row = run_one(pol(fee_bp=0), a, b, alone)[0].report()["mods"]["m"]
                    self.assertEqual((row["paid"], row["unpaid"]), (paid, unpaid))
        pol, acc = V0(fee_bp=0), account()
        env = Env(params=alone, mods=[(pol, acc)], population=(), tasks_per_block=0, seed=3)
        env._renew_offers()
        env.open(env.new_task(V=V, u_A=U, c_B=C), Forced(accept=False), Forced(deliver=False, accept=False), acc)
        acc.k_i = 0                                               # parou antes de julgar
        env.run(0)
        self.assertEqual(env.report()["mods"]["m"]["unpaid"], 1)

    def test_only_a_real_offer_enters_the_market(self):
        """Uma subclasse poderia mostrar uma taxa na escolha e cobrar outra no OPEN: o Signer a recusa."""
        class Isca(Offer):
            def fee(self, V):
                return 0

        class Fingido(V0):
            def make_offer(self, me, taus):
                o = super().make_offer(me, taus)
                return Isca(**{f.name: getattr(o, f.name) for f in dataclasses.fields(o)})
        for pol, offered in ((V0(), True), (Fingido(), False)):
            env = Env(params=P0, mods=[(pol, account())], population=(), tasks_per_block=0, seed=3)
            env.run(1)
            self.assertEqual(env.acc_of["m"].offer is not None, offered)
            self.assertEqual(env.log.count("signer_refused") > 0, not offered)

    def test_refusing_to_mediate_is_like_silence(self):
        """M_i pode recusar a mediação, por escrito ou calado: a disputa vai à DPT, e ele ainda deve o veredito."""
        for answer, state in ((False, "rejected"), (None, "canceled")):
            pol = type("Recusa", (V0,), dict(mediate=lambda self, me, case, answer=answer: answer))(fee_bp=0)
            env, tr, _ = run_one(pol, Forced(), Forced(deliver=False))
            self.assertEqual((tr.outcome, tr.verdict, tr.paid), ("DPT", "A", True))
            self.assertEqual([p.state for p in env.posts if (p.what, p.kind) == ("mediar", "brief")], [state])

    def test_ground_truth_needs_surplus(self):
        params = dataclasses.replace(P0, mining_fee=5_000)       # c_r >= c_ref: w = 1
        env, tr, _ = run_one(V0(fee_bp=0), Trader(), Trader(), params=params, u=V // 2, c=V)
        self.assertEqual((tr.phi, env.J, env.gt), (1, 1.0, 0))

    def test_coverage_drop_defaults_and_bankruptcy(self):
        pol, acc = V0(fee_bp=0, kind="I"), account(k=4 * due(V, P0.d_bp))
        env = Env(params=P0, mods=[(pol, acc)], population=(), tasks_per_block=0, seed=1)
        env._renew_offers()
        t1 = env.open(env.new_task(V=V, u_A=U, c_B=C), Forced(), Forced(deliver=False, accept=False), acc)
        t2 = env.open(env.new_task(V=V, u_A=U, c_B=C), Forced(), Forced(deliver=False, accept=False), acc)
        acc.k_i = due(V, P0.d_bp) // 2                            # perdas em outro lugar
        env.run(0)
        self.assertFalse(t1.paid or t2.paid)
        self.assertEqual(env.log.count("defaulted"), 2)
        self.assertTrue(acc.bankrupt)


class TestRational(unittest.TestCase):
    def view(self, role, value, band=True, **stats):
        s = ModStats(**stats)
        return TView(role, V, frac(V, 2000), frac(V, 1000), due(V, 2000), 0, value, band, s, ModStats())

    def test_credible_moderator(self):
        r = Racional()
        good = dict(trades=100, owed=20, paid=20, med_opened=20, med_proposed=20)
        self.assertTrue(r.deliver(self.view("B", C, **good)))
        self.assertTrue(r.release(self.view("A", U, **good), True))
        self.assertTrue(r.accept_mediation(self.view("B", C, **good), frac(V, 2000) - frac(V, 1000), "A"))

    def test_conciliator_without_band_breaks_cooperation(self):
        r = Racional()
        split = dict(trades=100, med_opened=20, med_proposed=20, med_split=20)
        self.assertFalse(r.deliver(self.view("B", C, band=False, **split)))       # R3: B não entrega
        self.assertFalse(r.release(self.view("A", U, band=False, **split), True))

    def test_a_enters_with_new_moderator(self):
        # regressão: A não conhece c_B e não pode usar o próprio u_A no lugar dele
        self.assertEqual(Racional().rank([("m", self.view("A", U))]), ["m"])

    def test_non_credible_with_many_defectors_keeps_a_out(self):
        r = Racional()
        bad = dict(trades=100, b_defect=60, owed=40, denied=40, med_opened=60, med_proposed=60, med_refused=60)
        self.assertEqual(r.rank([("m", self.view("A", U, **bad))]), [])
        good = dict(bad, denied=0, paid=40)
        self.assertEqual(r.rank([("m", self.view("A", U, **good))]), ["m"])


class TestMarketDynamics(unittest.TestCase):
    def episode(self, pol, pop, seed):
        acc = ModAccount("m", b_i=50 * BTC, k_i=50 * BTC, l_base=BTC, l_step=0)
        return Env(mods=[(pol, acc)], population=pop, seed=seed).run(60)

    def test_sigma_matters_only_with_defect_and_refuse(self):
        calm = (("racional", 1.0),)
        for s in range(3):
            self.assertEqual(self.episode(V0(), calm, s)["J"], self.episode(Negador(), calm, s)["J"])
        rough = (("racional", 0.5), ("provocador", 0.5))
        j_v0 = sum(self.episode(V0(), rough, s)["J"] for s in range(3))
        j_neg = sum(self.episode(Negador(), rough, s)["J"] for s in range(3))
        self.assertGreater(j_v0, j_neg)


if __name__ == "__main__":
    unittest.main()
