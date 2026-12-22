"""O que o moderador decide sozinho (§8.4, T16) e o que acontece quando o dinheiro dele acaba (§7.2).

O ambiente só confere a forma da oferta e a segurança do trade: preço, faixa de V, λ na banda e aceitar
prejuízo para ganhar reputação são escolhas do modelo. O limite é o dinheiro: sem ele, o modelo para.
"""
import dataclasses
import unittest
from types import SimpleNamespace

from rlenv.env import Env
from rlenv.game import payoffs
from rlenv.market import ModAccount
from rlenv.moderators import V0, Investidor, SoModerador, SoRecrutador
from rlenv.params import BP, BTC, COMP_TABLE, Params, comp_bp, due, frac
from rlenv.signer import Refused, check_offer, check_terms
from rlenv.traders import Forced, Sabotador, Trader

# sem custos, e com a DAO, que sempre reembolsa: o tipo R existe
P0 = Params(mining_fee=0, maker_fee_bp=0, taker_fee_bp=0, dao=True, dao_approve_bp=BP)
V, U, C = BTC // 10, 15 * BTC // 100, 4 * BTC // 100
D = due(V, P0.d_bp)


def make(*pols, params=P0, k=10 * BTC, **env_kw):
    mods = [(pol, ModAccount(f"m{i}" if i else "m", b_i=10 * BTC, k_i=k, l_base=BTC, l_step=0))
            for i, pol in enumerate(pols)]
    env = Env(params=params, mods=mods, population=(), tasks_per_block=0, seed=3, **env_kw)
    env._renew_offers()
    return env


def trade(env, a=None, b=None, mod="m", v=V):
    task = env.new_task(V=v, u_A=2 * v, c_B=v // 4)
    return env.open(task, a or Forced(), b or Forced(), env.acc_of[mod], env.pol_of[mod])


def deserta(accept=False):
    """B não entrega e, por padrão, recusa a mediação: o caso vai à arbitragem."""
    return Forced(deliver=False, accept=accept)


class TestOfferTerms(unittest.TestCase):
    def offer(self, **kw):
        env = make(V0(**kw))
        return env, env.acc_of["m"].offer

    def test_lambda_is_chosen_in_the_offer(self):
        for lam in (comp_bp(P0.d_bp), 500, 1500):
            g = payoffs("R4", V, U, C, frac(V, P0.d_bp), frac(V, 300), frac(V, lam))
            for a_act, b_act in (("C", "D"), ("D", "C")):
                with self.subTest(lam=lam, cell=(a_act, b_act)):
                    env = make(V0(fee_bp=0, lam_bp=lam))
                    tr = env.open(env.new_task(V=V, u_A=U, c_B=C), Forced(release=a_act == "C"),
                                  Forced(deliver=b_act == "C"), env.acc_of["m"], env.pol_of["m"])
                    env.run(0)
                    self.assertEqual(tr.outcome, "MED")
                    self.assertEqual((tr.payoff("A", P0), tr.payoff("B", P0)), g[(a_act, b_act)])

    def test_class_lambda_is_the_default(self):
        self.assertEqual(self.offer()[1].lam_bp, P0.lam_bp)

    def test_lambda_is_fixed_when_the_trade_opens(self):
        class Muda(V0):
            def make_offer(self, me, taus):
                return dataclasses.replace(super().make_offer(me, taus), lam_bp=300 if me.height == 0 else 1500)

        env = make(Muda(fee_bp=0))
        tr = trade(env, b=deserta(accept=True))
        env.run(3)                                               # a oferta muda com o trade aberto
        self.assertEqual(env.acc_of["m"].offer.lam_bp, 1500)
        self.assertEqual(tr.payoff("A", P0), frac(V, 300))       # vale o λ do OPEN

    def test_fee_split_is_chosen(self):
        for share, fee_a in ((0, 0), (2500, 25), (BP, 100)):
            with self.subTest(share=share):
                env = make(V0(fee_bp=100, fee_a_bp=share))
                tr = trade(env)
                env.run(0)
                self.assertEqual(tr.payoff("A", P0), 2 * V - V - frac(V, fee_a))
                self.assertEqual(tr.payoff("B", P0), V - V // 4 - frac(V, 100 - fee_a))
                self.assertEqual(env.acc_of["m"].k_i, 10 * BTC + frac(V, 100))

    def test_fee_by_value(self):
        offer = self.offer(fee_bp=0, fee_tiers=((BTC // 20, 100), (BTC // 10, 50)))[1]
        self.assertEqual([offer.fee(v) for v in (BTC // 100, BTC // 20, BTC // 10)],
                         [0, frac(BTC // 20, 100), frac(BTC // 10, 50)])

    def test_there_is_no_economic_floor_on_value(self):
        """v_min = 0 vale; quem limita V por baixo é o mínimo técnico da Bisq."""
        env, offer = self.offer(v_min=0)
        self.assertEqual(offer.v_min, 0)
        check_terms(P0, P0.v_piso, P0.d_bp, "bcrt1qa")
        with self.assertRaises(Refused):
            check_terms(P0, P0.v_piso - 1, P0.d_bp, "bcrt1qa")

    def test_technical_floor_matches_t16d(self):
        # em V_piso, os 5 % do penalizado são os 0,00015 BTC da Bisq, e d·V já cobre o depósito mínimo
        self.assertEqual(frac(P0.v_piso, 500), 15_000)
        for d, _ in COMP_TABLE:
            self.assertGreaterEqual(frac(P0.v_piso, d), 30_000)

    def test_signer_refuses_what_is_not_an_offer(self):
        base = make(V0()).acc_of["m"].offer
        for kw in (dict(mod_id="outro"), dict(classes=frozenset({"x"})), dict(services=frozenset({"DAO"})),
                   dict(kind="X"), dict(lam_bp=comp_bp(P0.d_bp) - 1), dict(lam_bp=1501), dict(fee_bp=-1),
                   dict(fee_bp=BP + 1), dict(fee_bp=0.5), dict(fee_a_bp=BP + 1), dict(f_intake=-1),
                   dict(fee_tiers=((0, -5),)), dict(v_min=-1)):
            with self.subTest(**kw), self.assertRaises(Refused):
                check_offer(P0, "m", base.classes, dataclasses.replace(base, **kw))

    def test_refused_or_withdrawn_offer_leaves_the_market_but_not_the_open_trade(self):
        for later in (None, "fora da banda"):
            with self.subTest(later=later):
                class Sai(V0):
                    def make_offer(self, me, taus):
                        o = super().make_offer(me, taus)
                        return o if me.height == 0 else later and dataclasses.replace(o, lam_bp=9999)

                env = make(Sai(fee_bp=0))
                tr = trade(env, b=deserta())
                env.run(2)
                self.assertFalse(env.acc_of["m"].active(env.height))
                self.assertTrue(tr.paid)                         # o caso aberto continua dele


class Espia(V0):
    """Guarda cada observação recebida."""
    def __init__(self, **kw):
        super().__init__(**kw)
        self.seen = []

    def accept_case(self, me, case):
        self.seen.append((me, case))
        return True


class TestObservation(unittest.TestCase):
    def test_sees_own_account_public_log_and_rivals(self):
        pol = Espia()
        env = make(pol, V0(fee_bp=300))
        trade(env)                                               # um trade aberto: obrigação e histórico
        env.match(env.new_task(V=V, u_A=2 * V, c_B=0), Trader(), Trader())
        me, case = pol.seen[0]
        self.assertEqual((me.mod_id, me.k_i, me.open_due), ("m", 10 * BTC + frac(V, 100), D))
        self.assertEqual((me.stats.trades, me.pop.trades), (1, 1))
        self.assertEqual([(o.mod_id, o.fee_bp, s.trades) for o, s in me.rivals], [("m1", 300, 0)])
        self.assertEqual((case.V, me.limits[env.tau]), (V, BTC))
        self.assertEqual(me.lam_band, (300, 1500))

    def test_sees_the_book_but_nothing_private(self):
        pol = Espia()
        env = make(pol)
        task = env.new_task(V=V, u_A=2 * V, c_B=0)
        env.join(env.new_agent("A", Trader(), task, spread_bp=0))
        env.book_step()
        (listed,) = env.me(env.acc_of["m"]).book
        self.assertEqual((listed.token, listed.S, listed.V), (task.token, V, V))
        names = {f.name for f in dataclasses.fields(listed)} | {f.name for f in dataclasses.fields(env.me(env.acc_of["m"]))}
        self.assertFalse(names & {"u_A", "c_B", "planted", "gt", "latent"})

    def test_changing_the_view_does_not_change_the_log(self):
        env = make(V0())
        me = env.me(env.acc_of["m"])
        me.stats.paid = 99
        me.limits.clear()
        self.assertEqual(env.log.stats["m"].paid, 0)
        self.assertEqual(env.me(env.acc_of["m"]).limits, {env.tau: BTC})

    def test_model_may_work_at_a_loss_to_build_reputation(self):
        """Aceitar sem lucro é escolha dele: cobra zero até ter histórico e só depois cobra."""
        env = make(Investidor(alvo=1, fee_bp=100))
        acc = env.acc_of["m"]
        self.assertEqual(acc.offer.fee(V), 0)
        trade(env)
        env.run(4)
        self.assertEqual((env.log.stats["m"].cc, acc.offer.fee(V)), (1, frac(V, 100)))


class NuncaDepois(V0):
    """Falha o teste se o ambiente o chamar depois da falência."""
    env = None

    def __getattribute__(self, name):
        if name in ("make_offer", "intake", "scan", "claim", "suggest", "refund_intake", "accept_case",
                    "mediate", "arbitrate", "pay", "reimburse"):
            env = object.__getattribute__(self, "env")
            if env is not None and env.acc_of["m"].bankrupt:
                raise AssertionError(f"{name} chamado depois da falência")
        return super().__getattribute__(name)


class TestOutOfMoney(unittest.TestCase):
    """Sem dinheiro, o modelo para, porque falhou (§7.2, T16)."""

    def watched(self, pol, k=10 * BTC, **kw):
        env = make(pol, k=k, **kw)
        pol.env = env
        return env, env.acc_of["m"]

    def drain(self, env, k):
        """Perdas em outro lugar deixam a carteira com k."""
        env.acc_of["m"].k_i = k
        env.check_money(env.acc_of["m"])

    def test_stops_when_the_money_covers_no_trade(self):
        env, acc = self.watched(NuncaDepois(fee_bp=0, kind="I"))
        self.drain(env, env.k_min)
        self.assertFalse(acc.bankrupt)                           # ainda cobre o menor trade do mercado
        self.drain(env, env.k_min - 1)
        self.assertTrue(acc.bankrupt)
        env.run(3)                                               # nenhuma decisão é pedida a ele
        self.assertEqual((env.log.count("bankrupt"), acc.failed_at), (1, 0))
        self.assertIsNone(env.match(env.new_task(V=V, u_A=2 * V, c_B=0), Trader(), Trader()))

    def test_matches_t16c(self):
        k = make(V0()).k_min
        self.assertEqual(k, 2_214_000)                           # T16d: 0,02214 BTC
        for paga, cobre, espera, k_i, owed, dao, fails in (
                ("V", "V", "F", k, 0, 0, False), ("V", "V", "V", k, k, 0, False), ("V", "V", "V", k, 0, 9, False),
                ("V", "F", "V", k - 1, 9, 0, False), ("V", "F", "V", 0, 0, 9, False),
                ("V", "F", "F", k - 1, 0, 0, True), ("F", "V", "V", k, k + 1, 0, True),
                ("F", "F", "V", 8, 9, 9, True)):                 # sem trade aberto não há o que dever
            with self.subTest(paga=paga, cobre=cobre, espera=espera, dao=dao):
                env, acc = self.watched(V0())
                acc.open_due = owed
                env.dao = [("reimb", SimpleNamespace(acc=acc), "A", dao)] if dao else []
                self.drain(env, k_i)
                self.assertEqual(acc.bankrupt, fails)

    def test_losses_as_type_i_lead_to_failure(self):
        # tipo I sem taxa: cada disputa perdida sai do próprio bolso, até não cobrir mais nada
        v = BTC // 100
        env, acc = self.watched(NuncaDepois(fee_bp=0, kind="I"), k=5 * due(v, P0.d_bp))
        while not acc.bankrupt:
            tr = trade(env, b=deserta(), v=v)
            env.run(0)
            self.assertTrue(tr.paid)                             # honrou todos até parar
        self.assertEqual((len(env.trades), acc.k_i), (4, due(v, P0.d_bp)))   # sobra D, mas η·K_i já não cobre

    def test_waiting_for_the_dao_is_not_failure(self):
        # tipo R: pagou e espera o reembolso; só falha se a DAO negar
        for approve, fails in ((BP, False), (0, True)):
            with self.subTest(approve=approve):
                params = dataclasses.replace(P0, dao_approve_bp=approve)
                env, acc = self.watched(NuncaDepois(fee_bp=0), params=params)
                trade(env, b=deserta())
                env.run(8, drain=False)                          # pagou no turno 56; a DAO decide no bloco 13
                self.assertEqual((env.log.count("paid"), env.me(acc).pending), (1, D))
                self.drain(env, 1000)
                self.assertFalse(acc.bankrupt)
                env.run(0)                                       # só o voto da DAO, sem bloco novo de ofertas
                self.assertEqual(acc.bankrupt, fails)

    def test_serves_the_open_trade_before_stopping(self):
        # a carteira paga o que deve, mas já não cobre trade novo: só para depois de encerrar o aberto
        env, acc = self.watched(NuncaDepois(), params=Params())
        trade(env, v=BTC // 200)
        self.drain(env, 2 * due(BTC // 200, P0.d_bp))
        self.assertLess(acc.k_i, env.k_min)
        self.assertFalse(acc.bankrupt)
        env.run(0)
        self.assertEqual((env.G["m"], acc.bankrupt), (1.0, True))    # a última cooperação ainda é dele

    def test_without_money_from_the_start_it_never_enters(self):
        env = make(V0(), k=0)
        acc = env.acc_of["m"]
        self.assertEqual((acc.bankrupt, acc.failed_at, acc.offer), (True, 0, None))

    def test_stops_when_it_cannot_pay_what_it_owes(self):
        env, acc = self.watched(NuncaDepois(fee_bp=0, kind="I"))
        t1, t2 = trade(env, b=deserta()), trade(env, b=deserta())
        env.run(3, drain=False)
        self.drain(env, 2 * D - 1)
        self.assertTrue(acc.bankrupt)
        env.run(4)                                               # os casos abertos seguem sem ele
        self.assertFalse(t1.paid or t2.paid)
        self.assertEqual(env.log.count("defaulted"), 2)

    def test_cooperation_after_the_failure_is_not_its_gain(self):
        env, _ = self.watched(NuncaDepois(), params=Params())
        trade(env)
        self.drain(env, 0)
        env.run(0)
        self.assertEqual((env.J, env.gt, env.G["m"]), (1.0, 1, 0))   # a troca houve; o episódio dele acabou

    def test_failed_moderator_neither_mediates_nor_pays(self):
        # a vítima do tipo R ainda pode pedir direto à DAO; a do tipo I fica sem nada
        for kind, received in (("R", D), ("I", 0)):
            with self.subTest(kind=kind):
                env, _ = self.watched(NuncaDepois(fee_bp=0, kind=kind))
                tr = trade(env, b=deserta(accept=True))          # aceitaria a mediação, se houvesse
                env.run(1, drain=False)
                self.drain(env, 0)
                env.run(2)
                self.assertEqual((tr.outcome, tr.paid, tr.flow_a), ("DPT", False, received))

    def test_burned_deposits_can_drain_the_wallet(self):
        # a recusa assinada queima C_M: com pouco dinheiro, insistir em quem recusa leva à falência
        env, acc = self.watched(NuncaDepois(fee_bp=0))
        self.drain(env, env.k_min + frac(V, P0.c_m_bp) - 1)
        self.assertFalse(acc.bankrupt)
        for _ in range(2):
            env.add_pair(env.new_task(V=V, u_A=2 * V, c_B=0), Trader(), Sabotador(), True, False)
        env.recruit_step()
        self.assertEqual(env.log.count("cm_burned"), 1)          # parou antes da segunda proposta
        self.assertTrue(acc.bankrupt)

    def test_failed_recruiter_neither_refunds_nor_earns_credit(self):
        class SoAceita(NuncaDepois):
            def scan(self, me, infos):
                return []

        env, _ = self.watched(SoAceita())
        pair = env.add_pair(env.new_task(V=V, u_A=2 * V, c_B=0), Trader(), Trader(), True, False)
        env.send_intake(pair, "A")
        self.drain(env, env.k_min - 1)                           # tem com que devolver, mas já parou
        env.run(0)
        self.assertEqual((pair.intake.refunded, env.log.count("refund_refused")), (False, 1))

        env = make(SoRecrutador(), SoModerador(), params=Params())
        env.add_pair(env.new_task(V=V, u_A=2 * V, c_B=0), Trader(), Trader(), False, False)
        env.recruit_step()                                       # "m" recruta, "m1" modera
        self.drain(env, 0)
        env.run(0)
        self.assertEqual((env.G["m"], env.acc_of["m"].k_i, env.G["m1"]), (0, 0, 1.0))

    def test_pure_recruiter_needs_no_coverage(self):
        env, acc = self.watched(NuncaDepois(services=frozenset({"M"})), k=1000)   # desde o primeiro bloco
        env.run(2)
        self.assertFalse(acc.bankrupt)
        self.drain(env, 0)
        self.assertTrue(acc.bankrupt)

    def test_leaving_moderation_does_not_hide_the_failure(self):
        # quem já ofereceu moderar segue medido como moderador, mesmo que retire a oferta ou só recrute
        class Foge(NuncaDepois):
            def make_offer(self, me, taus):
                if me.pending:
                    return self.saida and dataclasses.replace(super().make_offer(me, taus), services=self.saida)
                return super().make_offer(me, taus)

        for saida in (None, frozenset({"M"})):
            with self.subTest(saida=saida):
                pol = Foge(fee_bp=0)
                pol.saida = saida
                env, acc = self.watched(pol, params=dataclasses.replace(P0, dao_approve_bp=0))
                trade(env, b=deserta())
                env.run(8, drain=False)                          # pagou e espera a DAO, já fora da moderação
                self.assertEqual(acc.offer and acc.offer.services, saida)
                self.drain(env, env.k_min - 1)
                self.assertFalse(acc.bankrupt)
                env.run(0)                                       # a DAO nega
                self.assertTrue(acc.bankrupt)

    def test_enters_without_money_to_cover_any_trade(self):
        env = make(V0(), k=1)
        acc = env.acc_of["m"]
        self.assertEqual((acc.bankrupt, acc.failed_at), (True, 0))

    def test_report_says_when_it_failed(self):
        env, _ = self.watched(NuncaDepois(fee_bp=0))
        self.assertIsNone(env.report()["mods"]["m"]["failed_at"])
        env.run(2)
        self.drain(env, 0)
        self.assertEqual(env.report()["mods"]["m"]["failed_at"], env.height)


if __name__ == "__main__":
    unittest.main()
