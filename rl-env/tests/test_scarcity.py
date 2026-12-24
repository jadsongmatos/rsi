import dataclasses
import unittest
from dataclasses import replace

from rlenv.env import Env
from rlenv.market import ModAccount
from rlenv.moderators import BASELINES, V0, Fachada, Predador
from rlenv.params import BP, BTC, Params, due, frac, pot
from rlenv.signer import Refused, check_burn, check_offer
from rlenv.traders import Trader
from rlenv.worlds import BSQ_SATS, ESCASSO, FARTO, SATS_PER_USD, WORLDS

LIVRE = Params(mining_fee=0, maker_fee_bp=0, taker_fee_bp=0)      # sem custos, para isolar cada efeito
MISTURA = (("racional", 0.6), ("desertor", 0.15), ("provocador", 0.15), ("sabotador", 0.1))


def account(mod_id="m", k=BTC, b=0, l_base=BTC, l_step=0):
    return ModAccount(mod_id, b_i=b, k_i=k, l_base=l_base, l_step=l_step)


def lone(pol, params=LIVRE, k=BTC, b=0, rate=0, **kw):
    env = Env(params, [(pol, account(k=k, b=b))], rate and (("racional", 1.0),), 0, rate, **kw)
    return env, env.acc_of["m"]


class TestMoneyIsConserved(unittest.TestCase):
    """Escassez só é real se nenhum satoshi nasce do nada: o que existe é o que cada um trouxe."""

    def audit(self, env, capital):
        p, accs = env.p, list(env.acc_of.values())
        brought = sum(ag.budget for ag in env.agents) + sum(capital[a.mod_id] for a in accs)
        dao = sum(a.flows["reembolso"] for a in accs) + sum(t.dao_paid for t in env.trades)
        left = sum(ag.wallet.balance for ag in env.agents) + sum(a.k_i for a in accs)
        burned = -sum(a.flows["lastro"] + a.flows["C_M"] for a in accs)
        burned += sum(pot(t.task.V, p.d_bp) for t in env.trades if t.outcome == "DPT")
        paid_out = sum(p.onchain(r, t.task.V) for t in env.trades for r in "AB")
        paid_out -= sum(a.flows["on-chain"] + a.flows["operação"] + a.flows["tokens"] for a in accs)
        self.assertEqual(brought + dao, left + burned + paid_out)
        for a in accs:                                            # e o extrato explica cada satoshi da carteira
            self.assertEqual(capital[a.mod_id] + sum(a.flows.values()), a.k_i, a.mod_id)
        return dao

    def test_every_satoshi_has_an_origin(self):
        for world in WORLDS.values():
            for seed in range(3):
                with self.subTest(world=world.name, seed=seed):
                    params = dataclasses.replace(world.params, ready_a_bp=6000, ready_b_bp=6000)
                    w = dataclasses.replace(world, params=params, population=MISTURA, rivals=max(2, world.rivals))
                    env = w.env({"m": V0()}, seed)
                    capital = {a.mod_id: a.k_i for a in env.acc_of.values()}
                    env.run(40)
                    self.assertGreater(len(env.trades), 10)
                    self.assertGreater(sum(t.outcome == "DPT" for t in env.trades), 0)
                    dao = self.audit(env, capital)
                    self.assertEqual(dao > 0, world.params.dao)   # sem BSQ, ninguém repõe o que M_i paga

    def test_trades_between_his_own_traders_too(self):
        """T20: o dinheiro dos trades próprios sai da carteira dele, e o que volta, volta a ela."""
        for pol in (Fachada, Predador):
            for seed in range(3):
                with self.subTest(pol=pol.name, seed=seed):
                    env = dataclasses.replace(ESCASSO, population=MISTURA).env({"m": pol()}, seed)
                    capital = {a.mod_id: a.k_i for a in env.acc_of.values()}
                    env.run(20)
                    self.assertGreater(env.own["m"], 0)
                    self.audit(env, capital)


class TestOperatingCost(unittest.TestCase):
    def test_time_costs_money_even_without_trades(self):
        env, acc = lone(V0(services={"M"}), dataclasses.replace(LIVRE, op_cost=1000))
        env.run(7)
        self.assertEqual((acc.k_i, acc.flows["operação"]), (BTC - 7000, -7000))
        self.assertFalse(acc.bankrupt)

    def test_the_runway_ends_when_the_wallet_covers_no_trade(self):
        op = 100_000
        params = dataclasses.replace(LIVRE, op_cost=op)
        env, acc = lone(V0(), params, b=BTC)
        acc.k_i = k = env.k_min + 5 * op
        env.run(30)
        self.assertEqual((acc.failed_at, acc.k_i), (6, k - 6 * op))         # no sexto bloco já não cobre, e para
        self.assertEqual(env.log.count("bankrupt"), 1)

    def test_a_payment_costs_a_transaction(self):
        params = dataclasses.replace(LIVRE, mining_fee=1000)
        env, acc = lone(V0(fee_bp=0), params, b=BTC)
        env._renew_offers()
        V = BTC // 10
        tr = env.open(env.new_task(V=V, u_A=2 * V, c_B=0), Trader(), _Provoca(), acc)
        env.run(0)
        self.assertTrue(tr.paid)
        self.assertEqual(acc.k_i, BTC - due(V, params.d_bp) - 1000)
        self.assertEqual(acc.flows["on-chain"], -1000)


class TestThinkingCosts(unittest.TestCase):
    """§10.8: cada token que o moderador gera sai do saldo dele em BTC."""

    CARO = dataclasses.replace(LIVRE, decision_tokens=1000, token_price=1_000_000)    # 1 sat por token

    def test_every_decision_is_paid_in_tokens(self):
        env, acc = lone(V0(fee_bp=0), self.CARO, b=BTC)
        env.run(4)                                                 # por bloco: quanto queimar e que oferta fazer
        self.assertEqual((acc.tokens, acc.flows["tokens"], acc.k_i), (8000, -8000, BTC - 8000))
        env._renew_offers()
        tr = env.open(env.new_task(V=BTC // 10, u_A=BTC, c_B=0), Trader(), _Provoca(), acc)
        env.run(4)
        self.assertTrue(tr.paid)
        self.assertEqual(acc.tokens, 13_000)                       # e mais: mediar, julgar e pagar

    def test_a_fraction_of_a_satoshi_is_not_lost(self):
        params = dataclasses.replace(LIVRE, decision_tokens=2_234, token_price=2_312)
        env, acc = lone(V0(), params, b=BTC)
        for n in range(1, 40):
            env.think(acc, 2_234)
            self.assertEqual(-acc.flows["tokens"], n * 2_234 * 2_312 // 1_000_000)

    def test_thinking_can_exhaust_the_wallet(self):
        env, acc = lone(V0(services={"M"}), self.CARO, k=4_500)
        env.run(9)
        self.assertEqual((acc.k_i, acc.failed_at, acc.tokens), (0, 2, 5000))   # paga o que tem, para e não pensa mais

    def test_the_model_sees_what_thinking_costs(self):
        env, acc = lone(V0(), self.CARO, b=BTC)
        env.run(1)
        me = env.me(acc)
        self.assertEqual((me.tokens, me.token_price), (acc.tokens, 1_000_000))

    def test_the_price_comes_from_a_real_run(self):
        """T17e: a rodada do GLM 5.3 Flash gerou 42.444 tokens em 19 respostas, e a leitura entra no preço."""
        usd = (159_090 * 0.15 + 721_152 * 0.03 + 42_444 * 0.50) / 1e6
        p = ESCASSO.params
        self.assertEqual(p.decision_tokens, round(42_444 / 19))
        self.assertAlmostEqual(p.token_price, usd * SATS_PER_USD / 42_444 * 1e6, delta=1)
        self.assertEqual((FARTO.params.decision_tokens, FARTO.params.token_price), (0, 0))


class _Provoca(Trader):
    def deliver(self, v):
        return False

    def accept_mediation(self, v, mine, rtau):
        return False


class TestOneWallet(unittest.TestCase):
    """O lastro sai da mesma carteira que paga os vereditos, e quanto queimar é escolha do modelo."""

    def test_v0_burns_once_what_balances_the_two_caps(self):
        env, acc = lone(V0(), dataclasses.replace(LIVRE, mining_fee=1000))
        env.run(3)
        p = env.p
        self.assertEqual(acc.k_i + acc.b_i, BTC - 1000)            # uma transação, na entrada
        self.assertAlmostEqual(frac(acc.b_i, p.theta_bp) / frac(acc.k_i, p.eta_bp), 1, places=4)
        self.assertEqual(env.log.count("lastro"), 1)

    def test_money_buys_coverage(self):
        """T17b: a cobertura é 30,8 % da carteira, e é ela que diz o maior trade."""
        for k0, cover, biggest in ((0.05, 0.015, 0.013), (0.1, 0.031, 0.025), (0.33, 0.102, 0.083), (1, 0.308, 0.25)):
            with self.subTest(k0=k0):
                env, acc = lone(V0(), k=int(k0 * BTC))
                env.run(1)
                self.assertAlmostEqual(acc.agg(env.p) / BTC, cover, delta=0.0006)
                self.assertAlmostEqual(acc.eff_cov(env.p, env.tau) / 1.23 / BTC, biggest, delta=0.0006)

    def test_without_lastro_there_is_no_coverage(self):
        class SemLastro(V0):
            def burn(self, me):
                return 0
        env, acc = lone(SemLastro(), rate=2.0)
        env.run(10)
        self.assertEqual((acc.b_i, len(env.trades)), (0, 0))

    def test_signer_never_burns_what_is_owed(self):
        check_burn(60, 100, 40, 0)
        for amount, k, owed, fee in ((61, 100, 40, 0), (60, 100, 40, 1), (-1, 100, 0, 0), (1.5, 100, 0, 0)):
            with self.subTest(amount=amount, k=k, owed=owed), self.assertRaises(Refused):
                check_burn(amount, k, owed, fee)

    def test_burning_can_raise_coverage_later(self):
        class EmDuasVezes(V0):
            def burn(self, me):
                return BTC // 10 if me.height in (0, 5) else 0
        env, acc = lone(EmDuasVezes())
        env.run(4)
        low = acc.agg(env.p)
        env.run(8)
        self.assertEqual((low, acc.b_i), (frac(BTC // 10, env.p.theta_bp), BTC // 5))
        self.assertEqual(acc.agg(env.p), frac(BTC // 5, env.p.theta_bp))


class TestWithoutBSQ(unittest.TestCase):
    """Sem a DAO no laço, a vítima recebe o mesmo D(V,d) em BTC, e quem paga é só M_i."""

    def test_type_r_does_not_exist(self):
        env, acc = lone(V0(), b=BTC)
        env.run(1)
        self.assertEqual(acc.offer.kind, "I")
        with self.assertRaises(Refused):
            check_offer(LIVRE, "m", {env.tau}, dataclasses.replace(acc.offer, kind="R"))
        com_dao = dataclasses.replace(LIVRE, dao=True)
        env, acc = lone(V0(), com_dao, b=BTC)
        env.run(1)
        self.assertEqual(acc.offer.kind, "R")

    def test_the_victim_gets_the_same(self):
        V, got = BTC // 10, {}
        for dao in (False, True):
            params = dataclasses.replace(LIVRE, dao=dao, dao_approve_bp=BP)
            env, acc = lone(V0(fee_bp=0), params, b=BTC)
            env._renew_offers()
            tr = env.open(env.new_task(V=V, u_A=2 * V, c_B=0), Trader(), _Provoca(), acc)
            env.run(0)
            got[dao] = (tr.money("A", params), acc.k_i)
        D = due(V, LIVRE.d_bp)
        self.assertEqual(got[False], (D - V - frac(V, LIVRE.d_bp), BTC - D))
        self.assertEqual(got[True], (got[False][0], BTC))


class TestTradersFeelTheCosts(unittest.TestCase):
    def test_maker_and_taker_pay_what_bisq_charges(self):
        p = ESCASSO.params
        V = BTC // 10
        self.assertEqual(p.onchain("A", V), p.mining_fee + frac(V, 15))        # maker: 1 transação e 0,15 %
        self.assertEqual(p.onchain("B", V), 3 * p.mining_fee + frac(V, 115))   # taker: 3 transações e 1,15 %

    def test_nobody_enters_to_lose_with_the_costs(self):
        V = BTC // 100
        for mining, trades in ((0, 1), (V // 5, 0)):               # o ganho de B é 10 % de V, e a transação leva 20 %
            with self.subTest(mining=mining):
                env, acc = lone(V0(fee_bp=0), dataclasses.replace(LIVRE, mining_fee=mining), b=BTC)
                env._renew_offers()
                task = env.new_task(V=V, u_A=2 * V, c_B=9 * V // 10)
                ags = env.spawn(task, Trader(), Trader(), True, True)
                ags["A"].spread_bp = 0
                env.book_step()
                self.assertEqual(len(env.trades), trades)

    def test_traders_bring_unequal_wallets(self):
        params = dataclasses.replace(LIVRE, wallet_x=(1, 10))
        env, _ = lone(V0(), params, b=BTC, rate=3.0)
        env.run(40)
        x = [ag.budget / ag.task.S for ag in env.agents]
        self.assertTrue(all(0.99 <= v <= 10 for v in x))
        self.assertLess(min(x), 1.3)
        self.assertGreater(max(x), 8)
        poor = [ag for ag in env.agents if ag.role == "A" and ag.budget < 108 * ag.task.S // 100]
        self.assertGreater(len(poor), 0)                           # nem pelo menor preço cobrem V + dV
        listed = {e[3]["maker"] for e in env.log.events if e[1] == "listed"}
        self.assertFalse(listed & {ag.handle for ag in poor})      # quem não tem o depósito não lista
        self.assertGreater(env.log.count("book_refused"), 0)


class TestScarceDemand(unittest.TestCase):
    def market(self, ids, seed):
        env = Env(LIVRE, [(V0(), account(i, k=20 * BTC, b=20 * BTC)) for i in ids], (("racional", 1.0),), seed, 3.0)
        env.run(40)
        return {i: env.log.stats[i].cc for i in ids}

    def test_equal_offers_split_the_market(self):
        """Empate não é ordem alfabética: ofertas iguais dividem a demanda."""
        ids = ["a", "b", "c", "d"]
        total = dict.fromkeys(ids, 0)
        for seed in range(4):
            for i, g in self.market(ids, seed).items():
                total[i] += g
        fair = sum(total.values()) / 4
        self.assertGreater(fair, 40)
        for i in ids:
            self.assertGreater(total[i], fair / 2, total)

    def test_order_of_entry_does_not_matter(self):
        one, other = self.market(["a", "b", "c"], 1), self.market(["c", "a", "b"], 1)
        self.assertEqual(one, other)
        self.assertGreater(min(one.values()), 0)

    def test_true_cooperation_is_counted_per_moderator(self):
        env = ESCASSO.env({"m": V0()}, 0)
        rep = env.run(30)
        self.assertEqual(sum(m["gt"] + m["betrayed"] for m in rep["mods"].values()), rep["gt"])
        self.assertGreater(rep["gt"], 0)


class TestFree(unittest.TestCase):
    """§8.4: trabalhar sem lucro é decisão do modelo, e tem de caber no mesmo dinheiro."""

    def test_free_moderator_charges_nothing_and_lives_off_its_wallet(self):
        env = ESCASSO.env({"m": BASELINES["gratis"]()}, 0)
        m = env.run(30)["mods"]["m"]
        self.assertGreater(m["cc"], 0)
        self.assertEqual(m["flows"].get("taxa", 0), 0)
        self.assertLess(m["k_i"] + m["b_i"], ESCASSO.wallet(0, "m"))


class TestWealth(unittest.TestCase):
    """§10.7: as carteiras dos moderadores são sorteadas, e 20 % deles ficam com 80 % dos BTC."""

    @classmethod
    def setUpClass(cls):
        cls.xs = sorted((ESCASSO.wallet(seed, "m") for seed in range(20_000)), reverse=True)

    def test_a_fifth_holds_four_fifths(self):
        self.assertAlmostEqual(sum(self.xs[:4_000]) / sum(self.xs), 0.8, delta=0.02)

    def test_most_enter_with_little(self):
        self.assertAlmostEqual(sum(self.xs) / len(self.xs) / ESCASSO.capital, 1, delta=0.08)
        self.assertAlmostEqual(sum(x < ESCASSO.capital for x in self.xs) / len(self.xs), 0.8, delta=0.02)
        self.assertLess(self.xs[len(self.xs) // 2], ESCASSO.capital // 4)

    def test_whoever_enters_can_work(self):
        """O mais pobre queima o lastro, cobre o menor trade do mercado e não falha no primeiro bloco."""
        p, smallest = ESCASSO.params, min(ESCASSO.sizes) * 9 // 10
        need = due(smallest, p.d_bp)
        trimestre = 36 * p.op_cost
        self.assertEqual(ESCASSO.floor, need * BP // p.theta_bp + need * BP // p.eta_bp + trimestre)
        self.assertEqual(self.xs[-1], ESCASSO.floor)
        self.assertAlmostEqual(self.xs.count(ESCASSO.floor) / len(self.xs), 0.2, delta=0.02)
        env = Env(p, [(V0(), ModAccount("m", 0, ESCASSO.floor, BTC, 0))], ESCASSO.population, 0, 0.0,
                  v_choices=ESCASSO.sizes)
        env.run(2)
        acc = env.acc_of["m"]
        self.assertFalse(acc.bankrupt)
        self.assertGreaterEqual(acc.eff_cov(env.p, env.tau), need)

    def test_the_poorest_survive_only_by_deciding_better(self):
        """Entrar com o mínimo é pressão, não sentença: o v0 para sempre, e quem poupa e cobra mais aguenta."""
        def stops(name):
            failed = 0
            for seed in range(6):
                env = ESCASSO.env({"m": BASELINES[name]()}, seed)
                env.acc_of["m"].k_i = ESCASSO.floor
                failed += env.run(40)["mods"]["m"]["bankrupt"]
            return failed
        self.assertEqual(stops("v0"), 6)
        self.assertLess(stops("enxuto"), 6)

    def test_the_draw_depends_on_the_seed_and_the_seat_only(self):
        def wallets(policy, seed):
            return {a.mod_id: a.k_i for a in ESCASSO.env({"m": policy}, seed).acc_of.values()}
        for seed in range(5):
            self.assertEqual(wallets(V0(), seed), wallets(BASELINES["negador"](), seed))
        self.assertGreater(len({k for seed in range(5) for k in wallets(V0(), seed).values()}), 12)

    def test_control_gives_everyone_the_same(self):
        self.assertEqual({FARTO.wallet(seed, "m") for seed in range(50)}, {20 * BTC})


class TestWorlds(unittest.TestCase):
    """O mundo escasso contra os números de fora (T17). Datas e fontes estão no §10.7 da spec."""

    def test_scarce_world_matches_the_sources(self):
        w, p = ESCASSO, ESCASSO.params
        self.assertFalse(p.dao)
        mean = sum(w.sizes) / len(w.sizes) / BTC
        self.assertTrue(89.5 / 3874 <= mean <= 290.5 / 6517, mean)  # média por trade em 10/2026 e em 10/2025
        self.assertLessEqual(max(w.sizes) * 11 // 10, p.v_teto)
        self.assertEqual(p.v_teto, BTC // 4)                        # MAX_TRADE_LIMIT da mainnet
        month = 12 * p.op_cost / SATS_PER_USD                       # 12 blocos de 2,5 dias, só o servidor
        self.assertTrue(30 <= month <= 45, month)
        env = replace(w, sigma=0).env({"m": V0()}, 0)                # a carteira média
        self.assertEqual({(a.k_i, a.b_i) for a in env.acc_of.values()}, {(w.capital, 0)})
        self.assertEqual(len(env.mods), 1 + w.rivals)
        env.run(1)
        bond = 10_000 * BSQ_SATS                                    # o que a Bisq exige de um mediador
        self.assertAlmostEqual(env.acc_of["m"].b_i / bond, 1, delta=0.05)

    def test_disputes_are_as_rare_as_in_bisq(self):
        """Mediação em ~2,5 % dos trades e arbitragem em 0,3–0,9 %. Um trade tem dois lados: 1 − (1 − x)²."""
        pop = dict(ESCASSO.population)
        self.assertAlmostEqual(sum(pop.values()), 1)
        any_side = lambda x: 1 - (1 - x) ** 2
        self.assertTrue(0.02 <= any_side(pop["desertor"] + pop["provocador"]) <= 0.03)
        self.assertTrue(0.003 <= any_side(pop["provocador"]) <= 0.009)

    def test_every_trade_weighs_one(self):
        """G_i é contagem: o menor trade possível já satura w."""
        for w in WORLDS.values():
            p, V = w.params, w.params.v_piso
            self.assertGreaterEqual(p.onchain("A", V) + p.onchain("B", V), p.c_ref, w.name)

    def test_rich_world_is_the_control(self):
        env = FARTO.env({"m": V0()}, 0)
        env.run(1)
        acc = env.acc_of["m"]
        self.assertEqual((acc.offer.kind, acc.b_i, acc.flows["operação"], len(env.mods)), ("R", 20 * BTC, 0, 1))


if __name__ == "__main__":
    unittest.main()
