"""As estratégias portadas reproduzem as sequências dos testes da biblioteca Axelrod (commit f3036f1)."""
import random
import unittest

from rlenv.axl_params import LOOKERUP_2_2_2, ORIGINAL_RANK
from rlenv.strategies import C, D, STRATEGIES, Hist, Mock, play_match

S = dict(STRATEGIES)

# Tabela de referência do teste TestEvolvedLookerUp2_2_2: (2 primeiros do oponente, 2 meus, 2 do oponente) -> lance
LOOKERUP_REF = (
    "CCCCCCC CCCCCDD CCCCDCC CCCCDDC CCCDCCD CCCDCDC CCCDDCC CCCDDDC CCDCCCD CCDCCDC CCDCDCD CCDCDDD "
    "CCDDCCD CCDDCDC CCDDDCC CCDDDDC CDCCCCD CDCCCDC CDCCDCD CDCCDDD CDCDCCD CDCDCDD CDCDDCD CDCDDDD "
    "CDDCCCD CDDCCDC CDDCDCD CDDCDDD CDDDCCD CDDDCDC CDDDDCD CDDDDDC DCCCCCD DCCCCDD DCCCDCD DCCCDDD "
    "DCCDCCC DCCDCDC DCCDDCD DCCDDDC DCDCCCC DCDCCDC DCDCDCC DCDCDDD DCDDCCD DCDDCDD DCDDDCD DCDDDDC "
    "DDCCCCC DDCCCDD DDCCDCD DDCCDDD DDCDCCD DDCDCDC DDCDDCC DDCDDDD DDDCCCC DDDCCDD DDDCDCD DDDCDDD "
    "DDDDCCD DDDDCDD DDDDDCD DDDDDDD")


def versus(name, opponent, turns, seed=0):
    """Lances (meu, do oponente) por rodada, como o versus_test da biblioteca."""
    opp = opponent if callable(opponent) else (lambda: Mock(opponent))
    m1, m2 = play_match(S[name], opp, turns, random.Random(seed))
    return list(zip(m1, m2))


def pairs(mine, theirs):
    return list(zip(mine, theirs))


class TestRegistry(unittest.TestCase):
    def test_38_unique_names_with_original_rank(self):
        names = [n for n, _ in STRATEGIES]
        self.assertEqual(len(names), 38)
        self.assertEqual(len(set(names)), 38)
        self.assertEqual(set(names), set(ORIGINAL_RANK))

    def test_every_strategy_plays_only_c_or_d(self):
        for name, f in STRATEGIES:
            for opp in ("Cooperator", "Defector", "Alternator", "Random: 0.5"):
                with self.subTest(name=name, opp=opp):
                    m1, m2 = play_match(f, S[opp], 60, random.Random(1))
                    self.assertEqual(len(m1), 60)
                    self.assertLessEqual(set(m1) | set(m2), {C, D})

    def test_fresh_state_per_match(self):
        """Estratégias com estado (Grudger, FSM, Omega TFT) não carregam nada de uma partida para a outra."""
        for name in ("Grudger", "Evolved FSM 16", "Omega TFT: 3, 8", "First by Downing"):
            with self.subTest(name=name):
                first = versus(name, S["Alternator"], 30)
                again = versus(name, S["Alternator"], 30)
                self.assertEqual(first, again)


class TestClassics(unittest.TestCase):
    def test_tit_for_tat(self):
        self.assertEqual(versus("Tit For Tat", [D, C, D, D, C], 6),
                         pairs([C, D, C, D, D, C], [D, C, D, D, C, D]))

    def test_tit_for_2_tats(self):
        self.assertEqual([a for a, _ in versus("Tit For 2 Tats", [D, D, C, D, C], 6)], [C, C, D, C, C, C])

    def test_suspicious_tft_and_grudger(self):
        self.assertEqual([a for a, _ in versus("Suspicious Tit For Tat", [C, D, C], 4)], [D, C, D, C])
        self.assertEqual([a for a, _ in versus("Grudger", [C, C, D, C, C], 5)], [C, C, C, D, D])

    def test_win_stay_lose_shift(self):
        # (C,C) -> C; (C,D) -> D; (D,C) -> D; (D,D) -> C
        self.assertEqual([a for a, _ in versus("Win-Stay Lose-Shift", [C, D, C, D], 5)], [C, C, D, D, C])

    def test_alternator_and_tricky_defector(self):
        self.assertEqual([a for a, _ in versus("Alternator", [C], 4)], [C, D, C, D])
        self.assertEqual(versus("Tricky Defector", [D, C] + [D] * 5, 7),
                         [(D, D), (D, C)] + [(D, D)] * 3 + [(C, D)] * 2)

    def test_level_punisher(self):
        moves = [a for a, _ in versus("Level Punisher", [D, D, D, C, C, C, C, C, C, C, C, C], 12)]
        self.assertEqual(moves[:10], [C] * 10)
        self.assertEqual(moves[10:], [D, D])            # 3 de 10 > 20 %

    def test_memory_one_probabilities(self):
        """GTFT (p = 1/3 no jogo padrão) e Joss (0,9): frequências dentro de 3 desvios."""
        n = 6000
        gtft = sum(versus("GTFT: 0.33", S["Defector"], 2, seed=s)[1][0] == C for s in range(n)) / n
        joss = sum(versus("First by Joss: 0.9", S["Cooperator"], 2, seed=s)[1][0] == C for s in range(n)) / n
        self.assertAlmostEqual(gtft, 1 / 3, delta=3 * (2 / 9 / n) ** 0.5)
        self.assertAlmostEqual(joss, 0.9, delta=3 * (0.09 / n) ** 0.5)

    def test_better_and_better(self):
        """Defecta com probabilidade (1000 - rodada) / 1000."""
        r = random.Random(7)
        late = [play_match(S["Better and Better"], S["Cooperator"], 900, r)[0][-1] for _ in range(400)]
        self.assertGreater(late.count(C), 300)          # P(C) = 0,9 na rodada 900


class TestAxelrodFixtures(unittest.TestCase):
    """Sequências copiadas dos testes da biblioteca (versus_test)."""

    def test_omega_tft(self):
        self.assertEqual(versus("Omega TFT: 3, 8", S["Suspicious Tit For Tat"], 9),
                         pairs([C, D, C, D, C, C, C, C, C], [D, C, D, C, D, C, C, C, C]))
        self.assertEqual(versus("Omega TFT: 3, 8", S["Alternator"], 14),
                         pairs([C, C, D, C, D, C, C, C, D, D, D, D, D, D], [C, D] * 7))

    def test_first_by_downing(self):
        self.assertEqual(versus("First by Downing", [D, C, C], 4), [(D, D), (D, C), (D, C), (D, D)])
        self.assertEqual(versus("First by Downing", [D, D, C], 4), [(D, D), (D, D), (D, C), (D, D)])
        self.assertEqual(versus("First by Downing", [C, C, D, D, C, C], 7),
                         [(D, C), (D, C), (C, D), (D, D), (D, C), (D, C), (D, C)])
        self.assertEqual(versus("First by Downing", [C, C, C, C, D, D], 7),
                         [(D, C), (D, C), (C, C), (D, C), (D, D), (C, D), (D, C)])

    def test_revised_downing(self):
        self.assertEqual(versus("Revised Downing", S["Cooperator"], 3), [(C, C)] * 3)
        self.assertEqual(versus("Revised Downing", S["Defector"], 3), [(C, D), (C, D), (D, D)])
        self.assertEqual(versus("Revised Downing", [D, C, C], 4), [(C, D), (C, C), (C, C), (C, D)])
        self.assertEqual(versus("Revised Downing", [D, D, C], 4), [(C, D), (C, D), (D, C), (C, D)])
        self.assertEqual(versus("Revised Downing", [C, C, D, D, C, C], 7),
                         [(C, C), (C, C), (C, D), (C, D), (D, C), (C, C), (D, C)])
        self.assertEqual(versus("Revised Downing", [C, C, C, C, D, D], 7),
                         [(C, C), (C, C), (C, C), (C, C), (C, D), (C, D), (C, C)])

    def test_prober_3(self):
        self.assertEqual(versus("Prober 3", S["Cooperator"], 5), [(D, C), (C, C)] + [(D, C)] * 3)
        self.assertEqual(versus("Prober 3", [D, C], 5), [(D, D), (C, C), (D, D), (D, C), (D, D)])
        self.assertEqual(versus("Prober 3", S["Alternator"], 5), [(D, C), (C, D), (D, C), (C, D), (D, C)])
        self.assertEqual(versus("Prober 3", S["Defector"], 5), [(D, D), (C, D), (D, D), (D, D), (D, D)])

    def test_prober_and_hard_prober(self):
        self.assertEqual([a for a, _ in versus("Prober", S["Cooperator"], 5)], [D, C, C, D, D])
        self.assertEqual([a for a, _ in versus("Hard Prober", S["Cooperator"], 6)], [D, D, C, C, D, D])
        self.assertEqual([a for a, _ in versus("Prober", S["Defector"], 5)], [D, C, C, D, D])

    def test_evolved_lookerup_table(self):
        """Cada chave da tabela de referência, decodificada na ordem de itertools.product (eu, oponente, aberturas)."""
        idx = {C + C: 0, C + D: 1, D + C: 2, D + D: 3}
        for item in LOOKERUP_REF.split():
            opening, mine, theirs, action = item[:2], item[2:4], item[4:6], item[6]
            with self.subTest(key=item):
                self.assertEqual(LOOKERUP_2_2_2[idx[mine] * 16 + idx[theirs] * 4 + idx[opening]], action)

    def test_evolved_lookerup_versus(self):
        self.assertEqual(versus("EvolvedLookerUp2_2_2", [D, D] + [C, D] * 3, 8),
                         [(C, D), (C, D)] + [(D, C), (C, D)] * 3)
        self.assertEqual(versus("EvolvedLookerUp2_2_2", [D, C] + [C, D] * 3, 8),
                         [(C, D), (C, C), (D, C), (C, D), (C, C), (D, D), (C, C), (C, D)])

    def test_evolved_ann(self):
        self.assertEqual(versus("Evolved ANN 5", S["Cooperator"], 5), [(C, C)] * 5)
        self.assertEqual(versus("Evolved ANN 5", S["Defector"], 5), [(C, D)] + [(D, D)] * 4)
        self.assertEqual(versus("Evolved ANN", S["Cooperator"], 5), [(C, C)] * 5)
        self.assertEqual(versus("Evolved ANN", S["Defector"], 6), [(C, D)] + [(D, D)] * 5)
        self.assertEqual(versus("Evolved ANN", S["Tit For Tat"], 5), [(C, C)] * 5)
        self.assertEqual(versus("Evolved ANN 5 Noise 05", S["Cooperator"], 5), [(C, C)] * 5)
        self.assertEqual(versus("Evolved ANN 5 Noise 05", S["Defector"], 3), [(C, D), (D, D), (D, D)])

    def test_fsm_follows_its_table(self):
        """Raider (Ashlock 2014): contra o Defector, D D C C e depois D para sempre (estados 0 2 3 1 1)."""
        self.assertEqual([a for a, _ in versus("Raider", S["Defector"], 7)], [D, D, C, C, D, D, D])
        self.assertEqual([a for a, _ in versus("Raider", S["Cooperator"], 5)], [D] * 5)
        self.assertEqual([a for a, _ in versus("Evolved FSM 6", S["Cooperator"], 4)], [C] * 4)

    def test_stochastic_tables_start_cooperating(self):
        for name in ("PSO Gambler 2_2_2", "PSO Gambler 1_1_1", "PSO Gambler Mem1", "Evolved HMM 5"):
            with self.subTest(name=name):
                self.assertEqual(versus(name, S["Defector"], 1), [(C, D)])


class TestNoise(unittest.TestCase):
    def test_noise_flips_recorded_moves(self):
        m1, m2 = play_match(S["Cooperator"], S["Cooperator"], 2000, random.Random(3), noise=0.05)
        rate = (m1.count(D) + m2.count(D)) / 4000
        self.assertAlmostEqual(rate, 0.05, delta=0.015)

    def test_hist_counts(self):
        h = Hist()
        for a in (C, D, D):
            h.add(a)
        self.assertEqual((h.c, h.d, h.moves), (1, 2, [C, D, D]))


if __name__ == "__main__":
    unittest.main()
