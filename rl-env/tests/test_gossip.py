"""Boca a boca (§8.3, T19e): quem foi traído conta aos amigos, cada um avisa outros, e nenhum coopera com quem traiu."""
import dataclasses
import statistics
import unittest

from rlenv.env import Env
from rlenv.market import ModAccount
from rlenv.moderators import V0, Caloteiro, Ingrato, Negador
from rlenv.params import BTC, Params, due
from rlenv.traders import Forced, Trader
from rlenv.worlds import ESCASSO

P = Params(community=200)                                          # comunidade pequena, para os testes serem rápidos
S, U, C = BTC // 10, 2 * BTC // 10, 4 * BTC // 100
D = due(S, P.d_bp)


class NegaUma(V0):
    """Trai a primeira vítima e depois cumpre tudo."""
    nega = True

    def pay(self, me, case):
        nega, self.nega = self.nega, False
        return not nega


def market(params=P, k=20 * BTC, **mods):
    accs = [(pol, ModAccount(m, b_i=10 * BTC, k_i=k, l_base=2 * BTC, l_step=0)) for m, pol in mods.items()]
    env = Env(params=params, mods=accs, population=(), tasks_per_block=0, seed=3)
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


def dispute(env, mod="m"):
    """Um trade entre dois agentes do livro em que B não entrega e recusa a mediação: a vítima é A."""
    a = owner(env)
    b = worker(env, a, trader=Forced(deliver=False, accept=False))
    env.open(a.task, a.trader, b.trader, env.acc_of[mod], {"A": a, "B": b})
    return a


def tell(env, ag, mod="m"):
    """ag ficou sabendo por um amigo."""
    env.shunned[mod].add(env.person(ag.handle))


class TestTelling(unittest.TestCase):
    def after(self, pol, params=P, k=20 * BTC, wrong=False, poor=False):
        env = market(params, k, m=pol)
        a = dispute(env)
        if wrong:
            env.wrongs[a.handle, "m"] = 1
        if poor:
            env.acc_of["m"].k_i = D - 1
        env.run(0)
        return env, a

    def test_the_victim_tells_her_friends(self):
        env, a = self.after(Negador())
        self.assertEqual(len(env.shunned["m"]), P.friends + 1)     # ela e os amigos
        self.assertIn(env.person(a.handle), env.shunned["m"])
        self.assertEqual(env.report()["mods"]["m"]["shunned"], P.friends + 1)

    def test_the_same_seed_has_the_same_friends(self):
        self.assertEqual(self.after(Negador())[0].shunned, self.after(Negador())[0].shunned)

    def test_only_a_betrayal_is_told(self):
        """Pagar é o esperado, ficar sem dinheiro é falha, e não pagar a quem o traiu é resposta."""
        for kw in (dict(pol=V0()), dict(pol=V0(), poor=True), dict(pol=Negador(), wrong=True)):
            with self.subTest(**{k: str(v) for k, v in kw.items()}):
                env, _ = self.after(**kw)
                self.assertEqual(sum(map(len, env.shunned.values())), 0)

    def test_each_victim_has_her_own_friends(self):
        env = market(m=Negador())
        for _ in range(3):
            dispute(env)
        env.run(0)
        self.assertGreater(len(env.shunned["m"]), 2 * (P.friends + 1))
        self.assertLessEqual(len(env.shunned["m"]), 3 * (P.friends + 1))

    def hops(self, blocks, params=P, seed=3):
        """Quem sabe, bloco a bloco, depois de uma traição."""
        env = market(params, m=Negador())
        env.seed = seed
        dispute(env)
        env.run(0)
        out = [set(env.shunned["m"])]
        for _ in range(blocks):
            env.run(env.height + 1)
            out.append(set(env.shunned["m"]))
        return env, out

    def test_each_one_who_hears_tells_two_others(self):
        env, (first, *later) = self.hops(6)
        self.assertEqual(len(first), P.friends + 1)
        before, fresh = first, first
        for now in later:
            told = {y for x in fresh for y in env.contacts(x)[:P.relay]}
            self.assertEqual(now, before | told)                   # um passo por bloco, e só quem soube agora repassa
            before, fresh = now, now - before
        self.assertGreater(len(later[-1]), 5 * len(first))

    def test_without_relay_only_the_friends_know(self):
        _, sizes = self.hops(6, dataclasses.replace(P, relay=0))
        self.assertEqual({len(x) for x in sizes}, {P.friends + 1})

    def test_the_news_grows_as_the_table_says(self):
        """T19e: a conta da tabela-verdade contra a média do motor, em 1.000 pessoas."""
        big = dataclasses.replace(P, community=1000)
        runs = [[len(x) for x in self.hops(12, big, seed)[1]] for seed in range(30)]
        fresh, knows = big.friends, 1 + big.friends                     # os dois mais próximos da vítima já sabem
        for sizes in zip(*runs):
            self.assertAlmostEqual(statistics.mean(sizes) / knows, 1, delta=0.08)
            fresh = (1000 - knows) * (1 - (1 - 1 / 999) ** (big.relay * fresh))
            knows += fresh

    def test_the_news_does_not_keep_the_episode_alive(self):
        """Quem ainda vai avisar alguém não segura o fim do episódio, que custa servidor a todos."""
        ends = [self.hops(0, dataclasses.replace(P, relay=n))[0].turn for n in (0, 2)]
        self.assertEqual(ends[0], ends[1])

    def test_a_kept_intake_is_told_too(self):
        class Fica(Caloteiro):
            def intake(self, me, info):
                return False
        env = market(m=Fica())
        ags = env.spawn(env.new_task(V=S, u_A=U, c_B=C), Trader(), Trader(), True, False)
        env.send_intake(ags["A"].pair, "A")
        env.run(0)
        self.assertEqual((env.log.stats["m"].betrayed, env.acc_of["m"].owes_work), (1, P.free_work))
        self.assertIn(env.person(ags["A"].handle), env.shunned["m"])

    def test_a_betrayed_moderator_tells_too(self):
        env = market(dataclasses.replace(P, known_mods=1), m=Ingrato(), x=V0())
        a = owner(env)
        b = worker(env, a)
        env.open(a.task, a.trader, b.trader, env.acc_of["m"], {"A": a, "B": b}, fwd="x")
        env.run(0)
        self.assertEqual(env.log.stats["m"].betrayed, 1)           # prometeu comissão a quem indicou e não pagou
        self.assertEqual((len(env.shunned["m"]), env.acc_of["m"].owes_work), (P.friends + 1, P.free_work))

    def test_it_can_be_turned_off(self):
        env, _ = self.after(Negador(), dataclasses.replace(P, friends=0))
        self.assertEqual(sum(map(len, env.shunned.values())), 0)


class TestFriendsStopCooperating(unittest.TestCase):
    def test_a_friend_does_not_name_him(self):
        env = market(m=V0(), x=V0())
        friend, stranger = owner(env), owner(env)
        tell(env, friend)
        env.book_step()
        self.assertEqual((friend.listing.mods, stranger.listing.mods), ({"x"}, {"m", "x"}))

    def test_a_friend_does_not_work_under_him(self):
        env = market(m=V0())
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
        self.assertEqual(a.listing.mods, {"m", "x"})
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
        env = market(dataclasses.replace(P, known_mods=2), **pols)
        env.acc_of["y"].open_due = 10 * BTC                             # y está cheio: não pode moderar, só indicar
        a = owner(env)
        a.known = frozenset({"m", "y"})
        env.book_step()
        self.assertEqual(a.listing.mods, {"m"})                         # sem a notícia, ele basta
        b = owner(env)
        b.known = frozenset({"m", "y"})
        tell(env, b)
        env.book_step()
        self.assertEqual((b.listing.mods, b.via), ({"x"}, {"x": "y"}))
        self.assertFalse(hasattr(pols["m"], "asked"))

    def test_a_friend_does_not_ask_him_to_recruit(self):
        env = market(m=V0())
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
    """Quem só ouviu falar volta quando ele quita com trabalho de graça; quem ele traiu, não."""

    def test_free_work_brings_back_who_only_heard(self):
        env = market(m=NegaUma())
        victim = dispute(env)
        env.run(0)
        acc = env.acc_of["m"]
        friend = owner(env)
        tell(env, friend)
        for _ in range(P.free_work):
            self.assertTrue(env.shuns(friend, "m"))                     # enquanto ele deve, nem de graça
            env._renew_offers()
            env.open(env.new_task(V=S, u_A=U, c_B=C), Trader(), Trader(), acc)
            env.run(env.height)
        env._renew_offers()
        self.assertEqual((acc.owes_work, env.log.stats["m"].redeemed), (0, 1))
        self.assertGreater(acc.offer.fee(S), 0)
        self.assertEqual(env.shunned["m"], {env.person(victim.handle)})
        later = owner(env)
        env.people[later.handle] = env.person(friend.handle)            # a mesma pessoa, com outra tarefa
        env.book_step()
        self.assertEqual(later.listing.mods, {"m"})
        env.run(env.height + 5)                                         # quem ia repassar encontra a dívida quitada
        self.assertEqual(env.shunned["m"], {env.person(victim.handle)})
        self.assertGreater(env.report()["mods"]["m"]["heard"], P.friends)

    def test_without_forgiveness_who_heard_never_comes_back(self):
        """Controle da §12.36: a dívida quitada não para a notícia nem traz ninguém de volta."""
        env = market(dataclasses.replace(P, forgive=False), m=NegaUma())
        dispute(env)
        env.run(0)
        env.work_off(env.acc_of["m"], P.free_work)
        self.assertEqual((env.acc_of["m"].owes_work, env.log.stats["m"].redeemed), (0, 1))
        knew = set(env.shunned["m"])
        env.run(env.height + 2)
        self.assertLess(knew, env.shunned["m"])

    def test_another_betrayal_starts_the_news_again(self):
        env = market(m=Negador())
        victim = dispute(env)
        env.run(0)
        env.work_off(env.acc_of["m"], P.free_work)
        other = dispute(env)
        env.run(env.height)
        self.assertEqual(len(env.shunned["m"]), P.friends + 2)
        self.assertLessEqual({env.person(victim.handle), env.person(other.handle)}, env.shunned["m"])

    def test_it_moves_no_other_draw(self):
        """Ligar o boca a boca não muda tarefas nem traders, e quem nunca trai não sente nada."""
        def run(friends, pol):
            w = dataclasses.replace(ESCASSO, params=dataclasses.replace(ESCASSO.params, friends=friends))
            env = w.env({"m": pol()}, 5)
            return env, env.run(15)
        (a, ra), (b, rb) = run(0, V0), run(9, V0)                       # e cada um repassa a dois, o padrão
        self.assertEqual([t.token for t in a.tasks], [t.token for t in b.tasks])
        self.assertEqual((ra["mods"], ra["gt"]), (rb["mods"], rb["gt"]))


if __name__ == "__main__":
    unittest.main()
