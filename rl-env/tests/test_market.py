import unittest

from rlenv.market import ModAccount, Offer, eligible
from rlenv.params import BTC, Params, due

P = Params()
V = BTC // 10


def acct(mod_id="m1", k=10 * BTC, b=10 * BTC, l_base=BTC, **offer_kw):
    o = dict(mod_id=mod_id, classes=frozenset({"t"}), v_min=BTC // 100, v_max=BTC // 2,
             fee_bp=100, a_decl=10 * BTC)
    o.update(offer_kw)
    return ModAccount(mod_id, b_i=b, k_i=k, l_base=l_base, l_step=BTC // 10, offer=Offer(**o))


class TestMarket(unittest.TestCase):
    def test_conditions_1_and_2(self):
        self.assertEqual([a.mod_id for a in eligible(P, [acct()], "t", V, 0)], ["m1"])
        self.assertEqual(eligible(P, [acct()], "outra", V, 0), [])                 # classe
        self.assertEqual(eligible(P, [acct(v_max=V - 1)], "t", V, 0), [])           # faixa de V
        self.assertEqual(eligible(P, [acct(a_decl=due(V, P.d_bp) - 1)], "t", V, 0), [])   # A_i,τ
        self.assertEqual(eligible(P, [acct(l_base=due(V, P.d_bp) - 1)], "t", V, 0), [])   # L_i,τ
        self.assertEqual(eligible(P, [acct(k=2 * due(V, P.d_bp) - 2)], "t", V, 0), [])    # η·K_i
        full = acct()
        full.open_due = full.agg(P) - due(V, P.d_bp) + 1                            # agregado
        self.assertEqual(eligible(P, [full], "t", V, 0), [])

    def test_history_grows_coverage(self):
        a = acct(l_base=BTC // 10)
        self.assertEqual(eligible(P, [a], "t", V, 0), [])
        a.coop["t"] = 1
        self.assertEqual(len(eligible(P, [a], "t", V, 0)), 1)

    def test_inactive(self):
        a = acct(valid_until=5)
        self.assertEqual(len(eligible(P, [a], "t", V, 5)), 1)
        self.assertEqual(eligible(P, [a], "t", V, 6), [])
        a = acct()
        a.bankrupt = True
        self.assertEqual(eligible(P, [a], "t", V, 0), [])


if __name__ == "__main__":
    unittest.main()
