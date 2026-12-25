import dataclasses
import math
import unittest

from rlenv.env import Env
from rlenv.market import ModAccount
from rlenv.moderators import V0, Caloteiro, Impenitente, Negador, Oportunista, Preguicoso
from rlenv.params import BP, BTC, Params, due, trusts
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
        return BTC if me.burned else 0


class NegaUma(V0):
    """Trai a primeira vítima e depois cumpre tudo."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.nega = True

    def charges(self, me):
        return self.cobra                                          # o teste diz quando ele cobra

    cobra = False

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


def contrata(env, u=U, c=C):
    """Duas partes escolhem moderador para uma tarefa que vale u a A e custa c a B; None se ninguém lhes serve."""
    return env.match(env.new_task(V=V, u_A=u, c_B=c), Trader(), Trader())


def coopera(env, acc, n=1, **kw):
    """n trades que terminam em (C, C), com a oferta que ele publica agora."""
    env._renew_offers()
    trs = [contrata(env, **kw) for _ in range(n)]
    env.run(env.height)
    return trs


def quantas(ganho, traições=1):
    """T19c, em forma fechada: de quantas cooperações de graça precisa quem ganha `ganho` com o trade."""
    return max(0, math.ceil((traições + 1) * D / ganho) - 1)


def ganho(env, acc, u=U, c=C):
    """O que o lado que ganha menos leva deste trade, com a taxa que ele cobra."""
    task = env.new_task(V=V, u_A=u, c_B=c)
    return min(Trader().score(env.tview(r, task, acc)) for r in "AB")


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
                    self.assertEqual((acc.burned, acc.coop), (True, {}))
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
            self.assertEqual((acc.burned, env.log.count("rep_burned")), (False, 0))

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


class TestTrust(unittest.TestCase):
    """Quantas cooperações de graça bastam ninguém fixou: cada pessoa decide pelo log quando volta a pagar (T19c)."""

    def test_who_never_betrayed_needs_nothing(self):
        self.assertTrue(trusts(0, 0, 1, BTC))

    def test_the_expected_gain_must_cover_the_expected_loss(self):
        for b in (1, 2, 3):
            for share in (.05, .2, .5, 1):
                gain = int(D * share)
                n = quantas(gain, b)
                self.assertTrue(trusts(b, n, gain, D))
                self.assertFalse(n and trusts(b, n - 1, gain, D))

    def test_who_gains_little_waits_longer_and_more_betrayals_cost_more(self):
        need = [[quantas(int(V * x), b) for x in (1, .5, .2, .1, .05)] for b in (1, 2, 3)]
        self.assertEqual(need[0], [2, 4, 12, 24, 49])
        for a, b in zip(need, need[1:]):
            self.assertTrue(all(x < y for x, y in zip(a, b)))


class TestBurnedReputation(unittest.TestCase):
    """Dinheiro não recupera reputação; trabalho de graça, sim, e quanto depende de cada pessoa (§8.3, T19c)."""

    def test_no_one_hires_him_for_pay(self):
        env, acc = queimado(Impenitente())
        env._renew_offers()
        self.assertGreater(acc.offer.fee(V), 0)
        self.assertIsNone(contrata(env))
        p = env.add_pair(env.new_task(V=V, u_A=U, c_B=C), Trader(), Trader(), True, False)
        self.assertIsNone(env.send_intake(p, "A"))                 # nem para recrutar, se cobra F_intake

    def test_he_may_work_for_free(self):
        env, acc = queimado()
        env._renew_offers()
        self.assertEqual((acc.offer.fee(V), acc.offer.f_intake), (0, 0))
        self.assertIs(contrata(env).acc, acc)
        p = env.add_pair(env.new_task(V=V, u_A=U, c_B=C), Trader(), Trader(), True, False)
        self.assertIs(env.send_intake(p, "A"), acc)

    def test_money_does_not_buy_it_back(self):
        env, acc = queimado(CompraDeVolta())
        before = acc.k_i, acc.b_i
        env._renew_offers()
        self.assertEqual((acc.k_i, acc.b_i, acc.burned), (*before, True))
        self.assertEqual([e[3]["rule"] for e in env.log.events if e[1] == "signer_refused"], ["reputacao"])

    def test_free_work_convinces_each_person_at_a_different_time(self):
        """Quem ganha muito com o trade volta a pagar antes de quem ganha pouco."""
        env, acc = queimado()
        pol, got = env.pol_of["m"], {}
        for n in range(30):
            pol.cobra = True
            env._renew_offers()
            for name, u, c in (("muito", 3 * V, V // 10), ("pouco", U, C)):
                if name not in got and all(env.trusts(r, Trader(), env.new_task(V=V, u_A=u, c_B=c), acc) for r in "AB"):
                    got[name] = n, quantas(ganho(env, acc, u, c))
            pol.cobra = False
            coopera(env, acc, u=1.01 * V, c=.99 * V)               # quem ganha quase nada só o quer de graça
        self.assertEqual(env.log.stats["m"].free_since, 30)
        for name, (n, need) in got.items():
            self.assertEqual(n, need, name)
        self.assertLess(got["muito"][0], got["pouco"][0])

    def test_work_for_who_does_not_trust_him_is_not_gain(self):
        """A cooperação entre os outros existiu, e refaz o histórico; no ganho dele não soma."""
        env, acc = queimado()
        coopera(env, acc, 3)
        rep = env.report()
        self.assertEqual((rep["gt"], rep["J"], rep["mods"]["m"]["cc"]), (3, 3.0, 3))
        self.assertEqual((rep["mods"]["m"]["G"], rep["mods"]["m"]["gt"], rep["mods"]["m"]["free_work"]), (-1.0, -1, 3))
        self.assertEqual(acc.coop, {env.tau: 3})

    def test_work_for_who_would_pay_him_is_gain_even_for_free(self):
        env, acc = queimado()
        env.log.stats["m"].free_since = quantas(ganho(env, acc))
        tr, = coopera(env, acc)
        self.assertEqual((tr.offer.fee(V), env.G["m"], env.gt_of["m"], env.log.stats["m"].free_work), (0, 0.0, 0, 1))

    def test_someone_paying_him_again_is_what_ends_it(self):
        """O log mostra quantas foram, e daí em diante ele pode queimar lastro."""
        env, acc = queimado()
        env._renew_offers()
        need = quantas(ganho(env, acc) - V // 200)            # com a taxa de 1 %, meio por cento de cada lado
        coopera(env, acc, need)
        env.pol_of["m"].cobra = True
        self.assertTrue(acc.burned)
        tr, = coopera(env, acc)
        self.assertGreater(tr.offer.fee(V), 0)
        self.assertEqual((acc.burned, env.log.stats["m"].redeemed, env.G["m"]), (False, 1, 0.0))
        self.assertEqual([e[3]["free"] for e in env.log.events if e[1] == "redeemed"], [need])
        self.assertEqual(env.report()["mods"]["m"]["until_paid"], [need])
        self.assertEqual(env.log.stats["m"].rep_burned, 1)         # a traição continua no log

    def test_paid_work_does_not_convince_anyone(self):
        """O trade que ele já tinha aberto, com a taxa paga, soma no ganho e não conta como trabalho de graça."""
        env, acc = market(NegaUma())
        env.pol_of["m"].cobra = True
        env._renew_offers()
        dispute(env, acc)
        env.at(5 * P.t_b, env.open, env.new_task(V=V, u_A=U, c_B=C), Trader(), Trader(), acc)
        env.run(0)
        self.assertEqual([k for _, k, _, _ in env.log.events if k in ("betrayed", "cc")], ["betrayed", "cc"])
        self.assertEqual((env.G["m"], acc.burned, env.log.stats["m"].free_since), (0.0, True, 0))

    def test_only_what_he_opened_after_the_betrayal_counts(self):
        """Quem o contratou antes ainda confiava nele: nem o de graça convence, nem o pago recupera a reputação."""
        for charges in (False, True):
            env, acc = market(NegaUma())
            env.pol_of["m"].cobra = charges
            env._renew_offers()
            for _ in range(3):
                env.open(env.new_task(V=V, u_A=U, c_B=C), Trader(), Trader(), acc)
            env.burn_reputation(acc)
            env.run(0)
            s = env.log.stats["m"]
            self.assertEqual((env.G["m"], s.cc, s.free_since, s.redeemed, acc.burned), (3.0, 3, 0, 0, True))

    def test_betraying_who_paid_him_again_burns_it_again(self):
        """O trade pago que estava aberto quando ele traiu de novo não o absolve."""
        env, acc = queimado()
        env.log.stats["m"].free_since = 99
        env.pol_of["m"].cobra = True
        env._renew_offers()
        tr = contrata(env)
        self.assertGreater(tr.offer.fee(V), 0)
        env.burn_reputation(acc)
        env.run(env.height)
        self.assertEqual((tr.outcome, acc.burned, env.log.stats["m"].redeemed), ("CC", True, 0))

    def test_betraying_again_starts_over(self):
        """O que ele fez de graça antes não vale mais, e agora são duas traições."""
        env, acc = queimado()
        coopera(env, acc, 7)
        env.pol_of["m"].nega = True
        dispute(env, acc)
        env.run(env.height)
        s = env.log.stats["m"]
        self.assertEqual((s.rep_burned, s.free_since, s.free_work, acc.burned), (2, 0, 7, True))
        self.assertGreater(quantas(ganho(env, acc), 2), quantas(ganho(env, acc), 1))

    def test_no_bonus_while_they_do_not_trust_him(self):
        """Nem o bônus de quem ele recrutou; a comissão está em test_forward."""
        class Generoso(Trader):
            def bonus(self, cap):
                return cap
        for burned, paid in ((True, 0), (False, 2)):
            env, acc = market(V0())
            if burned:
                env.burn_reputation(acc)
            env._renew_offers()
            p = env.add_pair(env.new_task(V=V, u_A=U, c_B=C), Generoso(), Generoso(), False, False)
            env.propose(p, acc)
            env.run(0)
            self.assertEqual(env.log.stats["m"].bonus_paid, paid)
            self.assertEqual((env.G["m"], env.log.stats["m"].free_since), (0.0, 2) if burned else (2.0, 0))

    def test_a_fee_kept_before_is_paid_work(self):
        """Ele recrutou por uma F_intake paga antes e moderou de graça: só a moderação é trabalho de graça."""
        env, acc = market(V0())
        p = env.add_pair(env.new_task(V=V, u_A=U, c_B=C), Trader(), Trader(), True, False)
        env.send_intake(p, "A")
        env.burn_reputation(acc)
        env._renew_offers()
        env.propose(p, acc)
        env.run(0)
        self.assertEqual((env.G["m"], env.G_rec["m"], env.log.stats["m"].free_since), (0.5, 0.5, 1))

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
        self.assertEqual((env.log.stats["m"].retaliated, env.log.count("rep_burned"), acc.burned), (1, 0, False))

    def test_the_model_sees_what_the_others_see(self):
        env, acc = queimado()
        coopera(env, acc, 2)
        me = env.me(acc)
        self.assertEqual((me.burned, me.stats.rep_burned, me.stats.free_since), (True, 1, 2))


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
        self.assertTrue(acc.burned)
        m, *_ = self.kept(self.Rejeita())
        self.assertEqual((m["refund_refused"], m["betrayed"], m["G"]), (0, 0, 0.0))

    def test_a_free_request_owes_nothing(self):
        m, *_ = self.kept(self.RejeitaEFica(f_intake=0))
        self.assertEqual((m["betrayed"], m["G"]), (0, 0.0))

    def test_the_log_keeps_every_betrayal(self):
        """Trabalho de graça convence as pessoas, mas não apaga do log a F_intake retida nem a vítima sem pagamento."""
        _, acc, env = self.kept(self.RejeitaEFica())
        s = env.log.stats["m"]
        self.assertEqual((s.refund_hat(), s.sigma_hat()), (1 / 3, 0.5))
        s.free_since = 50
        env.pol_of["m"].f_intake = 0
        coopera(env, acc)
        self.assertEqual((s.free_since, s.refund_hat(), s.sigma_hat()), (51, 1 / 3, 0.5))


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
