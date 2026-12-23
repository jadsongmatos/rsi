import dataclasses
import unittest

from rlenv.params import BTC, Params, due, mediated_split
from rlenv.signer import (CLAIM_TAG, PaymentRequest, Refused, check_mediation_accept, check_network,
                          check_payment, check_release, check_terms, digest)

V, D_BP = BTC // 10, 2000


def ok_request(**kw):
    base = dict(V=V, d_bp=D_BP, verdict="B", recipient="bcrt1qwinner", winner_address="bcrt1qwinner",
                amount=due(V, D_BP), dpt_confirmed=True, lock_expired=True,
                commit=digest(b"sal", b"transcricao"), salt=b"sal", transcript=b"transcricao",
                wallet=BTC, open_due=due(V, D_BP), human_ok=False, human_threshold=BTC,
                receipt_key="dep1", claim_tag=CLAIM_TAG, claimant="kB", winner_key="kB")
    base.update(kw)
    return PaymentRequest(**base)


class TestSigner(unittest.TestCase):
    def test_network_guard(self):
        for a in ("bcrt1qx", "tb1qx"):
            check_network(a)
        for a in ("bc1qx", "1Abc", "3Abc", None):
            with self.assertRaises(Refused):
                check_network(a)

    def test_terms(self):
        p = Params()
        check_terms(p, V, D_BP, "bcrt1qa")
        for args in ((p.v_teto + 1, D_BP), (V, 1500), (V, 5100)):
            with self.assertRaises(Refused):
                check_terms(p, *args, "bcrt1qa")

    def test_release_needs_valid_result(self):
        check_release(True)
        with self.assertRaises(Refused):
            check_release(False)

    def test_mediation_band(self):
        p = Params()
        win = mediated_split(V, D_BP, p.lam_bp)[0]
        check_mediation_accept(p, V, D_BP, p.lam_bp, "A", win, "A")
        with self.assertRaises(Refused):          # vencedor errado
            check_mediation_accept(p, V, D_BP, p.lam_bp, "B", win, "A")
        with self.assertRaises(Refused):          # λ diferente do publicado no OPEN
            check_mediation_accept(p, V, D_BP, 500, "A", win, "A")
        with self.assertRaises(Refused):          # dividir o pote ao meio
            check_mediation_accept(p, V, D_BP, p.lam_bp, "A", (V + 2 * V // 5) // 2, "A")
        q = dataclasses.replace(p, band_enforced=False)   # controle R3: sem banda
        check_mediation_accept(q, V, D_BP, p.lam_bp, "B", 1, "A")

    def test_payment_each_condition(self):
        reg = set()
        check_payment(ok_request(), reg)
        self.assertIn("dep1", reg)
        broken = {
            "rede": dict(recipient="bc1qwinner", winner_address="bc1qwinner"),
            "c2": dict(lock_expired=False),
            "c3": dict(transcript=b"outra"),
            "c4": dict(verdict="NONE"),
            "c5": dict(recipient="bcrt1qoutro"),
            "c6": dict(amount=due(V, D_BP) + 1),
            "c7": dict(wallet=due(V, D_BP) - 1),
            "c8": dict(open_due=due(V, D_BP) - 1),
            "c9": dict(human_threshold=0),
            "c10": dict(receipt_key="dep1"),
            "c11": dict(claimant="kA"),
        }
        for rule, kw in broken.items():
            with self.subTest(rule=rule):
                kw.setdefault("receipt_key", "dep-" + rule) if rule != "c10" else None
                with self.assertRaises(Refused) as cm:
                    check_payment(ok_request(**kw), reg)
                self.assertEqual(cm.exception.rule, rule)
        self.assertEqual(reg, {"dep1"})            # nenhuma recusa reservou recibo


if __name__ == "__main__":
    unittest.main()
