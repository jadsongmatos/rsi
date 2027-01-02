"""O grau de cooperação de um trade terminado (§7.5, T22): total, parcial ou nenhuma."""
import collections
import tempfile
import unittest
from pathlib import Path

from rlenv.env import Env
from rlenv.market import ModAccount
from rlenv.moderators import V0, Mudo, Negador
from rlenv.params import BTC, Params
from rlenv.trace import Trace
from rlenv.traders import Forced
from tests.test_betrayal import Calado, Vendido
from tests.test_trace import DISPUTA, read

V = BTC // 10


def trade(pol=V0, a=(), b=(), k=10 * BTC, params=None):
    """Um trade só: `a` e `b` são (B entrega?, A libera?, aceita a mediação?) de cada lado."""
    acc = ModAccount("m", b_i=10 * BTC, k_i=k, l_base=BTC, l_step=0)
    env = Env(params or Params(), [(pol(), acc)], population=(), tasks_per_block=0, seed=3)
    env._renew_offers()
    tr = env.open(env.new_task(V=V, u_A=2 * V, c_B=V // 2), Forced(*a), Forced(*b), acc)
    return env, tr


def grau(*args, **kw):
    env, tr = trade(*args, **kw)
    env.run(0)
    return env.degree(tr)


FICA, RETEM, RECUSA = (True, True, True), (True, False, True), (True, True, False)
DESERTA, PROVOCA = (False, True, True), (False, True, False)


class TestDegree(unittest.TestCase):
    def test_both_keep_their_word(self):
        self.assertEqual(grau(a=FICA, b=FICA), "total")

    def test_someone_defects_and_the_victim_is_made_whole(self):
        """Por acordo na mediação, ou porque o moderador a paga depois que o dinheiro preso é queimado."""
        self.assertEqual(grau(a=FICA, b=DESERTA), "parcial")
        self.assertEqual(grau(a=RETEM, b=FICA), "parcial")
        self.assertEqual(grau(a=FICA, b=PROVOCA), "parcial")
        self.assertEqual(grau(a=RETEM, b=RECUSA), "parcial")
        self.assertEqual(grau(Mudo, a=FICA, b=FICA), "total")      # sem disputa, o moderador calado não atrapalha

    def test_the_victim_keeps_the_loss(self):
        for pol in (Negador, Calado, Vendido):                     # não paga, não julga, ou paga a quem desertou
            self.assertEqual(grau(pol, a=FICA, b=PROVOCA), "nenhuma", pol.__name__)
            self.assertEqual(grau(pol, a=RETEM, b=RECUSA), "nenhuma", pol.__name__)

    def test_a_moderator_without_money_leaves_the_victim_with_the_loss(self):
        """Falha não é traição, mas a vítima fica com o mesmo prejuízo."""
        env, tr = trade(a=FICA, b=PROVOCA)
        tr.acc.move("teste", 1_000 - tr.acc.k_i)
        env.run(0)
        self.assertEqual((env.degree(tr), tr.acc.bankrupt, env.log.count("betrayed")), ("nenhuma", True, 0))

    def test_an_open_trade_has_no_degree_yet(self):
        env, tr = trade()
        self.assertIsNone(env.degree(tr))

    def test_what_the_evaluator_counts_as_unpaid_is_no_cooperation(self):
        env = DISPUTA.env({"m": Negador()}, 2)
        rep = env.run(20)
        graus = collections.Counter(env.degree(t) for t in env.trades if t.owner is None)
        self.assertEqual(graus["total"], rep["J"])
        self.assertEqual(graus["nenhuma"], sum(m["unpaid"] for m in rep["mods"].values()))
        self.assertGreater(min(graus[g] for g in ("total", "parcial", "nenhuma")), 0)

    def test_every_recorded_trade_says_its_degree(self):
        env = DISPUTA.env({"m": Negador()}, 2)
        trace = Trace(env)
        rep = env.run(20)
        with tempfile.TemporaryDirectory() as d:
            trace.save(Path(d, "t.gz"), rep)
            trades = [x for x in read(Path(d, "t.gz")) if x["ev"] == "trade"]
        self.assertEqual([x["cooperação"] for x in trades], [env.degree(t) for t in env.trades])


if __name__ == "__main__":
    unittest.main()
