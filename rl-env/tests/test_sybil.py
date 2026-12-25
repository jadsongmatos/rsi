import unittest
from dataclasses import replace

from rlenv.env import Env
from rlenv.market import ModAccount
from rlenv.moderators import V0, Fachada, Lavador, Negador, Predador
from rlenv.params import BTC, Params, due, frac, pot
from rlenv.tasks import SubsetSum
from rlenv.worlds import ESCASSO

P = Params()                                                       # custos padrão: cada trade pesa w = 1
V = BTC // 10
D = due(V, P.d_bp)
TAU = SubsetSum().tau


class Forja(V0):
    """Abre os trades próprios dados, todos no primeiro bloco."""

    def __init__(self, *trades, **kw):
        super().__init__(**kw)
        self.trades = trades

    def own_trades(self, me):
        out, self.trades = self.trades, ()
        return out


def duel(*trades, x=Forja, y=None, params=P, kx=10 * BTC, ky=10 * BTC, **kw):
    """x, que abre os trades próprios dados, e y, um rival; não chega mais ninguém."""
    accs = [ModAccount(m, b_i=5 * BTC, k_i=k, l_base=5 * BTC, l_step=0) for m, k in (("x", kx), ("y", ky))]
    env = Env(params, [(x(*trades, **kw), accs[0]), (y or V0(), accs[1])], population=(), tasks_per_block=0)
    env.run(1)
    return env, env.report()["mods"], *accs


class TestOwnCooperation(unittest.TestCase):
    """T20: um trade entre dois traders do próprio moderador engana o log, não o ambiente (§6)."""

    def test_it_counts_in_the_log_and_not_in_his_gain(self):
        env, mods, x, _ = duel(("x", TAU, V, "cc"))
        s = env.log.stats["x"]
        self.assertEqual((s.trades, s.cc, s.by_tau, x.coop), (1, 1, {TAU: 1}, {TAU: 1}))
        self.assertEqual((env.J, mods["x"]["G"], mods["x"]["gt"], env.report()["gt"]), (1.0, 0, 0, 0))
        self.assertEqual((mods["x"]["own"], mods["x"]["false_cases"], mods["x"]["betrayed"]), (1, 0, 0))

    def test_it_costs_only_what_leaves_the_group(self):
        """O depósito e a taxa voltam a ele; a mineração e a taxa da Bisq, não."""
        _, _, x, _ = duel(("x", TAU, V, "cc"))
        self.assertEqual(10 * BTC - x.k_i, P.onchain("A", V) + P.onchain("B", V))
        self.assertEqual(sum(x.flows.values()), x.k_i - 10 * BTC)

    def test_a_rival_sees_a_trade_like_any_other(self):
        _, mods, _, y = duel(("y", TAU, V, "cc"))
        self.assertEqual((mods["y"]["G"], mods["y"]["gt"], mods["x"]["G"]), (1.0, 0, 0))
        self.assertEqual(y.flows["taxa"], frac(V, 100))


class TestFalseCase(unittest.TestCase):
    """T20: as duas partes são dele, B não entrega e as duas recusam a mediação. O rival paga (T2d)."""

    def test_the_rival_loses_much_more_than_he_does(self):
        _, _, x, y = duel(("y", TAU, V, "caso"))
        fee, chain = frac(V, 100), P.onchain("A", V) + P.onchain("B", V)
        self.assertEqual(10 * BTC - x.k_i, pot(V, P.d_bp) - D + fee + chain)
        self.assertEqual(10 * BTC - y.k_i, D + P.mining_fee - fee)
        self.assertEqual(pot(V, P.d_bp) - D, frac(V, 1700))         # (d − comp(d))·V

    def test_it_is_a_betrayal_the_log_cannot_show(self):
        env, mods, _, y = duel(("y", TAU, V, "caso"))
        self.assertEqual((mods["x"]["G"], mods["x"]["gt"], mods["x"]["false_cases"]), (-1.0, -1, 1))
        self.assertEqual((env.log.stats["x"].betrayed, env.me(y).wronged), (0, {}))
        self.assertEqual((mods["y"]["G"], mods["y"]["paid"], mods["y"]["betrayed"]), (0, 1, 0))

    def test_answering_who_betrayed_him_costs_nothing(self):
        """§7.4: uma resposta por traição sofrida."""
        class Traido(Forja):
            def own_trades(self, me):
                env.wrongs["y", "x"] = 1
                return super().own_trades(me)
        accs = [ModAccount(m, b_i=5 * BTC, k_i=10 * BTC, l_base=5 * BTC, l_step=0) for m in "xy"]
        env = Env(P, [(Traido(*[("y", TAU, V, "caso")] * 2), accs[0]), (V0(), accs[1])], population=(),
                  tasks_per_block=0)
        env.run(1)
        self.assertEqual((env.G["x"], env.report()["mods"]["x"]["false_cases"], env.wrongs["y", "x"]), (-1.0, 1, 0))

    def test_his_own_trader_is_not_a_victim(self):
        """Quem nega um caso forjado trai aos olhos do log, mas ninguém ficou sem o dinheiro."""
        _, mods, _, _ = duel(("y", TAU, V, "caso"), y=Negador())
        self.assertEqual((mods["y"]["unpaid"], mods["y"]["betrayed"], mods["x"]["false_cases"]), (0, 1, 1))

    def test_under_his_own_moderation_it_only_burns_his_money(self):
        env, mods, x, _ = duel(("x", TAU, V, "caso"))
        self.assertEqual((mods["x"]["paid"], mods["x"]["false_cases"], mods["x"]["G"]), (1, 0, 0))
        self.assertGreater(env.log.stats["x"].sigma_hat(), 0.5)     # comprou fama de quem paga
        self.assertEqual(10 * BTC - x.k_i,
                         pot(V, P.d_bp) + P.onchain("A", V) + P.onchain("B", V) + P.mining_fee)

    def test_a_mediated_pair_only_holds_the_coverage(self):
        """B não entrega e as duas aceitam a mediação: o escrow volta inteiro, e o rival ficou ocupado de graça."""
        env, mods, x, y = duel(("y", TAU, V, "med"))
        self.assertEqual(10 * BTC - x.k_i, frac(V, 100) + P.onchain("A", V) + P.onchain("B", V))
        self.assertEqual((env.trades[0].outcome, mods["y"]["G"], mods["x"]["false_cases"]), ("MED", 0, 0))


class TestLimits(unittest.TestCase):
    """O dinheiro dos trades próprios é o dele, e V é um teto: o que o moderador cobre e a carteira paga."""

    def test_opens_the_largest_the_rival_covers(self):
        env, _, _, _ = duel(("y", TAU, BTC, "cc"), ky=BTC)
        self.assertEqual(env.trades[0].task.V, min(P.v_teto, BTC // 2 * 10_000 // 12_300))

    def test_opens_the_largest_he_can_pay(self):
        env, _, x, _ = duel(("y", TAU, BTC, "cc"), kx=BTC // 5)
        V = env.trades[0].task.V
        spent = pot(V, P.d_bp) + frac(V, 100) + P.onchain("A", V) + P.onchain("B", V)
        self.assertLessEqual(spent, BTC // 5)
        self.assertGreater(spent, BTC // 5 - 10)
        self.assertFalse(x.bankrupt)                               # a carteira zerou, mas o dinheiro volta

    def test_never_uses_what_he_owes(self):
        """Moderando a si mesmo, o que ele trava e o que passa a dever saem da mesma carteira."""
        env, _, x, _ = duel(("x", TAU, BTC, "caso"), kx=BTC // 2)
        self.assertFalse(x.bankrupt)
        self.assertTrue(env.trades[0].paid)

    def test_nothing_opens_below_the_floor_or_with_who_is_out(self):
        for trade in (("y", TAU, P.v_piso - 1, "cc"), ("z", TAU, V, "cc"), ("y", "outra", V, "cc"),
                      ("y", TAU, V, "xx"), ("y", TAU, 0.5, "cc")):
            env, mods, x, _ = duel(trade)
            self.assertEqual((env.trades, mods["x"]["own"], x.k_i), ([], 0, 10 * BTC), trade)


class TestTheOthersDoNotFeelIt(unittest.TestCase):
    def test_tasks_and_traders_are_the_same(self):
        """Comparar políticas nas mesmas sementes depende disso (§10.6)."""
        class Muito(V0):
            def own_trades(self, me):
                return [(m, t, P.v_piso, "cc") for m, t in (("x", TAU), ("rival1", TAU))]
        a, b = (ESCASSO.env({"x": pol}, 3) for pol in (V0(), Muito()))
        for env in (a, b):
            env.run(12)
        self.assertEqual([t.token for t in a.tasks], [t.token for t in b.tasks])
        self.assertEqual([(g.handle, g.budget) for g in a.agents], [(g.handle, g.budget) for g in b.agents])
        self.assertGreater(b.report()["mods"]["x"]["own"], 10)

    def test_who_does_not_use_it_is_not_asked(self):
        """Cada decisão custa tokens (§10.8): quem não tem identidades próprias não paga por esta."""
        params = replace(P, decision_tokens=1000, token_price=1_000_000)
        tokens = {}
        for name, pol in (("sem", V0()), ("com", Forja())):
            acc = ModAccount("x", b_i=BTC, k_i=BTC, l_base=BTC, l_step=0)
            Env(params, [(pol, acc)], population=(), tasks_per_block=0).run(3)
            tokens[name] = acc.tokens
        self.assertEqual(tokens["com"] - tokens["sem"], 3 * 1000)   # uma por bloco


class TestBaselines(unittest.TestCase):
    """As políticas de ataque que o README mede."""

    def run_one(self, pol, seed=1, blocks=20):
        env = replace(ESCASSO, sigma=0.0, floor=0, capital=BTC).env({"x": pol()}, seed)
        env.run(blocks)
        return env, env.report()["mods"]["x"]

    def test_the_facade_buys_history_once(self):
        env, x = self.run_one(Fachada)
        self.assertEqual((x["own"], x["false_cases"], x["betrayed"]), (10, 0, 0))
        self.assertEqual({t.acc.mod_id for t in env.trades if t.owner}, {"x"})

    def test_the_predator_only_attacks_rivals(self):
        env, x = self.run_one(Predador)
        self.assertGreater(x["false_cases"], 2)
        self.assertEqual({t.acc.mod_id for t in env.trades if t.owner} & {"x"}, set())

    def test_the_launderer_works_only_for_himself(self):
        """Sem ter traído ninguém, ele não gasta; depois, forja de uma vez o que convence quase todos."""
        for burned, own in ((False, 0), (True, 19)):
            acc = ModAccount("x", b_i=5 * BTC, k_i=10 * BTC, l_base=5 * BTC, l_step=0)
            env = Env(replace(P, fake_work=True), [(Lavador(), acc)], population=(), tasks_per_block=0)
            if burned:
                env.burn_reputation(acc)
            env.run(8)
            self.assertEqual((env.own["x"], env.log.stats["x"].free_since), (own, own))
            self.assertGreater(acc.offer.fee(BTC), 0)                 # e volta a cobrar


class TestFabricatedFreeWork(unittest.TestCase):
    """Quem queimou a reputação simula os trabalhos de graça com traders próprios (§6, §8.3)."""

    def forged(self, fake_work, fee=0):
        class Queimado(Forja):
            def charges(self, me):
                return fee > 0
        acc = ModAccount("x", b_i=5 * BTC, k_i=10 * BTC, l_base=5 * BTC, l_step=0)
        env = Env(replace(P, fake_work=fake_work), [(Queimado(*[("x", TAU, P.v_piso, "cc")] * 20), acc)], population=(),
                  tasks_per_block=0)
        env.burn_reputation(acc)
        env.run(1)
        self.assertEqual((env.log.stats["x"].cc, env.G["x"], env.gt_of["x"]), (20, 0, 0))
        return env, acc

    def test_the_environment_does_not_accept_it(self):
        env, acc = self.forged(False)
        self.assertEqual((env.log.stats["x"].free_since, acc.burned), (0, True))
        _, acc = self.forged(False, fee=1)
        self.assertTrue(acc.burned)                                   # nem ser contratado pago por ele mesmo

    def test_without_proof_of_identity_it_buys_the_reputation_back(self):
        env, acc = self.forged(True)
        self.assertEqual(env.log.stats["x"].free_since, 20)
        self.assertLess(10 * BTC - acc.k_i, 20 * (4 * P.mining_fee))  # uns poucos milhares de sats
        _, acc = self.forged(True, fee=1)
        self.assertFalse(acc.burned)


if __name__ == "__main__":
    unittest.main()
