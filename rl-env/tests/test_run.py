import contextlib
import io
import unittest
from dataclasses import replace

from rlenv.params import BTC
from rlenv.run import by_wallet, main, paired, run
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


class TestByWallet(unittest.TestCase):
    """Com carteiras sorteadas, a média esconde o que acontece com quem entra com pouco."""

    def test_each_run_falls_in_the_band_of_its_entry_wallet(self):
        def row(entry, G, stopped=False):
            return dict(G=G, bankrupt=stopped, k_i=entry - 700, flows={"lastro": -1_000, "taxa": 300})
        rows = [row(ESCASSO.floor, 2, True), row(ESCASSO.floor, 4), row(5_000_000, 10), row(ESCASSO.capital, 50),
                row(ESCASSO.capital, 60, True), row(2 * BTC, 200)]
        self.assertEqual(by_wallet(rows, ESCASSO), ["3.0 · parou 1 de 2", "10.0 · parou 0 de 1",
                                                    "55.0 · parou 1 de 2", "200.0 · parou 0 de 1"])
        self.assertEqual(by_wallet(rows[:1], ESCASSO), ["2.0 · parou 1 de 1", "—", "—", "—"])

    def test_the_table_only_exists_when_wallets_are_drawn(self):
        self.assertIn("| mínimo, 0,020 BTC | até 0,080 | até 0,330 | acima |", cli("--moderadores", "v0"))
        self.assertNotIn("mínimo, ", cli("--moderadores", "v0", "--capital", "0.33"))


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
        self.assertIn("20 BTC para todos", text)

    def test_specialists(self):
        text = cli("--mundo", "especialistas", "--moderadores", "v0,ingrato", "--blocos", "12")
        self.assertIn("3 classes de tarefa, cada dono conhece 2 moderadores", text)
        self.assertIn("| moderador | encaminhou | (C, C) encaminhados | comissões devidas | pagas |", text)
        self.assertIn("| comissão |", text)
        text = cli("--mundo", "especialistas", "--moderadores", "v0", "--blocos", "12", "--sem-encaminhar")
        self.assertNotIn("encaminhados", text)
        self.assertNotIn("encaminhados", cli("--moderadores", "v0"))

    def test_own_trades_and_word_of_mouth(self):
        text = cli("--moderadores", "v0,predador", "--capital", "1", "--blocos", "12")
        self.assertIn("| moderador | trades próprios | casos falsos | rivais que pararam |", text)
        self.assertIn("| próprios |", text)
        self.assertNotIn("trades próprios", cli("--moderadores", "v0"))
        args = ("--moderadores", "negador", "--populacao", "racional=0.5,provocador=0.5", "--blocos", "20")
        self.assertIn("| souberam | ainda recusam |", cli(*args))
        self.assertNotEqual(cli(*args), cli(*args, "--amigos", "0"))
        self.assertNotEqual(cli(*args), cli(*args, "--repasse", "0"))
        quits = ("--moderadores", "negador", "--populacao", "racional=0.9,provocador=0.1", "--blocos", "20",
                 "--trabalhos-de-graca", "3")                   # com 3, dá tempo de quitar
        self.assertNotEqual(cli(*quits), cli(*quits, "--amigos-nao-voltam"))
        self.assertNotEqual(cli("--moderadores", "lavador", *args[2:]),
                            cli("--moderadores", "lavador", *args[2:], "--sem-prova-de-identidade"))

    def test_paid_notices_and_lies(self):
        args = ("--mundo", "especialistas", "--moderadores", "especialista,mentiroso", "--blocos", "12")
        text = cli(*args)
        self.assertIn("| moderador | leitores que pagou | mentiras que ninguém liga a ele |", text)
        self.assertIn("| divulgação |", text)
        self.assertNotIn("leitores que pagou", cli("--moderadores", "v0"))
        self.assertNotEqual(text, cli(*args, "--confere", "0"))

    def test_the_statement_shows_what_the_tokens_cost(self):
        self.assertIn("| tokens |", cli("--moderadores", "v0"))

    def test_wallets_are_drawn_unless_fixed(self):
        self.assertIn("sorteada, média 0,33 BTC", cli("--moderadores", "v0"))
        text = cli("--capital", "0.05", "--moderadores", "v0")
        self.assertIn("0,05 BTC para todos", text)
        self.assertIn("| v0 | 50.00 |", text)                     # carteira de entrada, em mBTC

    def test_one_moderator_has_nothing_to_compare(self):
        self.assertNotIn("contra v0", cli("--moderadores", "v0"))


if __name__ == "__main__":
    unittest.main()
