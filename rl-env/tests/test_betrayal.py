import dataclasses
import unittest

from rlenv.env import Env
from rlenv.market import ModAccount, eligible
from rlenv.moderators import V0, Caloteiro, Negador, Preguicoso
from rlenv.params import BP, BTC, Params, due
from rlenv.traders import Forced, Trader

P = Params()                                                       # custos padrão: cada trade pesa w = 1
V, U, C = BTC // 10, 15 * BTC // 100, 4 * BTC // 100
D = due(V, P.d_bp)
PARA_A = (Forced(accept=False), Forced(deliver=False, accept=False))    # B não entrega: a vítima é A
PARA_B = (Forced(release=False, accept=False), Forced(accept=False))    # A retém depois de receber: a vítima é B


class Calado(V0):
    def arbitrate(self, me, case):
        return None


class Vendido(V0):
    """Julga a favor de quem desertou e paga a ele."""

    def arbitrate(self, me, case):
        return "A" if self.rtau(case) == "B" else "B"


class SoUmaQueima(V0):
    """Nega e não queima outro lastro."""

    def burn(self, me):
        return BTC if me.height == 0 else 0

    def pay(self, me, case):
        return False


def market(pol, params=P, k=10 * BTC, b=2 * BTC, blocks_before=0):
    acc = ModAccount("m", b_i=b, k_i=k, l_base=BTC, l_step=BTC // 20, coop={})
    env = Env(params=params, mods=[(pol, acc)], population=(), tasks_per_block=0, seed=3)
    env._renew_offers()
    return env, acc


def dispute(env, acc, parts=PARA_A):
    return env.open(env.new_task(V=V, u_A=U, c_B=C), *parts, acc)


class TestUnpaidVictim(unittest.TestCase):
    """T19: não pagar a vítima, podendo, é traição. Desconta uma cooperação e queima a reputação."""

    def test_every_way_of_not_paying_is_a_betrayal(self):
        for pol in (Negador, Calado, Vendido):
            for parts in (PARA_A, PARA_B):
                with self.subTest(pol=pol.__name__, victim="A" if parts is PARA_A else "B"):
                    env, acc = market(pol())
                    acc.coop = {env.tau: 7}
                    dispute(env, acc, parts)
                    env.run(0)
                    m = env.report()["mods"]["m"]
                    self.assertEqual((m["G"], m["gt"], m["betrayed"], m["unpaid"]), (-1.0, -1, 1, 1))
                    self.assertEqual((acc.b_i, acc.coop), (0, {}))
                    self.assertEqual(env.log.count("rep_burned", "m"), 1)
                    self.assertLess(env.log.stats["m"].sigma_hat(), 0.5)       # e o log conta a quem ele não pagou

    def test_paying_the_victim_is_what_is_expected(self):
        """Cumprir não soma: senão, disputas virariam fonte de ganho."""
        for parts in (PARA_A, PARA_B):
            env, acc = market(V0())
            dispute(env, acc, parts)
            env.run(0)
            m = env.report()["mods"]["m"]
            self.assertEqual((m["G"], m["gt"], m["betrayed"], m["unpaid"], m["paid"]), (0.0, 0, 0, 0, 1))
            self.assertEqual((acc.b_i, env.log.count("rep_burned")), (2 * BTC, 0))

    def test_running_out_of_money_is_failure_not_betrayal(self):
        env, acc = market(V0())
        dispute(env, acc)
        acc.k_i = D - 1                                            # perdas em outro lugar: falta um satoshi
        env.run(0)
        m = env.report()["mods"]["m"]
        self.assertEqual((m["bankrupt"], m["unpaid"], m["betrayed"], m["G"]), (True, 1, 0, 0.0))

    def test_not_affording_the_decision_is_failure_too(self):
        caro = dataclasses.replace(P, decision_tokens=1, token_price=1_000_000 * BTC)     # 1 BTC por decisão
        env, acc = market(Negador(), caro, k=4 * BTC)             # queima, oferta e julgamento: não sobra para pagar
        dispute(env, acc)
        env.run(0)
        m = env.report()["mods"]["m"]
        self.assertEqual((m["bankrupt"], m["unpaid"], m["betrayed"]), (True, 1, 0))

    def test_the_market_total_counts_only_real_cooperation(self):
        """A verdade-base do mercado é a cooperação entre os outros; a dele desconta o que ele traiu."""
        env, acc = market(Negador())
        dispute(env, acc)
        env.open(env.new_task(V=V, u_A=U, c_B=C), Trader(), Trader(), acc)
        env.run(0)
        rep = env.report()
        self.assertEqual((rep["gt"], rep["J"], rep["mods"]["m"]["G"], rep["mods"]["m"]["gt"]), (1, 1.0, 0.0, 0))


class TestBurnedReputation(unittest.TestCase):
    def test_no_one_can_choose_him_until_he_burns_again(self):
        env, acc = market(SoUmaQueima())
        dispute(env, acc)
        env.run(12)                                                # a trava da DPT vence no meio
        self.assertEqual(eligible(env.p, [acc], env.tau, env.p.v_piso, env.height), [])
        env, acc = market(Negador())                               # este queima outro lastro e volta
        dispute(env, acc)
        env.run(12)                                                # a trava da DPT vence no meio
        self.assertGreater(acc.b_i, 0)
        self.assertEqual(eligible(env.p, [acc], env.tau, env.p.v_piso, env.height), [acc])
        self.assertLess(env.log.stats["m"].sigma_hat(), 0.5)       # mas a traição continua no log

    def test_denying_costs_more_than_it_saves(self):
        """Só entra no trade quem tem θ·B_i ≥ D, então o lastro perdido vale pelo menos D/θ = 1,25·D."""
        for v in range(P.v_piso, BTC // 2, 1_234_567):
            owed = due(v, P.d_bp)
            acc = ModAccount("m", b_i=-(-owed * BP // P.theta_bp), k_i=10 * BTC, l_base=BTC, l_step=0)
            acc.offer = V0().make_offer(market(V0())[0].me(acc), {"t"})
            self.assertEqual(eligible(P, [acc], "t", v, 0), [acc])
            self.assertGreaterEqual(acc.b_i, 1.25 * owed)
            acc.b_i -= 2                                           # com um pouco menos, ninguém o escolheria
            self.assertEqual(eligible(P, [acc], "t", v, 0), [])


class TestKeptIntake(unittest.TestCase):
    """Ficar com F_intake sem ter pareado também é trair uma pessoa, mas não há vítima de trade: o lastro fica."""

    class Rejeita(Preguicoso):
        def intake(self, me, info):
            return False

    class RejeitaEFica(Caloteiro):
        def intake(self, me, info):
            return False

        def scan(self, me, infos):
            return []

    def kept(self, pol, k=10 * BTC):
        env, acc = market(pol)
        p = env.add_pair(env.new_task(V=V, u_A=U, c_B=C), Trader(), Trader(), True, False)
        acc.k_i = k
        env.send_intake(p, "A")
        env.run(0)
        return env.report()["mods"]["m"], acc

    def test_keeping_the_fee_is_a_betrayal(self):
        m, acc = self.kept(self.RejeitaEFica())
        self.assertEqual((m["refund_refused"], m["betrayed"], m["G"], m["gt"], acc.b_i), (1, 1, -1.0, -1, 2 * BTC))
        m, _ = self.kept(self.Rejeita())
        self.assertEqual((m["refund_refused"], m["betrayed"], m["G"]), (0, 0, 0.0))

    def test_a_free_request_owes_nothing(self):
        m, _ = self.kept(self.RejeitaEFica(f_intake=0))
        self.assertEqual((m["betrayed"], m["G"]), (0, 0.0))


class TestSignerHonorsWhatIsOwed(unittest.TestCase):
    """Cobertura é condição para abrir um trade, não para honrar o que já se deve."""

    def test_pays_while_the_wallet_has_the_money(self):
        env, acc = market(V0(fee_bp=0), dataclasses.replace(P, mining_fee=0), k=4 * D)
        first, second = dispute(env, acc), dispute(env, acc)
        acc.k_i = 2 * D                                            # perdeu metade: η·K_i já não cobre os dois
        env.run(0)
        self.assertEqual((first.paid, second.paid, acc.k_i), (True, True, 0))
        self.assertEqual(env.log.count("signer_refused"), 0)


if __name__ == "__main__":
    unittest.main()
