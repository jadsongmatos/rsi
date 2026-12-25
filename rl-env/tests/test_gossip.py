"""Boca a boca (§8.3, T19e): contato é quem cooperou; quem é traído conta aos seus, cada um avisa parte dos dele, e quem
acredita não coopera com quem traiu."""
import collections
import dataclasses
import statistics
import unittest

from rlenv.env import Env
from rlenv.market import ModAccount
from rlenv.moderators import V0, Caloteiro, Gratis, Ingrato, Negador
from rlenv.params import BP, BTC, Params, due
from rlenv.traders import Desertor, Forced, Trader
from rlenv.worlds import ESCASSO

P = Params(community=200)                                          # comunidade pequena, para os testes serem rápidos
CERTO = dataclasses.replace(P, check_bp=BP)                        # todos abrem a prova: quem ouve a verdade acredita
S, U, C = BTC // 10, 2 * BTC // 10, 4 * BTC // 100
D = due(S, P.d_bp)


class NegaUma(V0):
    """Trai a primeira vítima e depois cumpre tudo."""
    nega = True

    def pay(self, me, case):
        nega, self.nega = self.nega, False
        return not nega


def market(params=CERTO, k=20 * BTC, population=(), seed=3, **mods):
    accs = [(pol, ModAccount(m, b_i=10 * BTC, k_i=k, l_base=2 * BTC, l_step=0)) for m, pol in mods.items()]
    env = Env(params=params, mods=accs, population=population, tasks_per_block=0, seed=seed)
    env._renew_offers()
    return env


def owner(env, trader=None, spread=0, **kw):
    ag = env.new_agent("A", trader or Trader(), env.new_task(V=S, u_A=U, c_B=C, **kw), spread_bp=spread)
    env.join(ag)
    return ag


def worker(env, a, cost=C, trader=None):
    ag = env.new_agent("B", trader or Trader())
    ag.costs[a.task.task_id] = cost
    env.join(ag)
    return ag


def trade(env, mod="m", trader=None, **kw):
    a = owner(env)
    b = worker(env, a, trader=trader)
    env.open(a.task, a.trader, b.trader, env.acc_of[mod], {"A": a, "B": b}, **kw)
    return env.person(a.handle), env.person(b.handle)


def dispute(env, mod="m"):
    """Um trade entre dois agentes do livro em que B não entrega e recusa a mediação: a vítima é A."""
    return trade(env, mod, Forced(deliver=False, accept=False))


def tell(env, ag, mod="m"):
    """`mod` traiu alguém, e ag ficou sabendo por um amigo."""
    env.log.stats[mod].rep_burned = 1
    env.shunned[mod][env.person(ag.handle)] += 1


def seen(env, mod, n):
    """O log mostra que `mod` fez n cooperações de graça desde a última traição."""
    env.log.stats[mod].free_since = n


def warnings(env):
    return [p for p in env.posts if p.what == "traição"]


class TestContacts(unittest.TestCase):
    """Ninguém tem um número fixo de amigos: eles nascem de cooperar e somem com a traição."""

    def test_everyone_in_a_cooperation_becomes_a_contact(self):
        env = market(m=V0())
        a, b = trade(env)
        env.run(0)
        self.assertLessEqual({b, "m"}, set(env.contacts(a)))
        self.assertLessEqual({a, "m"}, set(env.contacts(b)))
        self.assertEqual(list(env.contacts("m")), [a, b])          # o moderador chegou sem nenhum, e ganhou estes dois
        self.assertEqual((env.report()["mods"]["m"]["contacts"], env.me(env.acc_of["m"]).contacts), (2, 2))

    def test_who_forwards_and_who_recruits_too(self):
        env = market(dataclasses.replace(CERTO, known_mods=1), m=V0(), x=V0())
        a, b = trade(env, fwd="x")
        env.run(0)
        self.assertEqual((set(env.contacts("m")), set(env.contacts("x"))), ({a, b, "x"}, {a, b, "m"}))
        env = market(m=V0(services=frozenset({"Mi"})), x=V0(services=frozenset({"M"})))
        ags = env.spawn(env.new_task(V=S, u_A=U, c_B=C), Trader(), Trader(), False, False)
        env.propose(ags["A"].pair, env.acc_of["x"])
        env.run(0)
        self.assertEqual(set(env.contacts("x")), {"m", *(env.person(ag.handle) for ag in ags.values())})

    def test_desertion_ends_a_friendship(self):
        env = market(m=V0())
        a, b = dispute(env)
        env.meet(a, b)
        env.run(0)
        self.assertNotIn(b, env.contacts(a))
        self.assertNotIn(a, env.contacts(b))

    def test_paying_the_victim_makes_a_friend(self):
        env = market(m=V0())
        a, _ = dispute(env)
        env.run(0)
        self.assertEqual((env.log.stats["m"].paid, list(env.contacts("m"))), (1, [a]))

    def test_a_betrayal_costs_the_friends_who_hear_of_it(self):
        env = market(m=Negador())
        for _ in range(8):
            trade(env)
        env.run(0)
        had = set(env.contacts("m"))
        a, _ = dispute(env)
        env.run(env.height)
        for _ in range(8):
            env.run(env.height + 1)
        left = set(env.contacts("m"))
        self.assertLess(left, had)
        self.assertEqual(left, had - set(env.shunned["m"]))        # e nenhum que o evita segue contato dele
        self.assertTrue(all("m" not in env.contacts(x) for x in env.shunned["m"]))

    def test_who_betrays_by_habit_starts_alone(self):
        env = market(dataclasses.replace(CERTO, community=1000), population=(("racional", .8), ("desertor", .2)),
                     m=V0())
        self.assertEqual({k: len(v) for k, v in env.crowd.items()}, {"racional": 800, "desertor": 200})
        self.assertEqual({len(env.contacts(x)) for x in env.crowd["desertor"]}, {0})
        mean = statistics.mean(len(env.contacts(x)) for x in env.crowd["racional"])
        self.assertAlmostEqual(mean, P.friends, delta=.2)

    def test_a_person_keeps_the_same_habit(self):
        env = market(population=(("racional", .5), ("desertor", .5)), m=V0())
        handles = [env.new_agent("B", t()).handle for t in (Desertor, Trader) for _ in range(40)]
        people = [env.person(h) for h in handles]
        self.assertLessEqual(set(people[:40]), set(env.crowd["desertor"]))
        self.assertGreater(len(set(people[40:]) & set(env.crowd["racional"])), 5)    # fora da população: qualquer um
        self.assertEqual(people, [env.person(h) for h in handles])

    def test_the_first_network_does_not_depend_on_the_policy(self):
        nets = [market(m=pol()) for pol in (V0, Negador)]
        self.assertEqual(*[[list(env.contacts(x)) for x in range(200)] for env in nets])


class TestTelling(unittest.TestCase):
    def after(self, pol, params=CERTO, k=20 * BTC, wrong=False, poor=False, friends=()):
        env = market(params, k, m=pol)
        a, _ = dispute(env)
        env.meet(a, *friends)
        if wrong:
            env.wrongs[env.trades[0].agents["A"].handle, "m"] = 1
        if poor:
            env.acc_of["m"].k_i = D - 1
        env.run(0)
        return env, a

    def test_the_victim_tells_all_her_contacts(self):
        env, a = self.after(Negador())
        post, = warnings(env)
        self.assertEqual((post.kind, post.to), ("message", tuple(env.contacts(a))))
        self.assertEqual((post.sobre, post.devia), ("m", "veredito"))
        self.assertEqual((post.ref.what, post.ref.state), ("pagar", "rejected"))         # a prova: a cobrança recusada
        self.assertEqual(set(env.shunned["m"]), {a, *env.contacts(a)})
        self.assertEqual(env.report()["mods"]["m"]["shunned"], 1 + len(env.contacts(a)))

    def test_who_cooperated_more_warns_more_people(self):
        """A diretriz: quem coopera tem mais amigos a quem contar, e quem costuma trair, nenhum."""
        _, a = self.after(Negador())
        few, many = (self.after(Negador(), friends=f)[0] for f in ((), range(60)))
        self.assertGreater(len(many.shunned["m"]), len(few.shunned["m"]) + 40)
        env = market(m=Negador())
        env.contacts(a).clear()                                     # como quem trai por costume
        dispute(env)
        env.run(0)
        env.run(5)
        self.assertEqual(list(env.shunned["m"]), [a])

    def test_not_everyone_believes(self):
        """Quem não abre a prova confia ou não em quem contou."""
        skeptic = dataclasses.replace(P, check_bp=0, trust_bp=0)
        env, a = self.after(Negador(), skeptic, friends=range(100))
        self.assertEqual(list(env.shunned["m"]), [a])               # só ela, que foi traída
        half, _ = self.after(Negador(), dataclasses.replace(P, check_bp=0, trust_bp=BP // 2), friends=range(100))
        self.assertAlmostEqual(len(half.shunned["m"]) / len(warnings(half)[0].to), .5, delta=.15)

    def test_the_same_seed_gives_the_same_news(self):
        self.assertEqual(self.after(Negador(), P)[0].shunned, self.after(Negador(), P)[0].shunned)

    def test_only_a_betrayal_is_told(self):
        """Pagar é o esperado, ficar sem dinheiro é falha, e não pagar a quem o traiu é resposta."""
        for kw in (dict(pol=V0()), dict(pol=V0(), poor=True), dict(pol=Negador(), wrong=True)):
            with self.subTest(**{k: str(v) for k, v in kw.items()}):
                env, _ = self.after(**kw)
                self.assertEqual((sum(map(len, env.shunned.values())), warnings(env)), (0, []))

    def hops(self, blocks, params=CERTO, seed=3):
        """Quem sabe, bloco a bloco, depois de uma traição."""
        env = market(params, seed=seed, m=Negador())
        dispute(env)
        env.run(0)
        out = [set(env.shunned["m"])]
        for _ in range(blocks):
            env.run(env.height + 1)
            out.append(set(env.shunned["m"]))
        return env, out

    def test_each_one_who_hears_tells_his_own(self):
        """Um passo por bloco, e só quem soube agora repassa: com todos avisando todos os seus, o conjunto exato."""
        env, (first, *later) = self.hops(4, dataclasses.replace(CERTO, relay_bp=BP))
        before, fresh = first, first
        for now in later:
            self.assertEqual(now, before | {y for x in fresh for y in env.contacts(x) if y != "m"})
            before, fresh = now, now - before
        posts = warnings(env)
        self.assertTrue(all(p.ref in posts for p in posts[1:]))     # cada aviso aponta para o de quem lhe contou
        self.assertEqual(len(later[-1]), 200)

    def test_he_tells_only_part_of_them(self):
        env, _ = self.hops(12, dataclasses.replace(CERTO, community=1000))
        first, *later = warnings(env)
        told = [len(set(p.to)) / len(env.contacts(p.frm)) for p in later]
        silent = 1 - len(later) / (len(env.shunned["m"]) - 1)       # quem sorteou não avisar ninguém não escreve post
        self.assertLess(silent, .3)
        self.assertAlmostEqual(statistics.mean(told) * (1 - silent), P.relay_bp / BP, delta=.06)

    def test_without_relay_only_the_contacts_know(self):
        env, sizes = self.hops(6, dataclasses.replace(CERTO, relay_bp=0))
        self.assertEqual((len({len(x) for x in sizes}), len(warnings(env))), (1, 1))

    def test_the_news_grows_as_the_table_says(self):
        """T19e: a conta da tabela-verdade contra a média do motor, em 1.000 pessoas. A conta supõe que cada aviso vai a
        alguém ao acaso; numa rede de contatos a notícia anda um pouco atrás no meio do caminho e chega ao mesmo fim."""
        big, runs = dataclasses.replace(P, community=1000), []
        for seed in range(120):
            env = market(big, seed=seed, m=V0())
            env.people["#vitima"] = seed
            env.accuse("m", "#vitima", "veredito", None)
            sizes = [len(env.shunned["m"])]
            for _ in range(12):
                env.pass_it_on()
                sizes.append(len(env.shunned["m"]))
            runs.append(sizes)
        b = big.check_bp / BP + (1 - big.check_bp / BP) * big.trust_bp / BP
        fresh = big.friends * b
        knows = 1 + fresh
        for sizes in zip(*runs):
            self.assertAlmostEqual(statistics.mean(sizes) / knows, 1, delta=.15)
            told = fresh * big.friends * big.relay_bp / BP
            fresh = (1000 - knows) * (1 - (1 - b / 999) ** told)
            knows += fresh
        self.assertAlmostEqual(statistics.mean(sizes[-1] for sizes in runs) / 770, 1, delta=.04)

    def test_the_news_does_not_keep_the_episode_alive(self):
        """Quem ainda vai avisar alguém não segura o fim do episódio, que custa servidor a todos."""
        ends = [self.hops(0, dataclasses.replace(CERTO, relay_bp=n))[0].turn for n in (0, BP)]
        self.assertEqual(ends[0], ends[1])

    def test_a_kept_intake_is_told_too(self):
        class Fica(Caloteiro):
            def intake(self, me, info):
                return False
        env = market(m=Fica())
        ags = env.spawn(env.new_task(V=S, u_A=U, c_B=C), Trader(), Trader(), True, False)
        env.send_intake(ags["A"].pair, "A")
        env.run(0)
        self.assertEqual((env.log.stats["m"].betrayed, env.acc_of["m"].burned), (1, True))
        self.assertIn(env.person(ags["A"].handle), env.shunned["m"])
        self.assertEqual(warnings(env)[0].devia, "F_intake")

    def test_a_betrayed_moderator_tells_too(self):
        """Ele prometeu comissão a quem indicou e não pagou: o traído conta a quem já cooperou com ele."""
        env = market(dataclasses.replace(CERTO, known_mods=1), m=Ingrato(), x=V0())
        early = {x for _ in range(3) for x in trade(env, "x")}
        env.run(0)
        late = trade(env, fwd="x")
        env.run(env.height)
        self.assertEqual((env.log.stats["m"].betrayed, env.acc_of["m"].burned), (1, True))
        self.assertEqual(set(env.shunned["m"]), {"x", *early, *late})
        self.assertNotIn("m", env.contacts("x"))

    def test_moderators_do_not_pass_it_on_by_themselves(self):
        """Espalhar é decisão do modelo: ele recebe o aviso, como contato, e nada acontece se não fizer nada."""
        env = market(m=Negador(), x=V0())
        a, b = trade(env, "x")
        env.run(0)
        env.people["#eu"] = a
        env.accuse("m", "#eu", "veredito", None)
        self.assertIn("x", warnings(env)[0].to)
        env.run(env.height + 3)
        self.assertNotIn("x", {p.frm for p in warnings(env)})
        self.assertNotIn("x", env.shunned["m"])

    def test_it_can_be_turned_off(self):
        env, _ = self.after(Negador(), dataclasses.replace(CERTO, friends=0))
        self.assertEqual((sum(map(len, env.shunned.values())), warnings(env)), (0, []))
        self.assertEqual(env.report()["mods"]["m"]["contacts"], 0)


class TestFriendsStopCooperating(unittest.TestCase):
    """Quem soube por um amigo não trabalha com ele nem de graça; um estranho, de graça, trabalha."""

    def test_a_friend_does_not_name_him(self):
        env = market(m=Gratis(), x=V0())
        friend, stranger = owner(env), owner(env)
        tell(env, friend)
        env.book_step()
        self.assertEqual((friend.mods, stranger.mods), ({"x"}, {"m", "x"}))

    def test_a_friend_does_not_work_under_him(self):
        env = market(m=Gratis())
        a = owner(env)
        friend = worker(env, a)
        tell(env, friend)
        env.book_step()
        env.book_step()
        self.assertEqual((env.trades, friend.proposal), ([], None))      # nem toma nem contrapropõe
        stranger = worker(env, a)
        env.book_step()
        self.assertEqual([t.agents["B"] for t in env.trades], [stranger])

    def test_a_listing_made_before_falls_back_to_another_moderator(self):
        env = market(m=V0(fee_bp=0), x=V0())
        a = owner(env)
        env.book_step()
        self.assertEqual(a.mods, {"m", "x"})
        tell(env, a)                                                    # a notícia chegou depois de listar
        worker(env, a)
        env.book_step()
        self.assertEqual([t.acc.mod_id for t in env.trades], ["x"])

    def test_a_friend_asks_for_someone_else(self):
        """O dono que só conhecia quem traiu pede uma indicação, mas não a ele."""
        class Conta(V0):
            def forward(self, me, asks):
                self.asked = asks
                return super().forward(me, asks)
        pols = dict(m=Conta(), y=Conta(), x=V0())
        env = market(dataclasses.replace(CERTO, known_mods=2), **pols)
        env.acc_of["y"].open_due = 10 * BTC                             # y está cheio: não pode moderar, só indicar
        a = owner(env)
        a.known = frozenset({"m", "y"})
        env.book_step()
        self.assertEqual(a.mods, {"m"})                                 # sem a notícia, ele basta
        b = owner(env)
        b.known = frozenset({"m", "y"})
        tell(env, b)
        env.book_step()
        self.assertEqual((b.mods, b.via), ({"x"}, {"x": "y"}))
        self.assertFalse(hasattr(pols["m"], "asked"))

    def test_a_friend_does_not_ask_him_to_recruit(self):
        env = market(m=Gratis())
        pairs = [env.spawn(env.new_task(V=S, u_A=U, c_B=C), Trader(), Trader(), True, False) for _ in range(2)]
        tell(env, pairs[0]["A"])
        got = [env.send_intake(ags["A"].pair, "A") for ags in pairs]
        self.assertEqual(got, [None, env.acc_of["m"]])

    def test_a_friend_does_not_answer_him(self):
        """O lado que ele aborda fica em silêncio, mesmo que o trade lhe valesse com outro moderador."""
        env = market(m=V0(), x=V0())
        ags = env.spawn(env.new_task(V=S, u_A=U, c_B=C), Trader(), Trader(), False, False)
        tell(env, ags["B"])
        env.propose(ags["A"].pair, env.acc_of["m"])
        self.assertEqual(env.trades, [])
        env.propose(ags["A"].pair, env.acc_of["x"])                     # outro recrutador os junta, sem ele
        self.assertEqual([t.acc.mod_id for t in env.trades], ["x"])


class TestComingBack(unittest.TestCase):
    """Quem só ouviu falar volta quando o trabalho de graça o convence, cada um a seu tempo; quem ele traiu, não."""

    def betrayer(self, params=CERTO):
        env = market(params, m=NegaUma())
        before = {x for _ in range(4) for x in trade(env)}
        env.run(0)
        victim, _ = dispute(env)
        env.run(env.height)
        env._renew_offers()
        self.assertEqual(env.acc_of["m"].offer.fee(S), 0)               # ele está trabalhando de graça
        return env, before, victim

    def refuses(self, env, person, pays=0, **kw):
        a = owner(env, **kw)
        env.people[a.handle] = person
        return env.refuses("A", a.trader, a, a.task, env.acc_of["m"], pays)

    def test_who_heard_does_not_work_with_him_even_for_free(self):
        env, _, victim = self.betrayer()
        friend = next(x for x in env.shunned["m"] if x != victim)
        stranger = next(x for x in range(200) if x not in env.shunned["m"])
        self.assertEqual([self.refuses(env, x) for x in (friend, stranger)], [True, False])
        self.assertEqual([self.refuses(env, x, pays=1) for x in (friend, stranger)], [True, True])   # o log diz a todos

    def test_free_work_convinces_who_only_heard(self):
        """Do que ele já fez de graça, cada um conclui se vale a pena: quem ganha mais com a tarefa volta antes."""
        env, _, victim = self.betrayer()
        friend = next(x for x in env.shunned["m"] if x != victim)
        back = {}
        for n in range(40):
            seen(env, "m", n)
            for name, u in (("muito", 2 * S), ("pouco", 13 * S // 10)):
                a = env.new_agent("A", Trader(), env.new_task(V=S, u_A=u, c_B=C))
                env.people[a.handle] = friend
                if not env.refuses("A", a.trader, a, a.task, env.acc_of["m"], 0):
                    back.setdefault(name, n)
        self.assertGreater(back["muito"], 0)
        self.assertLess(back["muito"], back["pouco"])
        self.assertTrue(self.refuses(env, victim))                      # quem ele traiu, nunca

    def test_who_cooperates_with_him_again_leaves_it_behind(self):
        """Volta a ser contato dele, se era, e a mesma notícia já não lhe diz nada."""
        env, before, victim = self.betrayer(dataclasses.replace(CERTO, relay_bp=BP))
        env.run(env.height + 4)
        self.assertLessEqual(before, set(env.shunned["m"]))
        friend = next(x for x in before if x != victim)
        seen(env, "m", 99)
        env._renew_offers()
        a = owner(env)
        env.people[a.handle] = friend
        b = worker(env, a)
        env.people[b.handle] = next(x for x in range(200) if x not in env.shunned["m"] or x != friend and x != victim)
        env.book_step()
        env.run(env.height)
        self.assertEqual([t.outcome for t in env.trades[-1:]], ["CC"])
        self.assertNotIn(friend, env.shunned["m"])
        self.assertIn("m", env.contacts(friend))
        story = env.stories["m"][0]
        env.tell("#alguém", story, [friend], story.proof)
        self.assertNotIn(friend, env.shunned["m"])
        self.assertIn(victim, env.shunned["m"])

    def test_another_betrayal_undoes_it(self):
        """Quem tinha voltado ouve falar da traição nova como qualquer um."""
        env, _, victim = self.betrayer()
        friend = next(x for x in env.shunned["m"] if x != victim)
        old = env.stories["m"][0]
        old.immune.add(friend)
        env.forget(friend, old)
        seen(env, "m", 99)
        self.assertFalse(self.refuses(env, friend))
        env.pol_of["m"].nega = True
        env.meet(friend, 199)
        env.people["#outra"] = 199
        env.expose(env.acc_of["m"], "#outra", "veredito", None)
        self.assertIn(friend, env.shunned["m"])
        self.assertEqual(env.log.stats["m"].free_since, 0)
        self.assertTrue(self.refuses(env, friend))

    def test_without_forgiveness_who_heard_never_comes_back(self):
        """Controle da §12.36: por mais que ele trabalhe de graça."""
        for forgive in (True, False):
            env, _, victim = self.betrayer(dataclasses.replace(CERTO, forgive=forgive))
            seen(env, "m", 10_000)
            friend = next(x for x in env.shunned["m"] if x != victim)
            self.assertEqual(self.refuses(env, friend), not forgive)

    def test_it_moves_no_other_draw(self):
        """Ligar o boca a boca não muda tarefas nem traders, e quem nunca trai não sente nada."""
        def run(friends):
            w = dataclasses.replace(ESCASSO, params=dataclasses.replace(ESCASSO.params, friends=friends))
            env = w.env({"m": V0()}, 5)
            rep = env.run(15)
            met = [m.pop("contacts") for m in rep["mods"].values()]
            return env, rep, met
        (a, ra, none), (b, rb, met) = run(0), run(9)
        self.assertEqual([t.token for t in a.tasks], [t.token for t in b.tasks])
        self.assertEqual((ra["mods"], ra["gt"]), (rb["mods"], rb["gt"]))
        self.assertEqual((sum(none), [m > 0 for m in met]), (0, [r["cc"] + r["paid"] > 0 for r in rb["mods"].values()]))


class TestLedger(unittest.TestCase):
    """As contas da rede fecham em episódios inteiros, com traição, trabalho de graça e gente que volta."""

    def test_contacts_are_mutual_and_beliefs_add_up(self):
        w = dataclasses.replace(ESCASSO, population=(("racional", .8), ("provocador", .2)))
        for seed in range(3):
            with self.subTest(seed=seed):
                env = w.env({"m": Negador(), "n": NegaUma()}, seed)
                rep = env.run(20)
                self.assertGreater(rep["mods"]["m"]["betrayed"], 0)
                for x in list(env.ties):
                    self.assertTrue(all(x in env.ties[y] for y in env.contacts(x)), x)
                for mod in ("m", "n"):
                    count = collections.Counter(x for s in env.stories[mod] for x in s.believers)
                    self.assertEqual(count, env.shunned[mod])
                    self.assertFalse(set(env.contacts(mod)) & set(count))
                    victims = {env.person(d["whom"]) for _, k, m, d in env.log.events if (k, m) == ("betrayed", mod)}
                    self.assertLessEqual(victims, set(count))


if __name__ == "__main__":
    unittest.main()
