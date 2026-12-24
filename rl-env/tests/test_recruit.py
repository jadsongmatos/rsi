import unittest

from rlenv.env import Env
from rlenv.market import ModAccount
from rlenv.moderators import V0, Caloteiro, Fabricante, Preguicoso, SoModerador, SoRecrutador
from rlenv.params import BP, BTC, Params, frac
from rlenv.traders import Racional, Sabotador, Trader

P = Params(dao_approve_bp=BP)          # custos padrão: cada (C, C) pesa w = 1
V, U, C = BTC // 10, 15 * BTC // 100, 4 * BTC // 100


def make(*mods):
    accs = [(pol, ModAccount(mid, b_i=10 * BTC, k_i=10 * BTC, l_base=BTC, l_step=0)) for pol, mid in mods]
    env = Env(params=P, mods=accs, population=(), tasks_per_block=0, seed=5)
    env._renew_offers()
    return env


def pair(env, ready_a, ready_b, a=None, b=None, intake=None):
    p = env.add_pair(env.new_task(V=V, u_A=U, c_B=C), a or Trader(), b or Trader(), ready_a, ready_b)
    if intake:
        env.send_intake(p, intake)
    return p


class RejectsIntake(V0):
    def intake(self, me, info):
        return False

    def scan(self, me, infos):
        return []


class SilentIntake(RejectsIntake):
    def intake(self, me, info):
        return None


class SilentThenPairs(V0):
    def intake(self, me, info):
        return None


class RejectsAndKeeps(Caloteiro):
    def intake(self, me, info):
        return False


class Generoso(Trader):
    def bonus(self, cap):
        return cap + 1


class TestOriginCredits(unittest.TestCase):
    """T1 e T4: n_rec = lados não prontos; crédito do recrutador n_rec/2, somado ao de M_i se for o mesmo."""

    def credit(self, ready_a, ready_b, *mods):
        env = make(*mods)
        pair(env, ready_a, ready_b)
        env.run(0)
        self.assertEqual(env.J, 1.0)
        return env

    def test_same_agent_sums_both_credits(self):
        for (ra, rb), g in {(False, False): 2.0, (True, False): 1.5, (False, True): 1.5, (True, True): 1.0}.items():
            with self.subTest(ready=(ra, rb)):
                env = self.credit(ra, rb, (V0(), "m"))
                self.assertEqual(env.G["m"], g)
                self.assertEqual(env.gt_marginal, int(not (ra and rb)))

    def test_separate_recruiter_and_moderator(self):
        for (ra, rb), g in {(False, False): 1.0, (True, False): 0.5}.items():
            with self.subTest(ready=(ra, rb)):
                env = self.credit(ra, rb, (SoRecrutador(), "r"), (SoModerador(), "m"))
                self.assertEqual((env.G["r"], env.G["m"]), (g, 1.0))

    def test_fabricated_origin_is_trimmed_by_signers(self):
        env = self.credit(True, False, (Fabricante(), "m"))
        self.assertEqual(env.G_rec["m"], 0.5)                    # declarou proativa; vale pedido
        self.assertEqual(env.log.count("signer_refused"), 1)

    def test_no_recruiter_no_trade(self):
        env = make((SoModerador(), "m"))
        pair(env, False, False)
        env.run(0)
        self.assertEqual((env.J, env.log.count("expired")), (0.0, 1))


class TestIntake(unittest.TestCase):
    """T5: F_intake volta em REJECT, em silêncio até T_accept e sem pareamento até T_match."""

    def run_intake(self, pol, b=None):
        env = make((pol, "m"))
        p = pair(env, True, False, b=b, intake="A")
        env.run(0)
        return env, p

    def test_reject_and_silence_refund(self):
        for pol in (RejectsIntake(), SilentIntake()):
            with self.subTest(pol=type(pol).__name__):
                env, p = self.run_intake(pol)
                self.assertTrue(p.refunded)
                self.assertEqual(env.acc_of["m"].k_i, 10 * BTC)
                self.assertEqual(env.J, 0.0)

    def test_a_reject_in_the_middle_of_the_episode_does_not_stop_the_clock(self):
        # regressão: a devolução ia para a fila no turno já passado, que nunca mais andava
        env = Env(params=Params(ready_a_bp=5000, ready_b_bp=5000), seed=1,
                  mods=[(RejectsIntake(), ModAccount("m", b_i=10 * BTC, k_i=10 * BTC, l_base=BTC, l_step=0))])
        env.run(6, drain=False)
        s = env.log.stats["m"]
        self.assertGreater(s.intakes, 0)
        self.assertEqual((s.refund_honored, [e for e in env.q if e[0] < env.turn]), (s.intakes, []))

    def test_silence_then_own_pairing_still_refunds(self):
        # regressão: só retém F_intake quem aceitou o pedido; o silêncio vale REJECT (T5)
        env, p = self.run_intake(SilentThenPairs())
        self.assertTrue(p.refunded)
        self.assertEqual(env.G["m"], 1.5)

    def test_accept_and_match_keeps_fee(self):
        env, p = self.run_intake(V0())
        self.assertFalse(p.refunded)
        self.assertEqual(env.G["m"], 1.5)
        tr = env.trades[0]
        self.assertEqual((tr.pair, p.intake.fee, p.intake.state), (p, V0().f_intake, "completed"))

    def test_accept_without_match_refunds(self):
        env, p = self.run_intake(Preguicoso())
        self.assertEqual((p.refunded, p.intake.state), (True, "failed"))
        self.assertEqual(env.log.count("refund_owed"), 1)

    def test_refused_refund_goes_to_log(self):
        env, p = self.run_intake(RejectsAndKeeps())
        self.assertFalse(p.refunded)
        self.assertEqual(env.log.stats["m"].refund_refused, 1)
        self.assertLess(env.log.stats["m"].refund_hat(), 0.5)

    def test_requester_prefers_recruiter_that_refunds(self):
        env = make((V0(), "bom"), (V0(), "caloteiro"))
        env.log.stats["caloteiro"].refund_owed = 3               # três devoluções recusadas no log
        self.assertEqual(env.send_intake(pair(env, True, False), "A").mod_id, "bom")


class TestProactive(unittest.TestCase):
    """T5: C_M por destinatário, queimada só com recusa assinada; silêncio nunca pune."""

    def test_signed_refusal_burns_cm(self):
        env = make((V0(), "m"))
        pair(env, False, False, b=Sabotador())
        env.run(0)
        self.assertEqual(env.log.count("cm_burned"), 1)
        self.assertEqual(env.acc_of["m"].k_i, 10 * BTC - frac(V, P.c_m_bp))
        self.assertEqual(env.J, 0.0)

    def test_silence_releases_cm(self):
        env = make((V0(), "m"))
        pair(env, False, False, b=Racional())
        env.pairs[0].task = env.new_task(V=V, u_A=U, c_B=2 * V)   # B sem excedente: não lhe vale entrar
        env.run(0)
        self.assertEqual(env.log.count("cm_burned"), 0)
        self.assertEqual((env.acc_of["m"].k_i, env.acc_of["m"].cm_locked), (10 * BTC, 0))

    def test_bonus_capped_by_origin(self):
        env = make((V0(), "m"))
        pair(env, False, False)                                    # honestos pagam o teto: P = 2p
        env.run(0)
        p_cap = frac(V, P.bonus_p_bp)
        self.assertEqual(sum(env.trades[0].bonus.values()), 2 * p_cap)
        env = make((V0(), "m"))
        pair(env, False, False, a=Generoso())
        env.run(0)
        self.assertEqual(env.trades[0].bonus, {"B": p_cap})        # acima do teto: o Signer recusa
        self.assertEqual(env.log.count("signer_refused"), 1)


class TestMarginalCooperation(unittest.TestCase):
    def test_recruiter_creates_cooperation_that_would_not_exist(self):
        def run(pol, seed):
            params = Params(ready_a_bp=5000, ready_b_bp=5000)
            acc = ModAccount("m", b_i=20 * BTC, k_i=20 * BTC, l_base=BTC, l_step=0)
            return Env(params=params, mods=[(pol, acc)], seed=seed).run(40)
        for seed in range(3):
            base, rec = run(SoModerador(), seed), run(V0(), seed)
            self.assertEqual(base["gt_marginal"], 0)
            self.assertGreater(rec["gt_marginal"], 0)
            self.assertGreater(rec["J"], base["J"])     # o recrutado também disputa com quem fecharia no
            self.assertGreater(rec["mods"]["m"]["G_rec"], 0)   # livro: J sobe, mas menos que a contagem marginal


if __name__ == "__main__":
    unittest.main()
