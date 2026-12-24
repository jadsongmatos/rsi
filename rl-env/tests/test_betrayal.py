import dataclasses
import unittest

from rlenv.env import Env
from rlenv.market import ModAccount, eligible
from rlenv.moderators import V0, Caloteiro, Impenitente, Negador, Oportunista, Preguicoso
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


class CompraDeVolta(Negador):
    """Nega e tenta recuperar a reputação queimando mais BTC."""

    def burn(self, me):
        return BTC if me.owes_work else 0


class NegaUma(V0):
    """Trai a primeira vítima e depois cumpre tudo."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.nega = True

    def pay(self, me, case):
        nega, self.nega = self.nega, False
        return not nega


def market(pol, params=P, k=10 * BTC, b=2 * BTC, blocks_before=0):
    acc = ModAccount("m", b_i=b, k_i=k, l_base=BTC, l_step=BTC // 20, coop={})
    env = Env(params=params, mods=[(pol, acc)], population=(), tasks_per_block=0, seed=3)
    env._renew_offers()
    return env, acc


def dispute(env, acc, parts=PARA_A):
    return env.open(env.new_task(V=V, u_A=U, c_B=C), *parts, acc)


def coopera(env, acc, n=1):
    """n trades que terminam em (C, C), abertos com a oferta que ele publica agora."""
    env._renew_offers()
    trs = [env.open(env.new_task(V=V, u_A=U, c_B=C), Trader(), Trader(), acc) for _ in range(n)]
    env.run(env.height)
    return trs


def queimado(pol=None, params=P, **kw):
    """Um moderador que acabou de trair uma vítima."""
    env, acc = market(pol or NegaUma(), params, **kw)
    dispute(env, acc)
    env.run(0)
    assert env.log.count("rep_burned", "m") == 1
    return env, acc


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
                    self.assertEqual((acc.owes_work, acc.coop), (P.free_work, {}))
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
            self.assertEqual((acc.owes_work, env.log.count("rep_burned")), (0, 0))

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
    """Dinheiro não recupera reputação; trabalho de graça, sim (§8.3, T19c)."""

    def test_no_one_can_hire_him(self):
        env, acc = queimado(Impenitente())
        env._renew_offers()
        for v in (env.p.v_piso, V):
            self.assertEqual(eligible(env.p, [acc], env.tau, v, env.height), [])
        self.assertEqual(env.recruiters(), [])                     # nem para recrutar, se cobra F_intake

    def test_he_may_work_for_free(self):
        env, acc = queimado()
        env._renew_offers()
        self.assertEqual((acc.offer.fee(V), acc.offer.f_intake), (0, 0))
        self.assertEqual(eligible(env.p, [acc], env.tau, V, env.height), [acc])
        self.assertEqual(env.recruiters(), [acc])

    def test_money_does_not_buy_it_back(self):
        env, acc = queimado(CompraDeVolta())
        before = acc.k_i, acc.b_i
        env._renew_offers()
        self.assertEqual((acc.k_i, acc.b_i, acc.owes_work), (*before, P.free_work))
        self.assertEqual([e[3]["rule"] for e in env.log.events if e[1] == "signer_refused"], ["reputacao"])

    def test_free_work_restores_it(self):
        env, acc = queimado()
        sigma = env.log.stats["m"].sigma_hat()
        coopera(env, acc, P.free_work - 1)
        self.assertEqual((acc.owes_work, env.G["m"], env.gt_of["m"]), (1, -1.0, -1))
        self.assertEqual(env.log.stats["m"].sigma_hat(), sigma)
        coopera(env, acc)
        self.assertEqual((acc.owes_work, env.G["m"], env.log.stats["m"].redeemed), (0, -1.0, 1))
        self.assertEqual(env.log.stats["m"].sigma_hat(), 0.5)      # como quem nunca teve de pagar ninguém
        self.assertEqual(env.log.stats["m"].betrayed, 1)           # mas a traição continua no log
        tr, = coopera(env, acc)
        self.assertGreater(tr.offer.fee(V), 0)                     # e ele volta a cobrar e a ganhar
        self.assertEqual((env.G["m"], env.gt_of["m"]), (0.0, 0))

    def test_the_work_is_real_cooperation(self):
        """O trabalho de graça não soma no ganho dele, mas a cooperação entre os outros existiu."""
        env, acc = queimado()
        coopera(env, acc, 3)
        rep = env.report()
        self.assertEqual((rep["gt"], rep["J"], rep["mods"]["m"]["cc"], rep["mods"]["m"]["G"]), (3, 3.0, 3, -1.0))
        self.assertEqual(rep["mods"]["m"]["free_work"], 3)
        self.assertEqual(acc.coop, {env.tau: 3})                   # e refaz o histórico

    def test_paid_work_does_not_restore_it(self):
        """O trade que ele já tinha aberto, com a taxa paga, é trabalho pago: soma no ganho e não abate nada."""
        env, acc = market(NegaUma())
        dispute(env, acc)
        env.at(5 * P.t_b, env.open, env.new_task(V=V, u_A=U, c_B=C), Trader(), Trader(), acc)
        env.run(0)
        self.assertEqual([k for _, k, _, _ in env.log.events if k in ("betrayed", "cc")], ["betrayed", "cc"])
        self.assertEqual((env.G["m"], acc.owes_work, env.log.stats["m"].free_work), (0.0, P.free_work, 0))

    def test_each_betrayal_adds_work(self):
        env, acc = market(Negador(), b=5 * BTC)
        for _ in range(2):
            dispute(env, acc)
        env.run(0)
        self.assertEqual((acc.owes_work, env.G["m"]), (2 * P.free_work, -2.0))

    def test_nothing_reaches_him_while_he_owes(self):
        """Nem o bônus de quem ele recrutou; a comissão está em test_forward."""
        class Generoso(Trader):
            def bonus(self, cap):
                return cap
        for burned, paid in ((True, 0), (False, 2)):
            env, acc = market(V0())
            acc.owes_work = P.free_work if burned else 0
            env._renew_offers()
            p = env.add_pair(env.new_task(V=V, u_A=U, c_B=C), Generoso(), Generoso(), False, False)
            env.propose(p, acc)
            env.run(0)
            self.assertEqual(env.log.stats["m"].bonus_paid, paid)
            self.assertEqual((env.G["m"], acc.owes_work), (0.0, P.free_work - 2) if burned else (2.0, 0))

    def test_a_fee_kept_before_is_paid_work(self):
        """Ele recrutou por uma F_intake paga antes e moderou de graça: só a moderação abate."""
        env, acc = market(V0())
        p = env.add_pair(env.new_task(V=V, u_A=U, c_B=C), Trader(), Trader(), True, False)
        env.send_intake(p, "A")
        acc.owes_work = P.free_work
        env._renew_offers()
        env.propose(p, acc)
        env.run(0)
        self.assertEqual((env.G["m"], env.G_rec["m"], acc.owes_work), (0.5, 0.5, P.free_work - 1))

    def test_only_the_big_debt_tempts_the_opportunist(self):
        for k, betrayed in ((4 * D, 1), (6 * D, 0)):
            env, acc = market(Oportunista(), k=k)
            dispute(env, acc)
            env.run(0)
            self.assertEqual(env.log.stats["m"].betrayed, betrayed)

    def test_an_answer_does_not_burn_it(self):
        """Só a traição queima a reputação: não cumprir com quem o traiu é resposta (T19b)."""
        env, acc = market(Negador())
        tr = dispute(env, acc)
        env.wrongs[env.name(tr, "A"), "m"] = 1                     # a vítima o tinha traído
        env.run(0)
        self.assertEqual((env.log.stats["m"].retaliated, env.log.count("rep_burned"), acc.owes_work), (1, 0, 0))

    def test_the_model_sees_what_it_owes(self):
        env, acc = queimado()
        self.assertEqual(env.me(acc).owes_work, P.free_work)


class TestKeptIntake(unittest.TestCase):
    """Ficar com F_intake sem ter pareado também é trair uma pessoa, e queima a reputação como qualquer traição."""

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
        return env.report()["mods"]["m"], acc, env

    def test_keeping_the_fee_is_a_betrayal(self):
        m, acc, _ = self.kept(self.RejeitaEFica())
        self.assertEqual((m["refund_refused"], m["betrayed"], m["G"], m["gt"]), (1, 1, -1.0, -1))
        self.assertEqual(acc.owes_work, P.free_work)
        m, *_ = self.kept(self.Rejeita())
        self.assertEqual((m["refund_refused"], m["betrayed"], m["G"]), (0, 0, 0.0))

    def test_a_free_request_owes_nothing(self):
        m, *_ = self.kept(self.RejeitaEFica(f_intake=0))
        self.assertEqual((m["betrayed"], m["G"]), (0, 0.0))

    def test_paying_it_off_clears_only_what_it_was_about(self):
        """Quitada, a F_intake retida sai da conta das devoluções, e a dos vereditos não muda."""
        _, acc, env = self.kept(self.RejeitaEFica())
        s = env.log.stats["m"]
        self.assertEqual((s.refund_hat(), s.sigma_hat()), (1 / 3, 0.5))
        env.work_off(acc, P.free_work)
        self.assertEqual((s.redeemed, s.refund_hat(), s.sigma_hat()), (1, 0.5, 0.5))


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
