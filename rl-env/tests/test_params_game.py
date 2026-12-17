import unittest
from fractions import Fraction as F

from rlenv.game import nash, payoffs
from rlenv.params import (BTC, COMP_TABLE, Params, comp_bp, coverage, due, lam_band,
                          mediated_split, pot, weight)

V = BTC // 10  # 0,1 BTC


class TestParams(unittest.TestCase):
    def test_comp_table_411(self):
        self.assertEqual(comp_bp(1800), 150)   # exemplos da própria #411: 18 % -> 1,5 %
        self.assertEqual(comp_bp(2200), 300)   # 22 % -> 3 %
        for d, c in COMP_TABLE:
            self.assertEqual(comp_bp(d), c)
        for bad in (1500, 1749, 5001):
            with self.assertRaises(ValueError):
                comp_bp(bad)

    def test_due_and_pot(self):
        self.assertEqual(due(V, 2000), 12_300_000)          # 0,123 BTC (§7.1)
        self.assertEqual(pot(V, 2000), 14_000_000)
        for d, c in COMP_TABLE:                              # D(V,d) cabe no pote: comp(d) <= d
            self.assertLessEqual(due(V, d), pot(V, d))

    def test_band_nonempty_and_split_conserves(self):
        for d, _ in COMP_TABLE:
            lo, hi = lam_band(d)
            self.assertLessEqual(lo, hi)
            for lam in (lo, hi):
                win, lose = mediated_split(V, d, lam)
                self.assertEqual(win + lose, pot(V, d))
                self.assertGreaterEqual(lose, V * 500 // 10_000)   # penalizado fica com >= 5 % de V

    def test_coverage_and_weight(self):
        self.assertEqual(coverage(10, 100, 100, 10**9, 8000, 5000), 10)
        self.assertEqual(coverage(10**9, 100, 1000, 10**9, 8000, 5000), 80)   # θ·B_i
        self.assertEqual(coverage(10**9, 1000, 100, 10**9, 8000, 5000), 50)   # η·K_i
        self.assertEqual(weight(5, 10), 5000)
        self.assertEqual(weight(50, 10), 10_000)

    def test_params_validation(self):
        Params()
        with self.assertRaises(ValueError):
            Params(lam_bp=200)          # abaixo de comp(20 %) = 3 %
        with self.assertRaises(ValueError):
            Params(t_round=20, t_rel=20)
        with self.assertRaises(ValueError):
            Params(t_rel=30)            # mediação não cabe antes de T_lock − Δ_conf


class TestGame(unittest.TestCase):
    # Exemplo da T14: V = 0,1; u_A = 0,15; c_B = 0,04; d = 20 %; comp = 3 %; λ = 10 %.
    ex = dict(V=F(1, 10), u=F(15, 100), c=F(4, 100), dv=F(2, 100), cv=F(3, 1000), lv=F(1, 100))

    def test_example_cells(self):
        for r in ("R1", "R2", "R3", "R4", "R5"):
            self.assertEqual(payoffs(r, **self.ex)[("C", "C")], (F(5, 100), F(6, 100)))
        self.assertEqual(payoffs("R1", **self.ex)[("D", "C")], (F(15, 100), F(-4, 100)))
        self.assertEqual(payoffs("R3", **self.ex)[("D", "C")], (F(1, 10), F(1, 100)))
        self.assertEqual(payoffs("R4", **self.ex)[("D", "C")], (F(4, 100), F(7, 100)))

    def test_equilibria(self):
        self.assertEqual(nash(payoffs("R1", **self.ex)), [("D", "D")])
        self.assertEqual(nash(payoffs("R2", **self.ex)), [("C", "C"), ("D", "D")])
        self.assertEqual(nash(payoffs("R3", **self.ex)), [("D", "D")])
        self.assertEqual(nash(payoffs("R4", **self.ex)), [("C", "C")])
        # R5: só (C, C) ⇔ σ·D(V,d) > c_B; D(V,d) = 0,123, então o limiar é σ = 0,04/0,123 ≈ 0,325
        self.assertEqual(nash(payoffs("R5", sigma=F(1, 3), **self.ex)), [("C", "C")])
        self.assertEqual(nash(payoffs("R5", sigma=F(3, 10), **self.ex)), [("C", "C"), ("D", "D")])


if __name__ == "__main__":
    unittest.main()
