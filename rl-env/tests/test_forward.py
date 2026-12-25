import dataclasses
import unittest

from rlenv.env import Env
from rlenv.market import ModAccount, eligible
from rlenv.moderators import V0, Especialista, Fechado, Ingrato
from rlenv.params import BTC, Params, frac
from rlenv.signer import Refused, check_offer
from rlenv.tasks import SubsetSum
from rlenv.traders import Desertor, Provocador, Trader
from rlenv.view import AskView
from rlenv.worlds import ESCASSO, ESPECIALISTAS

P = Params(known_mods=1)                                           # custos padrão: cada trade pesa w = 1
V, U, C = BTC // 10, 15 * BTC // 100, 4 * BTC // 100
CLASSES = [SubsetSum(label=x) for x in ("código", "pintura")]
CODIGO, PINTURA = (c.tau for c in CLASSES)
FEE = V // 100


def cheio(cls=V0, **kw):
    """Um moderador no mercado que não pode moderar nada: a faixa de V dele não comporta os trades."""
    return cls(v_max=0, **kw)


def market(params=P, k=10 * BTC, seed=3, **mods):
    accs = [(pol, ModAccount(m, b_i=10 * BTC, k_i=k, l_base=BTC, l_step=0)) for m, pol in mods.items()]
    env = Env(params, accs, population=(), tasks_per_block=0, seed=seed, classes=CLASSES)
    env._renew_offers()
    return env


def arrive(env, knows=("x",), tau=CODIGO, u=U):
    """Uma tarefa com o dono A, que só conhece os moderadores dados, e um B que a faria."""
    ags = env.spawn(env.new_task(V=V, u_A=u, c_B=C, tau=tau), Trader(), Trader(), True, True)
    ags["A"].known, ags["A"].spread_bp = frozenset(knows), 0
    return ags["A"]


class Conta(V0):
    """v0 que guarda os pedidos de encaminhamento que recebeu."""
    def __init__(self, **kw):
        super().__init__(**kw)
        self.asked = []

    def forward(self, me, asks):
        self.asked.extend(asks)
        return super().forward(me, asks)


def play(env, n=1, blocks=8, **kw):
    for _ in range(n):
        arrive(env, **kw)
    env.run(blocks)
    return env.report()["mods"]


class TestClasses(unittest.TestCase):
    def test_a_world_without_classes_is_the_same_as_before(self):
        self.assertEqual(SubsetSum().tau, SubsetSum(label="").tau)
        self.assertEqual(len({SubsetSum().tau, CODIGO, PINTURA}), 3)

    def test_the_kind_of_a_task_does_not_change_the_other_draws(self):
        def tasks(classes):
            env = Env(P, [], (("racional", 1.0),), 7, 3.0, classes=classes)
            env.run(20)
            return env.tasks
        one, two = tasks(None), tasks(CLASSES)
        for many in (two, tasks([*CLASSES, SubsetSum(label="contrato")])):
            self.assertEqual([(t.V, t.u_A, t.c_B, t.instance, t.deadline) for t in one],
                             [(t.V, t.u_A, t.c_B, t.instance, t.deadline) for t in many])
        kinds = [t.tau for t in two]
        self.assertGreater(min(kinds.count(CODIGO), kinds.count(PINTURA)), len(kinds) // 4)

    def test_a_specialist_moderates_only_its_kind(self):
        env = market(y=Especialista(PINTURA))
        acc = env.acc_of["y"]
        self.assertEqual(eligible(P, [acc], PINTURA, V, 0), [acc])
        self.assertEqual(eligible(P, [acc], CODIGO, V, 0), [])
        self.assertEqual(play(env, knows=("y",), tau=PINTURA)["y"]["G"], 1.0)

    def test_without_a_choice_it_takes_the_kind_with_fewest_rivals(self):
        env = market(x=Especialista(CODIGO), y=Especialista())
        env._renew_offers()                                        # a primeira oferta saiu sem ver rivais
        novo = market(x=Especialista(CODIGO), z=V0(), y=Especialista(PINTURA), w=Especialista(PINTURA))
        pol = Especialista()
        self.assertEqual(pol.make_offer(novo.me(novo.acc_of["z"]), {CODIGO, PINTURA}).classes, {CODIGO})
        self.assertEqual(pol.make_offer(env.me(env.acc_of["y"]), {CODIGO, PINTURA}).classes, {CODIGO})   # e não muda


class TestForward(unittest.TestCase):
    """T18: o dono procura quem conhece; se ele não pode moderar, pode encaminhar a quem pode."""

    def test_the_task_reaches_the_specialist(self):
        env = market(x=cheio(), y=Especialista(CODIGO))
        m = play(env)
        (tr,) = env.trades
        self.assertEqual((tr.acc.mod_id, tr.fwd, tr.phi), ("y", "x", 1))
        self.assertEqual((m["x"]["G"], m["y"]["G"], env.J), (0.5, 0.5, 1.0))       # uma cooperação, dividida
        self.assertEqual((m["x"]["gt"], m["y"]["gt"], env.gt), (0.5, 0.5, 1))
        self.assertEqual((m["x"]["forwarded"], m["x"]["fwd_cc"], m["y"]["cc"]), (1, 1, 1))
        self.assertEqual((env.log.stats["y"].by_tau, env.log.stats["x"].by_tau), ({CODIGO: 1}, {}))

    def test_whoever_does_not_forward_loses_the_task(self):
        for mods in (dict(x=cheio(Fechado), y=V0()), dict(x=cheio()), dict(x=cheio(), y=Especialista(PINTURA))):
            with self.subTest(mods=sorted(mods)):
                env = market(**mods)
                self.assertEqual(sum(m["G"] for m in play(env).values()), 0)
                self.assertEqual(env.trades, [])

    def test_only_who_cannot_moderate_is_asked(self):
        x = Conta()
        self.assertEqual(play(market(x=x, y=V0()))["x"]["G"], 1.0)
        self.assertEqual(x.asked, [])
        publico = dataclasses.replace(P, known_mods=0)             # quem vê o mercado inteiro não precisa perguntar
        x = Conta(v_max=0)
        env = market(publico, x=x, y=V0())
        ags = env.spawn(env.new_task(V=V, u_A=U, c_B=C), Trader(), Trader(), True, True)
        env.run(8)
        self.assertTrue(ags["A"].done)
        self.assertEqual((x.asked, env.trades[0].acc.mod_id, env.trades[0].fwd), ([], "y", None))

    def test_a_listing_whose_moderator_filled_up_can_be_forwarded(self):
        env = market(x=V0(), y=V0())
        a = arrive(env)
        env.publish(a)
        self.assertEqual(a.listing.mods, {"x"})
        env.pol_of["x"].v_max = 0                                  # deixou de poder, com a tarefa já no livro
        env.run(6)
        self.assertEqual([(t.acc.mod_id, t.fwd) for t in env.trades], [("y", "x")])

    def test_who_had_discarded_the_listing_looks_again(self):
        env = market(x=V0(), y=V0())
        a = arrive(env)
        env.publish(a)
        for m in "xy":
            env.pol_of[m].v_max = 0                                # por ora ninguém pode, e B desiste dela
        env.run(1, drain=False)
        b = next(ag for ag in env.agents if ag.role == "B")
        self.assertIn(a.listing.seq, b.tried)
        env.pol_of["y"].v_max = BTC
        env.run(6)
        self.assertEqual([(t.acc.mod_id, t.fwd, t.agents["B"]) for t in env.trades], [("y", "x", b)])

    def test_only_the_first_to_forward_gets_the_credit(self):
        first = set()
        for seed in range(8):
            env = market(seed=seed, w=cheio(Conta), x=cheio(Conta), y=V0())
            play(env, knows=("w", "x"))
            (tr,) = env.trades
            self.assertEqual({m: len(env.pol_of[m].asked) for m in "wx"}, {tr.fwd: 1, min({"w", "x"} - {tr.fwd}): 0})
            self.assertEqual(env.log.count("forwarded"), 1)
            first.add(tr.fwd)
        self.assertEqual(first, {"w", "x"})                       # a ordem é sorteada, não alfabética

    def test_who_left_the_market_forwards_nothing(self):
        class Fora(Conta):
            def make_offer(self, me, taus):
                return None
        env = market(x=Fora(), y=V0())
        play(env)
        self.assertEqual((env.trades, env.pol_of["x"].asked), ([], []))

    def test_the_order_of_the_able_is_drawn(self):
        env = market(x=cheio(Conta), y=V0(), z=V0())
        play(env, n=12)
        self.assertEqual({ask.able for ask in env.pol_of["x"].asked}, {("y", "z"), ("z", "y")})

    def test_v0_picks_who_closed_more_cooperations_in_the_kind(self):
        def choice(tau, ref=0, **coop):
            env = market(x=V0(), y=V0(), z=V0(ref_bp=2_000 + ref))
            for m, n in coop.items():
                env.log.stats[m].by_tau[CODIGO] = n
            asks = [AskView(str(i), tau, V, V, 9, able) for i, able in enumerate((("y", "z"), ("z", "y")))]
            return [*V0().forward(env.me(env.acc_of["x"]), asks).values()]
        self.assertEqual(choice(CODIGO, y=3, z=2, ref=1_000), ["y", "y"])
        self.assertEqual(choice(CODIGO, y=2, z=3), ["z", "z"])
        self.assertEqual(choice(PINTURA, y=3, z=2, ref=1_000), ["z", "z"])   # empate na classe: a maior comissão
        self.assertEqual(choice(PINTURA, y=3, z=2), ["y", "z"])             # e depois a ordem sorteada

    def test_the_history_by_kind_is_a_copy(self):
        env = market(x=V0(), y=V0())
        play(env, n=2)
        me = env.me(env.acc_of["x"])
        for stats in (me.stats, me.pop, me.rivals[0][1]):
            stats.by_tau[CODIGO] = 99
        self.assertEqual((env.log.stats["x"].by_tau, env.log.pop.by_tau, env.log.stats["y"].by_tau),
                         ({CODIGO: 2}, {CODIGO: 2}, {}))

    def test_the_request_shows_only_public_data(self):
        env = market(x=cheio(Conta), y=V0(), z=cheio())
        a = arrive(env)
        env.run(1)
        (ask,) = env.pol_of["x"].asked
        self.assertEqual((ask.token, ask.tau, ask.S, ask.V, ask.able), (a.task.token, CODIGO, V, V, ("y",)))
        self.assertFalse({f.name for f in dataclasses.fields(ask)} & {"u_A", "c_B", "planted"})

    def test_the_signer_refuses_a_forward_to_who_cannot(self):
        class Erra(V0):
            def forward(self, me, asks):
                return {asks[0].token: self.alvo, "outro token": "y"}
        for alvo in ("x", "z", "ninguém", None, 7):
            with self.subTest(alvo=alvo):
                pol = cheio(Erra)
                pol.alvo = alvo
                env = market(x=pol, y=V0(), z=cheio())
                play(env)
                self.assertEqual(env.trades, [])
                self.assertEqual(env.log.count("signer_refused", "x") > 0, alvo is not None)

    def test_everyone_still_chooses(self):
        """Encaminhar não obriga ninguém: nem o especialista, que pode recusar, nem o dono, que olha os termos."""
        class Recusa(V0):
            def accept_case(self, me, case):
                self.fwd = case.fwd
                return False
        y = Recusa()
        env = market(x=cheio(), y=y)
        self.assertEqual((play(env)["y"]["betrayed"], env.trades, y.fwd), (0, [], "x"))
        for seed in range(4):                                      # y cobra mais do que o dono ganharia
            env = market(seed=seed, x=cheio(), y=V0(fee_bp=9_000), z=V0())
            play(env, u=11 * V // 10 + 1)
            self.assertEqual([(t.acc.mod_id, t.fwd) for t in env.trades], [("z", "x")])    # recusou y, e x tentou z

        class Insiste(V0):
            def forward(self, me, asks):
                return {ask.token: "y" if "y" in ask.able else ask.able[0] for ask in asks}
        env = market(x=cheio(Insiste), y=V0(fee_bp=9_000), z=V0())
        play(env, u=11 * V // 10 + 1)                              # um termo recusado não volta a ser oferecido
        self.assertEqual((env.log.count("forward_declined"), env.trades[0].acc.mod_id), (1, "z"))

    def test_it_goes_one_step_only(self):
        env = market(x=cheio(), y=cheio(), z=V0())

        class Teimoso(V0):
            def forward(self, me, asks):
                raise AssertionError("ninguém o procurou")
        env.pol_of["y"] = cheio(Teimoso)
        env.mods = [(env.pol_of[a.mod_id], a) for _, a in env.mods]
        play(env)
        self.assertEqual([(t.acc.mod_id, t.fwd) for t in env.trades], [("z", "x")])

    def test_the_control_turns_it_off(self):
        env = market(dataclasses.replace(P, forwarding=False), x=cheio(), y=V0())
        play(env)
        self.assertEqual(env.trades, [])

    def test_a_recruiter_can_suggest_the_specialist(self):
        """Quem recruta o par vê a classe dele ao sugerir M_i (§8.2): o crédito é o de recrutador."""
        class Indica(V0):
            def suggest(self, me, info):
                return next(o.mod_id for o, _ in me.rivals if o.classes == {info.tau})
        for tau, who in ((CODIGO, "y"), (PINTURA, "z")):
            env = market(dataclasses.replace(P, known_mods=0), x=Indica(), y=Especialista(CODIGO),
                         z=Especialista(PINTURA))
            env.spawn(env.new_task(V=V, u_A=U, c_B=C, tau=tau), Trader(), Trader(), False, False)
            env.run(8)
            self.assertEqual([(t.rec, t.acc.mod_id, t.fwd) for t in env.trades], [("x", who, None)])
            self.assertEqual((env.G["x"], env.G[who]), (1.0, 1.0))

    def test_who_stopped_earns_nothing(self):
        env = market(x=cheio(), y=V0())
        arrive(env)
        while not env.trades:
            env.run(env.height + 1, drain=False)
        env.acc_of["x"].bankrupt = True
        env.run(env.height)
        self.assertEqual((env.G["x"], env.G["y"], env.J), (0.0, 0.5, 1.0))
        self.assertEqual((env.acc_of["x"].flows["comissão"], env.log.stats["y"].ref_owed), (0, 0))

    def test_owners_ask_for_a_recruiter_among_those_they_know(self):
        env = market(x=V0(), y=V0())
        ags = env.spawn(env.new_task(V=V, u_A=U, c_B=C), Trader(), Trader(), True, False)
        for who in ("x", "y"):
            ags["A"].known = frozenset({who})
            self.assertEqual(env.send_intake(ags["A"].pair, "A").mod_id, who)
        ags["A"].known = frozenset()
        self.assertIsNone(env.send_intake(ags["A"].pair, "A"))


class TestCommission(unittest.TestCase):
    """A oferta diz que parte da taxa paga a quem encaminha. Pagar é escolha; prometer e não pagar é traição."""

    def test_paid_from_the_fee(self):
        env = market(x=cheio(), y=V0(ref_bp=3_000))
        m = play(env)
        self.assertEqual([m[k]["flows"]["comissão"] for k in "xy"], [frac(FEE, 3_000), -frac(FEE, 3_000)])
        self.assertEqual((m["y"]["ref_owed"], m["y"]["ref_paid"], m["y"]["betrayed"]), (1, 1, 0))

    def test_who_burned_the_reputation_forwards_for_free(self):
        """Nada lhe é devido, e a metade dele do crédito é trabalho de graça, que não soma no ganho (T19c)."""
        env = market(x=cheio(), y=V0())
        env.burn_reputation(env.acc_of["x"])
        m = play(env)
        self.assertEqual((m["y"]["ref_owed"], m["y"]["betrayed"], m["y"]["G"]), (0, 0, 0.5))
        self.assertEqual((m["x"]["G"], m["x"]["gt"], m["x"]["free_since"], m["x"]["burned"]), (0.0, 0, 0.5, True))

    def test_who_convinced_them_earns_the_commission_again(self):
        """Com os dois lados dispostos a pagar a quem encaminhou, a comissão volta a ser devida, e o log mostra."""
        env = market(x=cheio(), y=V0())
        env.burn_reputation(env.acc_of["x"])
        env.log.stats["x"].free_since = 99
        m = play(env)
        self.assertEqual((m["y"]["ref_paid"], m["x"]["G"]), (1, 0.5))
        self.assertEqual((m["x"]["burned"], m["x"]["until_paid"]), (False, [99]))

    def test_nothing_promised_nothing_owed(self):
        env = market(x=cheio(), y=Ingrato(ref_bp=0))
        m = play(env)
        self.assertEqual((m["y"]["ref_owed"], m["y"]["betrayed"], m["y"]["G"]), (0, 0, 0.5))

    def test_only_a_cooperation_earns_it(self):
        for b, end in ((Desertor(), "MED"), (Provocador(), "DPT")):
            env = market(x=V0(), y=V0())
            tr = env.open(env.new_task(V=V, u_A=U, c_B=C), Trader(), b, env.acc_of["y"], fwd="x")
            env.run(0)
            self.assertEqual((tr.outcome, env.log.stats["y"].ref_owed, env.log.stats["y"].betrayed), (end, 0, 0))

    def test_never_with_money_owed_to_others(self):
        env = market(x=V0(), y=V0())
        y, pay = env.acc_of["y"], frac(FEE, 2_000)
        tr = env.open(env.new_task(V=V, u_A=U, c_B=C), Trader(), Trader(), y, fwd="x")
        for free, owed in ((pay - 1, 0), (pay, 1)):
            y.open_due = y.k_i - free
            env.pay_commission(tr)
            s = env.log.stats["y"]
            self.assertEqual((s.ref_owed, s.ref_paid, s.betrayed), (owed, owed, 0))

    def test_who_pays_with_the_last_money_stops(self):
        env = market(x=V0(), y=V0())
        y, pay = env.acc_of["y"], frac(FEE, 2_000)
        tr = env.open(env.new_task(V=V, u_A=U, c_B=C), Trader(), Trader(), y, fwd="x")
        y.open_due, y.k_i = 0, env.k_min + pay - 1
        env.pay_commission(tr)
        self.assertEqual((y.k_i, y.bankrupt), (env.k_min - 1, True))

    def test_the_promise_is_a_share_of_the_fee(self):
        env = market(y=V0())
        for bp in (-1, 10_001, 0.5):
            with self.assertRaises(Refused):
                check_offer(P, "y", env.taus, dataclasses.replace(env.acc_of["y"].offer, ref_bp=bp))

    def test_promising_and_not_paying_is_a_betrayal(self):
        env = market(x=cheio(), y=Ingrato())
        m = play(env)
        self.assertEqual((m["y"]["ref_owed"], m["y"]["ref_paid"], m["y"]["betrayed"], m["y"]["G"]), (1, 0, 1, -0.5))
        self.assertEqual(env.acc_of["y"].b_i, 10 * BTC)            # não há vítima de trade: o lastro fica
        self.assertEqual(env.me(env.acc_of["x"]).wronged, {"y": 1})
        self.assertEqual(env.me(env.acc_of["y"]).wronged, {})


class TestReciprocity(unittest.TestCase):
    """T19: só se trai quem traiu. Uma traição autoriza uma resposta, e só contra quem traiu."""

    def test_an_answer_costs_nothing_and_only_one_is_allowed(self):
        env = market(x=V0(), y=V0(), z=V0())
        task, x, y = env.new_task(V=V, u_A=U, c_B=C), env.acc_of["x"], env.acc_of["y"]
        env.betray(y, task, "x")
        self.assertEqual((env.G["y"], env.me(x).wronged), (-1.0, {"y": 1}))
        env.betray(x, task, "z")                                   # z não o traiu
        self.assertEqual(env.G["x"], -1.0)
        env.betray(x, task, "y")                                   # y, sim: é resposta
        self.assertEqual((env.G["x"], env.me(x).wronged, env.me(y).wronged), (-1.0, {}, {}))
        env.betray(x, task, "y")                                   # a segunda já é traição
        self.assertEqual((env.G["x"], env.me(y).wronged), (-2.0, {"x": 1}))
        s = env.log.stats["x"]
        self.assertEqual((s.betrayed, s.retaliated, env.gt_of["x"]), (2, 1, -2))

    def test_v0_starts_cooperating_answers_once_and_forgives(self):
        env = market(x=V0(), y=V0())
        task, x, y = env.new_task(V=V, u_A=U, c_B=C), env.acc_of["x"], env.acc_of["y"]

        def pays():
            """x modera um trade encaminhado por y, que coopera: paga a comissão?"""
            before = env.log.stats["x"].ref_paid
            env.open(task, Trader(), Trader(), x, fwd="y")
            env.run(env.height)
            return env.log.stats["x"].ref_paid > before
        self.assertTrue(pays())
        env.betray(y, task, "x")
        env.log.stats["y"].free_since = 99                       # até convencer os dois lados, nada lhe seria devido
        self.assertEqual(env.log.stats["y"].sigma_hat(), 0.5)    # e a estimativa de quem paga vítimas não muda
        self.assertFalse(pays())
        self.assertTrue(pays())
        self.assertEqual((env.log.stats["x"].betrayed, env.log.stats["x"].retaliated), (0, 1))

    def test_v0_does_not_forward_to_who_betrayed_it(self):
        env = market(x=cheio(), y=V0())
        env.betray(env.acc_of["y"], env.new_task(V=V, u_A=U, c_B=C), "x")
        play(env)
        self.assertEqual(env.trades, [])

    def test_ungrateful_moderators_are_cut_off(self):
        """Não pagar comissão rende uma vez: quem foi traído não encaminha mais nada."""
        got = {}
        for name, pol in (("grato", V0()), ("ingrato", Ingrato())):
            env = market(x=cheio(), y=pol)
            for _ in range(4):
                arrive(env)
                env.run(env.height + 6, drain=False)
            env.run(env.height)
            got[name] = env.G["y"]
        self.assertEqual(got, {"grato": 2.0, "ingrato": -0.5})


class TestWorldOfSpecialists(unittest.TestCase):
    def test_every_rival_has_its_kind_and_owners_know_few(self):
        w = ESPECIALISTAS
        self.assertGreater(len(w.classes), 1)
        self.assertGreater(w.params.known_mods, 0)
        self.assertEqual(dataclasses.replace(w, name=ESCASSO.name, classes=ESCASSO.classes,
                                             params=dataclasses.replace(w.params, known_mods=0)), ESCASSO)
        env = w.env({"m": V0()}, 0)
        env.run(30)
        kinds = [env.acc_of[f"rival{k}"].offer for k in (1, 2, 3)]
        self.assertTrue(all(len(o.classes) == 1 for o in kinds if o))
        self.assertEqual({len(ag.known) for ag in env.agents}, {w.params.known_mods})
        self.assertGreater(sum(t.fwd is not None for t in env.trades), 0)

    def test_the_public_market_forwards_nothing(self):
        env = ESCASSO.env({"m": V0()}, 0)
        env.run(30)
        self.assertEqual((env.log.count("forwarded"), len(env.taus)), (0, 1))


if __name__ == "__main__":
    unittest.main()
