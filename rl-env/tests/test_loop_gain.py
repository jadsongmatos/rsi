import unittest
from fractions import Fraction as F

from rlenv.loop_gain import classify, cumulative, gains


class TestLoopGain(unittest.TestCase):
    def test_definitions(self):
        a, r, ga, gr = gains([1, 2, 4, 8])
        self.assertEqual((a, r, ga, gr), ([1, 2, 4], [1, 1, 1], [2, 2], [1, 1]))

    def test_taxonomy_of_section_7_3(self):
        N = 60
        cases = {
            "satura": cumulative([F(1, 2) ** n for n in range(N)]),
            "linear": cumulative([1] * N),
            "polinomial": cumulative(list(range(1, N + 1))),
            "exponencial": [2 ** n for n in range(N)],
            "superexponencial": [2 ** (2 ** n) for n in range(8)],
        }
        for regime, J in cases.items():
            with self.subTest(regime=regime):
                self.assertEqual(classify(J), regime)
        for a in ([F(1, n) for n in range(1, N + 1)], [F(1, n * n) for n in range(1, N + 1)]):
            self.assertEqual(classify(cumulative(a)), "indeterminado")    # 1/n e 1/n²: g_abs → 1 por baixo

    def test_g_abs_below_one_does_not_mean_saturation(self):
        J = cumulative([F(1, n) for n in range(1, 200)])
        _, _, ga, _ = gains(J)
        self.assertTrue(all(x < 1 for x in ga))      # g_abs < 1 em todo n ...
        self.assertGreater(J[-1], 5)                  # ... e J cresce como ln N (o erro da v2.3)


if __name__ == "__main__":
    unittest.main()
