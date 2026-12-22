import contextlib
import io
import unittest
from dataclasses import replace

from rlenv.run import main, paired, run
from rlenv.worlds import ESCASSO


def cli(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        main(["--sementes", "2", "--blocos", "4", *args])
    return out.getvalue()


class TestPaired(unittest.TestCase):
    """§10.6: as políticas são comparadas nas mesmas sementes, pela diferença em cada uma."""

    def test_mean_and_interval_of_the_differences(self):
        mean, half = paired([3, 5, 7], [1, 1, 1])
        self.assertAlmostEqual(mean, 4)
        self.assertAlmostEqual(half, 1.96 * 2 / 3 ** 0.5)

    def test_seed_noise_common_to_both_cancels(self):
        mean, half = paired([12, 102, 1002], [10, 100, 1000])
        self.assertEqual((mean, half), (2, 0))

    def test_one_seed_has_no_interval(self):
        self.assertEqual(paired([5], [3]), (2, None))


class TestSameSeat(unittest.TestCase):
    def test_only_the_policy_changes_between_markets(self):
        """Sem disputa, pagar ou negar não muda nada: o gosto dos traders não pode depender do nome da política."""
        calm = replace(ESCASSO, population=(("racional", 1.0),))
        out = run(["v0", "negador"], calm, 3, 20, single=False)
        self.assertEqual([r["G"] for r, _ in out["v0"]], [r["G"] for r, _ in out["negador"]])
        self.assertGreater(sum(r["G"] for r, _ in out["v0"]), 0)


class TestCommandLine(unittest.TestCase):
    def test_default_is_the_scarce_world_without_dao(self):
        text = cli("--moderadores", "v0,negador")
        self.assertIn("mundo escasso", text)
        self.assertIn("sem DAO", text)
        self.assertIn("com 3 rivais", text)
        self.assertIn("contra v0 (IC 95 %)", text)

    def test_controls(self):
        self.assertIn("com DAO", cli("--com-dao", "--moderadores", "v0"))
        text = cli("--mundo", "farto", "--mercado-unico", "--moderadores", "v0,negador")
        self.assertIn("mercado único, com 0 rivais", text)
        self.assertIn("capital 20 BTC", text)

    def test_one_moderator_has_nothing_to_compare(self):
        self.assertNotIn("contra v0", cli("--moderadores", "v0"))


if __name__ == "__main__":
    unittest.main()
