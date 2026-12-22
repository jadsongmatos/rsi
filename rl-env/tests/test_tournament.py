import dataclasses
import math
import random
import unittest

from rlenv.game import payoffs
from rlenv.params import BP, Params, frac
from rlenv.strategies import C, D, STRATEGIES, play_match
from rlenv.tournament import (AXELROD, CELLS, GAME, WORLDS, Condition, calibrate, ecology, exploitation, grief,
                              match_length, moderator_net, replay, round_robin, spearman, symmetric, threshold)

S = dict(STRATEGIES)
W = {w.key: w for w in WORLDS}
P0 = Params(mining_fee=0, maker_fee_bp=0, taker_fee_bp=0)
G0 = dataclasses.replace(GAME, fee_bp=0)
SMALL = ["Cooperator", "Defector", "Tit For Tat", "Alternator", "Prober 3", "Grudger"]


class TestCalibration(unittest.TestCase):
    def test_cells_are_t14_without_fees(self):
        """Cada célula vem de um trade real do motor e é a célula da T14 (A na primeira posição)."""
        V, dv, lv = GAME.V, frac(GAME.V, P0.d_bp), frac(GAME.V, P0.lam_bp)
        cv = V * 300 // BP
        for key, regime, sigma in (("R4", "R4", 0), ("R5", "R5", 1), ("R2", "R2", 0), ("R3", "R3", 0)):
            g = payoffs(regime, V, GAME.u, GAME.c, dv, cv, lv, sigma)
            table = calibrate(W[key], G0, P0)
            for xy in CELLS:
                with self.subTest(world=key, cell=xy):
                    self.assertEqual((table[xy].a, table[xy].b), g[xy])
                    self.assertEqual(table[xy].phi, int(xy == (C, C)))

    def test_fees_are_paid_in_every_cell(self):
        """Com taxas, cada lado paga a mesma taxa em toda célula: o mundo só muda de nível."""
        p = Params()
        fee = GAME.V * GAME.fee_bp // BP
        costs = p.onchain("A", GAME.V) + p.onchain("B", GAME.V)
        side_a, side_b = fee // 2 + costs // 2, fee - fee // 2 + costs - costs // 2
        for key in ("R4", "R5", "R2", "R3"):
            free, paid = calibrate(W[key], G0, P0), calibrate(W[key], GAME, p)
            for xy in CELLS:
                with self.subTest(world=key, cell=xy):
                    self.assertEqual(paid[xy].a, free[xy].a - side_a)
                    self.assertEqual(paid[xy].b, free[xy].b - side_b)

    def test_only_r5_moderator_pays_from_capital(self):
        for key in ("R4", "R5", "R2", "R3"):
            table = calibrate(W[key])
            with self.subTest(world=key):
                paid = {xy for xy in CELLS if table[xy].paid}
                self.assertEqual(paid, set(CELLS) - {(C, C)} if key == "R5" else set())


class TestSymmetricGame(unittest.TestCase):
    """Os lances não dependem do papel; na média dos dois papéis cada mundo vira um 2x2 simétrico."""

    def rpst(self, key, game=G0, params=P0):
        g = symmetric(calibrate(W[key], game, params))
        return g[(C, C)], g[(D, D)], g[(C, D)], g[(D, C)]

    def test_r1_and_r3_are_dilemmas(self):
        for key in ("R1", "R3"):
            R, P, S_, T = self.rpst(key)
            with self.subTest(world=key):
                self.assertTrue(T > R > P > S_)
                self.assertGreater(2 * R, T + S_)

    def test_r2_is_a_stag_hunt(self):
        R, P, S_, T = self.rpst("R2")
        self.assertTrue(R > T and P > S_)               # (C, C) e (D, D) são equilíbrios

    def test_r4_and_r5_make_cooperation_dominant(self):
        for key in ("R4", "R5"):
            R, P, S_, T = self.rpst(key)
            with self.subTest(world=key):
                self.assertTrue(R > S_ > T and S_ > P)  # a vítima fica melhor do que quem deserta

    def test_griefing_is_cheap_only_without_credible_payment(self):
        """Em R2 a vítima perde quase 3 vezes o que o desertor sacrifica; com M_i crível, menos da metade."""
        self.assertIsNone(grief(symmetric(calibrate(W["R1"]))))
        self.assertGreater(grief(symmetric(calibrate(W["R2"]))), 2.5)
        for key in ("R4", "R5"):
            with self.subTest(world=key):
                self.assertLess(grief(symmetric(calibrate(W[key]))), 0.5)

    def test_r4_values(self):
        V, u, c, lv = G0.V, G0.u, G0.c, frac(G0.V, P0.lam_bp)
        R, P, S_, T = self.rpst("R4")
        self.assertEqual((R, P, S_, T), ((u - c) / 2, 0, (V - c) / 2 + lv, (u - V) / 2 - lv))


class TestEngineReplay(unittest.TestCase):
    def test_sequential_trades_match_the_table(self):
        """Rodada a rodada, num só ambiente (capital de M_i, log e DAO evoluindo), o motor dá o payoff da tabela."""
        rng = random.Random(5)
        m1, m2 = play_match(S["Tit For Tat"], S["Random: 0.5"], 16, rng, noise=0.05)
        for key in ("R4", "R5", "R2", "R3"):
            g = symmetric(calibrate(W[key]))
            want = sum(g[(x, y)] for x, y in zip(m1, m2)), sum(g[(y, x)] for x, y in zip(m1, m2))
            for a_first in (True, False):
                with self.subTest(world=key, a_first=a_first):
                    got1, got2, env = replay(W[key], m1, m2, a_first=a_first)
                    self.assertEqual(len(env.trades), 16)
                    self.assertTrue(all(t.done for t in env.trades))
                    half = replay(W[key], m1, m2, a_first=not a_first)
                    self.assertEqual(((got1 + half[0]) / 2, (got2 + half[1]) / 2), want)

    def test_cc_rounds_feed_the_moderator(self):
        m1, m2 = [C, C, D, C], [C, D, C, C]
        _, _, env = replay(W["R4"], m1, m2)
        self.assertEqual(env.log.count("cc"), 2)


class TestRoundRobin(unittest.TestCase):
    def test_ephemeral_keys_play_only_first_moves(self):
        res = round_robin(["Prober", "Cooperator"], Condition("e", "efêmera", turns=1, reps=20))
        g = symmetric(calibrate(W["R4"]))
        M = res.matrix(g)
        self.assertAlmostEqual(M[0][1], g[(D, C)])      # o Prober abre com D
        self.assertAlmostEqual(M[1][0], g[(C, D)])

    def test_common_random_numbers_make_equal_openers_tie(self):
        """Chaves efêmeras: quem abre igual empata exatamente, e a aleatória vê o mesmo fluxo contra todos."""
        names = ["Defector", "Prober", "Cooperator", "Tit For Tat", "Random: 0.5"]
        res = round_robin(names, Condition("e", "efêmera", turns=1, reps=40))
        for key in ("R1", "R4"):
            sc = res.scores(symmetric(calibrate(W[key])))
            with self.subTest(world=key):
                self.assertEqual(sc["Defector"], sc["Prober"])
                self.assertEqual(sc["Cooperator"], sc["Tit For Tat"])

    def test_match_length_drawn_per_match(self):
        """Como na biblioteca, cada partida sorteia a própria duração: a mediana das repetições mede então a
        média sobre a distribuição geométrica, e não o placar na duração mediana."""
        res = round_robin(SMALL, Condition("f", "fim", prob_end=0.1, reps=6))
        for rep in range(6):
            lengths = {sum(per[rep]) for per in res.counts.values()}
            self.assertGreater(len(lengths), 1)

    def test_same_seed_same_moves(self):
        cond = Condition("r", "ruído", turns=30, reps=3, noise=0.05)
        a, b = round_robin(SMALL, cond, seed=1), round_robin(SMALL, cond, seed=1)
        self.assertEqual(a.counts, b.counts)
        self.assertNotEqual(a.counts, round_robin(SMALL, cond, seed=2).counts)

    def test_probabilistic_end_is_geometric(self):
        rng = random.Random(0)
        cond = Condition("f", "fim", prob_end=0.1)
        lengths = [match_length(cond, rng) for _ in range(20000)]
        self.assertGreaterEqual(min(lengths), 1)
        self.assertAlmostEqual(sum(lengths) / len(lengths), 10, delta=0.3)

    def test_probabilistic_end_matches_exact_expectation(self):
        """Defector contra TFT, fim geométrico p: por rodada, P + (T - P) E[1/L], com E[1/L] = -p ln p / (1 - p)."""
        p = 0.1
        e_inv = -p * math.log(p) / (1 - p)
        M = round_robin(["Defector", "Tit For Tat"], Condition("f", "fim", prob_end=p, reps=5000)).matrix(AXELROD)
        self.assertAlmostEqual(M[0][1], 1 + 4 * e_inv, delta=0.06)
        self.assertAlmostEqual(M[1][0], 1 - e_inv, delta=0.02)

    def test_scores_exclude_self_play(self):
        res = round_robin(["Cooperator", "Defector"], Condition("p", "p", turns=10, reps=1))
        sc = res.scores(AXELROD)
        self.assertEqual(sc["Cooperator"], 0)            # só conta o jogo contra o Defector
        self.assertEqual(sc["Defector"], 5)


class TestExploitation(unittest.TestCase):
    def setUp(self):
        self.res = round_robin(SMALL, Condition("p", "persistente", turns=60, reps=2))

    def test_defector_exploits_cooperator_without_mechanism(self):
        for key in ("R1", "R3"):
            with self.subTest(world=key):
                pairs = {(i, j) for i, j, *_ in exploitation(self.res, symmetric(calibrate(W[key])))}
                self.assertIn(("Defector", "Cooperator"), pairs)

    def test_no_profitable_exploitation_with_credible_or_burning_moderator(self):
        """Em R2, R4 e R5 o T fica abaixo do R: ninguém ganha mais do que ganharia cooperando."""
        for key in ("R4", "R5", "R2"):
            with self.subTest(world=key):
                self.assertEqual(exploitation(self.res, symmetric(calibrate(W[key]))), [])


class TestEcologyAndModerator(unittest.TestCase):
    def test_selection_follows_the_world(self):
        res = round_robin(SMALL, Condition("e", "efêmera", turns=1, reps=4))
        idx = {n: i for i, n in enumerate(SMALL)}
        coop = sum(res.matrix_cc()[i][j] for i in range(len(SMALL)) for j in range(len(SMALL)))
        self.assertGreater(coop, 0)
        for key, survivors in (("R4", {"Cooperator", "Tit For Tat", "Alternator", "Grudger"}),
                               ("R1", {"Defector", "Prober 3"})):
            x = ecology(res.matrix(symmetric(calibrate(W[key]))))
            with self.subTest(world=key):
                self.assertAlmostEqual(sum(x[idx[n]] for n in survivors), 1.0, places=6)

    def test_r2_stag_hunt_threshold(self):
        """R2 (moderador mudo): a cooperação só se sustenta se começar acima de (P - S) / ((R - T) + (P - S))."""
        g = symmetric(calibrate(W["R2"]))
        R, P, S_, T = g[(C, C)], g[(D, D)], g[(C, D)], g[(D, C)]
        star = threshold(g)
        self.assertAlmostEqual(star, (P - S_) / ((R - T) + (P - S_)))
        self.assertEqual(threshold(symmetric(calibrate(W["R4"]))), 0.0)
        self.assertIsNone(threshold(symmetric(calibrate(W["R1"]))))
        M = round_robin(["Cooperator", "Defector"], Condition("e", "efêmera", turns=1, reps=1)).matrix(g)
        self.assertLess(ecology(M, 5000, x0=[star - 0.02, 1 - star + 0.02])[0], 1e-6)
        self.assertGreater(ecology(M, 5000, x0=[star + 0.02, 1 - star - 0.02])[0], 1 - 1e-6)

    def test_moderator_net_in_r5(self):
        """R5: cada disputa custa a M_i o D(V,d) inteiro e a transação; com a DAO, só o que ela não
        reembolsa. R4 não custa nada."""
        freq = {(C, C): 0.5, (C, D): 0.2, (D, C): 0.2, (D, D): 0.1}
        fee = GAME.V * GAME.fee_bp // BP
        for p, unpaid in ((Params(), 1), (Params(dao=True), 0.05), (Params(dao=True, bsq_price_bp=9000), 0.145)):
            with self.subTest(dao=p.dao, bsq=p.bsq_price_bp):
                D_ = GAME.V + frac(GAME.V, p.d_bp) + GAME.V * 300 // BP
                lost = D_ * unpaid + p.mining_fee
                self.assertAlmostEqual(moderator_net(calibrate(W["R5"], params=p), freq, p), fee - 0.5 * lost)
                self.assertAlmostEqual(moderator_net(calibrate(W["R4"], params=p), freq, p), fee)

    def test_spearman(self):
        self.assertAlmostEqual(spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1.0)
        self.assertAlmostEqual(spearman([1, 2, 3, 4], [4, 3, 2, 1]), -1.0)
        self.assertAlmostEqual(spearman([1, 2, 2, 3], [1, 2, 3, 4]), 0.9486832980505138)


if __name__ == "__main__":
    unittest.main()
