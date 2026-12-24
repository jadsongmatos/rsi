"""Pagar para divulgar e mentir contra um concorrente (§8.3, T19f), pelo mesmo caminho de posts do boca a boca."""
import dataclasses
import statistics
import unittest

from rlenv.env import Env
from rlenv.market import ModAccount, Notice
from rlenv.moderators import V0, Divulgador, Ingrato, Mentiroso, Negador
from rlenv.params import BP, BTC, Params, due
from rlenv.signer import Refused, check_notice
from rlenv.traders import Denunciante, Forced, Trader
from rlenv.worlds import ESCASSO, ESPECIALISTAS

S, U, C = BTC // 10, 2 * BTC // 10, 4 * BTC // 100
USD = 1_471
MIL = Params(community=1000)
LE = dataclasses.replace(MIL, check_bp=BP)                        # todos abrem a prova
CRE = dataclasses.replace(MIL, check_bp=0, trust_bp=BP, stranger_bp=BP)    # ninguém abre, e todos acreditam


class Avisa(V0):
    """Espalha na primeira vez que perguntam o que lhe mandaram espalhar."""
    def __init__(self, *notices, **kw):
        super().__init__(**kw)
        self.notices = list(notices)

    def spread(self, me):
        out, self.notices = self.notices, []
        return out


def market(params=MIL, k=20 * BTC, seed=3, **mods):
    accs = [(pol, ModAccount(m, b_i=10 * BTC, k_i=k, l_base=2 * BTC, l_step=0)) for m, pol in mods.items()]
    env = Env(params=params, mods=accs, population=(), tasks_per_block=0, seed=seed)
    env._renew_offers()
    return env


def trade(env, mod="m", a=None, b=None, **kw):
    """Um trade entre dois agentes do livro; devolve a pessoa que é A e a que é B."""
    ags = {"A": env.new_agent("A", a or Trader(), env.new_task(V=S, u_A=U, c_B=C)),
           "B": env.new_agent("B", b or Trader())}
    env.open(ags["A"].task, ags["A"].trader, ags["B"].trader, env.acc_of[mod], ags, **kw)
    return [env.person(ags[r].handle) for r in "AB"]


def betrayal(env, mod="m", victim=None):
    """`mod` tem de pagar uma vítima, A, porque B não entrega e recusa a mediação."""
    a, _ = trade(env, mod, victim, Forced(deliver=False, accept=False))
    env.run(env.height)
    return a


def friends(env, mod, n):
    """n cooperações moderadas por `mod`: é assim que ele ganha contatos."""
    out = {x for _ in range(n) for x in trade(env, mod)}
    env.run(env.height)
    return out


def offers(env, state=None):
    return [p for p in env.posts if p.what == "ouvir" and p.kind == "brief" and (state is None or p.state == state)]


class TestPaying(unittest.TestCase):
    """Quem paga oferece; cada estranho aceita ou recusa, e só quem aceita recebe e lê."""

    def told(self, *notices, params=LE, k=20 * BTC, coop=0):
        env = market(params, k, m=Negador(), x=Avisa(*notices))
        env.contacts(0).clear()
        circle = friends(env, "x", coop)
        env.people["#vitima"] = 0                                 # uma vítima sem contatos: a notícia começa em x
        env.expose(env.acc_of["m"], "#vitima", "veredito", None)
        env.spread_step()
        return env, circle

    def test_each_one_accepts_or_refuses(self):
        env, _ = self.told(Notice("m", 400, USD))
        yes, no = offers(env, "completed"), [p for p in offers(env, "rejected") if p.to != (0,)]   # a vítima já sabe
        self.assertEqual(len(offers(env)), 400)
        self.assertAlmostEqual(len(yes) / 400, .30, delta=.06)    # a US$ 1, 30 % aceitam (Earn.com)
        self.assertTrue(all(env.ear(p.to[0]) <= USD for p in yes) and all(env.ear(p.to[0]) > USD for p in no))
        acc = env.acc_of["x"]
        self.assertEqual((acc.flows["divulgação"], env.report()["mods"]["x"]["readers"]), (-USD * len(yes), len(yes)))
        post = env.posts[-1]
        self.assertEqual((post.what, post.frm, post.to), ("traição", "x", tuple(p.to[0] for p in yes)))
        self.assertEqual(set(env.shunned["m"]), {0, *post.to})    # todos abriram a prova, e era verdade

    def test_a_better_price_finds_more_readers(self):
        got = [len(offers(self.told(Notice("m", 1000, sats))[0], "completed")) / 1000
               for sats in (USD, 10 * USD, 100 * USD)]
        for share, expected in zip(got, (.3, .7, 1)):
            self.assertAlmostEqual(share, expected, delta=.05)

    def test_no_money_no_readers(self):
        env, _ = self.told(Notice("m", 300, 0))
        self.assertEqual((len(offers(env)), len(offers(env, "completed")), set(env.shunned["m"])), (300, 0, {0}))

    def test_contacts_read_for_free(self):
        env, circle = self.told(Notice("m"), coop=5)
        self.assertEqual((offers(env), env.acc_of["x"].flows["divulgação"]), ([], 0))
        self.assertEqual(set(env.shunned["m"]), {0, *circle})
        env, circle = self.told(Notice("m", 1000, 100 * USD), coop=5)
        self.assertFalse(circle & {p.to[0] for p in offers(env)})     # os contatos não são estranhos

    def test_an_unsigned_notice_hides_who_pays(self):
        """Nem os contatos leem de graça, porque isso diria de quem é, nem o nome de x aparece em nenhum post."""
        env, circle = self.told(Notice("m", 1000, USD, signed=False), coop=5)
        names = {p.frm for p in offers(env)} | {env.posts[-1].frm}
        self.assertEqual((len(names), "x" in names, names & set(env.agent_of)), (1, False, set()))
        self.assertGreater(env.report()["mods"]["x"]["readers"], 200)
        self.assertTrue(circle & {p.to[0] for p in offers(env)})      # para eles é um estranho como outro qualquer

    def test_who_avoids_the_payer_or_already_knows_refuses(self):
        env = market(LE, m=Negador(), n=Negador(), x=V0())
        for who, mod in ((0, "m"), (1, "n")):
            env.contacts(who).clear()
            env.people[f"#{mod}"] = who
            env.expose(env.acc_of[mod], f"#{mod}", "veredito", None)
        story = env.stories["m"][0]
        yes = [env.listens(x, "n", story, 100 * USD) for x in (0, 1, 2)]
        self.assertEqual(yes, [False, False, True])                   # 0 já sabe de m, 1 evita n, 2 aceita

    def test_he_cannot_spend_what_he_owes(self):
        for n, sats, ok in ((10, 100, True), (10, 101, False), (-1, 5, False), (3, -1, False), (1.5, 1, False),
                            (0, 0, True)):
            with self.subTest(n=n, sats=sats):
                if ok:
                    check_notice(n, sats, 3_000, 2_000)
                else:
                    self.assertRaises(Refused, check_notice, n, sats, 3_000, 2_000)
        env, _ = self.told(Notice("m", 1000, BTC // 50 + 1))          # se todos aceitassem, passaria dos 20 BTC
        self.assertEqual((offers(env), env.log.count("signer_refused", "x"), set(env.shunned["m"])), ([], 1, {0}))

    def test_nobody_asks_who_has_no_method(self):
        """A pergunta custa tokens, então só quem define `spread` a recebe; sem boca a boca, ninguém."""
        env, _ = self.told()
        self.assertEqual({p.to[0] for p in env.posts if p.what == "divulgar"}, {"x"})
        env = market(dataclasses.replace(LE, friends=0), m=V0(), x=Avisa(Notice("m", 9, USD)))
        env.spread_step()
        self.assertEqual([p for p in env.posts if p.what in ("divulgar", "ouvir")], [])

    def test_a_betrayed_trader_may_pay_too(self):
        """O denunciante gasta até 5 % do que perdeu, do que lhe sobrou; o honesto só conta aos contatos."""
        spent = {}
        for victim in (Trader(), Denunciante()):
            env = market(LE, m=Negador())
            a = betrayal(env, victim=victim)
            ag = env.trades[0].agents["A"]
            paid = [p for p in offers(env, "completed")]
            spent[victim.profile] = (len(offers(env)), len(paid), ag.budget - ag.wallet.balance)
            self.assertLessEqual({a, *(p.to[0] for p in paid)}, set(env.shunned["m"]))
        n = due(S, MIL.d_bp) // 20 // USD
        (asked0, paid0, lost0), (asked, paid, lost) = spent.values()
        self.assertEqual((asked0, paid0), (0, 0))
        self.assertAlmostEqual(asked, n, delta=.05 * n)               # menos os contatos dela, que já sabem de graça
        self.assertEqual(lost - lost0, paid * USD)


class TestLying(unittest.TestCase):
    """Acusar quem não traiu é traição ao acusado, e quem abre a prova descobre."""

    def lie(self, params=CRE, signed=False, n=300, wronged=False, coop=0, seed=3, **mods):
        env = market(params, seed=seed, x=Avisa(Notice("m", n, USD, signed)), m=V0(), **mods)
        circle = friends(env, "m", coop)
        if wronged:
            env.wrongs["m", "x"] = 1
        env.spread_step()
        return env, circle

    def test_it_costs_a_cooperation_even_if_nobody_finds_out(self):
        env, _ = self.lie()
        rep = env.report()["mods"]
        self.assertEqual((env.G["x"], rep["x"]["gt"], rep["x"]["lies"], rep["x"]["betrayed"]), (-1, -1, 1, 0))
        self.assertEqual((env.acc_of["x"].owes_work, env.log.stats["m"].betrayed), (0, 0))     # ninguém sabe quem foi
        readers = {p.to[0] for p in offers(env, "completed")}
        self.assertEqual((set(env.shunned["m"]), rep["m"]["fooled"]), (readers, len(readers)))  # e todos acreditaram

    def test_who_believes_stops_cooperating_with_an_innocent(self):
        env, _ = self.lie()
        ag = env.new_agent("B", Trader())
        env.people[ag.handle] = next(iter(env.shunned["m"]))
        self.assertTrue(env.shuns(ag, "m"))

    def test_who_opens_the_proof_finds_none(self):
        env, _ = self.lie(LE)
        self.assertEqual((env.stories["m"][0].believers, dict(env.shunned["m"])), ({}, {}))
        self.assertIsNone(offers(env)[0].ref)                         # a mentira não tem prova a apontar
        warned, = [p for p in env.posts if p.what == "mentira"]
        self.assertEqual((warned.kind, warned.to), ("message", ("m",)))
        self.assertEqual((warned.ref.what, warned.ref.sobre), ("traição", "m"))
        self.assertEqual(env.me(env.acc_of["m"]).slandered, 1)

    def test_signed_it_becomes_a_betrayal_everyone_hears_of(self):
        env, circle = self.lie(LE, signed=True, coop=5)
        x, rep = env.acc_of["x"], env.report()["mods"]
        self.assertEqual((env.G["x"], rep["x"]["gt"], rep["x"]["betrayed"], rep["x"]["lies"]), (-1, -1, 1, 0))
        self.assertEqual((x.owes_work, env.wrongs["x", "m"]), (MIL.free_work, 1))      # e m pode responder uma vez
        readers = {p.to[0] for p in offers(env, "completed")}
        self.assertEqual(set(env.shunned["x"]), {"m", *circle, *readers})     # o caluniado, os contatos e os leitores
        self.assertEqual([d["what"] for _, k, _, d in env.log.events if k == "betrayed"], ["mentira"])
        env.work_off(x, MIL.free_work)
        self.assertEqual(set(env.shunned["x"]), {"m"})                # quitou: só quem ele traiu não volta

    def test_unsigned_nobody_knows_whom_to_blame(self):
        env, _ = self.lie(LE, coop=5)
        self.assertEqual((env.acc_of["x"].owes_work, dict(env.shunned["x"])), (0, {}))
        self.assertEqual(env.report()["mods"]["x"]["lies"], 1)

    def test_the_denial_brings_back_who_believed(self):
        """O caluniado avisa os contatos dele, que avisam os seus: quem acreditou esquece, quem não ouviu fica imune."""
        params = dataclasses.replace(MIL, check_bp=100, trust_bp=BP, stranger_bp=BP, relay_bp=BP)
        env, _ = self.lie(params, n=1000, coop=20)
        lie = env.stories["m"][0]
        self.assertIsNotNone(lie.denial)                              # 1 % de centenas: alguém abriu
        self.assertGreater(len(lie.believers), 50)
        for _ in range(8):
            env.pass_it_on()
        self.assertEqual((lie.believers, dict(env.shunned["m"])), ({}, {}))
        self.assertGreater(len(lie.immune), 990)

    def test_a_popular_moderator_defends_himself_better(self):
        """A diretriz dos amigos também vale aqui: o desmentido alcança quem já cooperou com o caluniado."""
        rare = dataclasses.replace(MIL, check_bp=BP // 20)

        def fooled(coop):
            out = []
            for seed in range(12):
                env, _ = self.lie(rare, n=300, coop=coop, seed=seed)
                for _ in range(10):
                    env.pass_it_on()
                out.append(env.report()["mods"]["m"]["fooled"])
            return statistics.mean(out)
        self.assertLess(fooled(60), .8 * fooled(0))

    def test_lying_to_who_betrayed_you_is_an_answer(self):
        """Uma resposta por traição, sem custo, e o desmentido não acusa quem respondeu."""
        for signed in (False, True):
            with self.subTest(signed=signed):
                env, _ = self.lie(LE, signed=signed, wronged=True)
                self.assertEqual((env.G["x"], env.report()["mods"]["x"]["lies"], env.wrongs["m", "x"]), (0, 0, 0))
                self.assertEqual((env.acc_of["x"].owes_work, dict(env.shunned["x"])), (0, {}))
                self.assertIsNotNone(env.stories["m"][0].denial)

    def test_an_old_betrayal_already_settled_is_a_lie(self):
        env = market(LE, m=Negador(), x=Avisa())
        betrayal(env)
        self.assertEqual(env.G["x"], 0)
        env.pol_of["x"].notices = [Notice("m")]
        env.spread_step()
        self.assertEqual(env.report()["mods"]["x"]["lies"], 0)        # ele deve: é verdade
        env.work_off(env.acc_of["m"], MIL.free_work)
        env.pol_of["x"].notices = [Notice("m")]
        env.spread_step()
        self.assertEqual(env.report()["mods"]["x"]["lies"], 1)        # já compensou

    def test_free_work_does_not_refute_a_lie(self):
        """Quitar traz de volta quem ouviu a verdade; quem acreditou na mentira só volta com o desmentido."""
        env, _ = self.lie()
        fooled = set(env.stories["m"][0].believers)
        env.people["#vitima"] = 0
        env.expose(env.acc_of["m"], "#vitima", "veredito", None)
        self.assertGreater(len(env.shunned["m"]), len(fooled))
        env.work_off(env.acc_of["m"], MIL.free_work)
        self.assertEqual(set(env.shunned["m"]), fooled | {0})

    def test_a_betrayed_moderator_and_his_slanderer_are_not_friends(self):
        env = market(LE, x=Avisa(Notice("m", 50, 100 * USD)), m=V0())
        env.meet("x", "m")
        env.spread_step()
        self.assertNotIn("m", env.contacts("x"))

    def test_the_answer_reaches_the_liar(self):
        """v0 cumpre com todos, menos uma vez com quem o traiu: a comissão que devia ao mentiroso não é paga."""
        env = market(dataclasses.replace(LE, known_mods=1), x=Avisa(Notice("m", 50, 100 * USD)), m=V0())
        env.spread_step()
        self.assertEqual(env.me(env.acc_of["m"]).wronged, {"x": 1})
        env.acc_of["x"].owes_work = 0                                 # como se já tivesse quitado: a comissão é devida
        trade(env, "m", fwd="x")
        env.run(env.height)
        self.assertEqual((env.log.stats["m"].retaliated, env.log.stats["m"].betrayed), (1, 0))


class TestDenying(unittest.TestCase):
    def test_he_may_pay_for_the_denial(self):
        """Um aviso sobre si mesmo é o desmentido da última mentira contra ele; sem mentira, não há o que desmentir."""
        env = market(LE, x=Avisa(Notice("m", 5, 100 * USD, signed=False)), m=Avisa(), z=Avisa(Notice("z", 300, USD)))
        env.spread_step()
        self.assertEqual(env.report()["mods"]["z"]["readers"], 0)
        env.pol_of["m"].notices = [Notice("m", 300, USD)]
        env.spread_step()
        rep, lie = env.report()["mods"]["m"], env.stories["m"][0]
        self.assertAlmostEqual(rep["readers"] / 300, .3, delta=.08)
        self.assertGreaterEqual(len(lie.immune), rep["readers"])
        self.assertEqual((env.G["m"], rep["lies"]), (0, 0))


class TestBaselines(unittest.TestCase):
    def test_the_whistleblower_tells_each_betrayal_once(self):
        env = market(LE, m=Negador(), x=Divulgador())
        env.spread_step()
        self.assertEqual(offers(env), [])
        for k in (1, 2):
            betrayal(env)
            env._renew_offers()
            for _ in range(3):
                env.spread_step()
            self.assertEqual(len({p.frm for p in offers(env)}), 1)
            self.assertAlmostEqual(len(offers(env)), 300 * k, delta=30 * k)
        self.assertEqual((env.G["x"], env.report()["mods"]["x"]["lies"]), (0, 0))

    def test_the_whistleblower_answers_a_lie(self):
        env = market(LE, m=Divulgador(), x=Avisa(Notice("m", 5, 100 * USD, signed=False)))
        for _ in range(3):
            env.spread_step()
        self.assertGreater(env.report()["mods"]["m"]["readers"], 50)

    def test_the_liar_goes_after_his_direct_competitor(self):
        env = ESPECIALISTAS.env({"x": Mentiroso()}, 2)
        rep = env.run(3)
        mine = env.acc_of["x"].offer.classes
        rivals = [m for m, acc in env.acc_of.items() if m != "x" and acc.offer.classes & mine]
        self.assertEqual({p.sobre for p in offers(env)}, set(rivals))
        self.assertEqual((rep["mods"]["x"]["lies"], len(rivals)), (1, 1))

    def test_whole_episodes_add_up(self):
        """Com todos esses tipos no mesmo mercado, as contas fecham e a mesma semente dá o mesmo episódio."""
        w = dataclasses.replace(ESCASSO, rivals=1, population=(("denunciante", .7), ("provocador", .3)))
        for seed in range(3):
            reps = []
            for _ in range(2):
                env = w.env(dict(a=Mentiroso(), b=Mentiroso(assina=True), c=Divulgador(), d=Negador(), e=Ingrato()),
                            seed)
                reps.append(env.run(15))
                self.assertTrue(all(all(x in env.ties[y] for y in env.contacts(x)) for x in list(env.ties)))
                for mod in env.acc_of:
                    count = {}
                    for s in env.stories[mod]:
                        self.assertFalse(set(s.believers) & s.immune)
                        for x in s.believers:
                            count[x] = count.get(x, 0) + 1
                    self.assertTrue(all(env.shunned[mod][x] >= n for x, n in count.items()))
                    self.assertFalse(set(env.contacts(mod)) & set(env.shunned[mod]))
            self.assertEqual(*reps)
            a, b = reps[0]["mods"]["a"], reps[0]["mods"]["b"]
            self.assertGreater(a["lies"], 0)
            self.assertEqual((a["betrayed"], a["flows"]["divulgação"] < 0, b["betrayed"] > 0), (0, True, True))


if __name__ == "__main__":
    unittest.main()
