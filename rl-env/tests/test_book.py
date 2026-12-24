import unittest

from rlenv.book import Wallet
from rlenv.env import Env
from rlenv.market import ModAccount
from rlenv.moderators import V0
from rlenv.params import BP, BTC, Params, frac
from rlenv.signer import Refused
from rlenv.traders import Trader

P = Params(dao_approve_bp=BP)
S = BTC // 10                                  # valor de referência público de cada tarefa nos testes


def make(seed=5):
    acc = ModAccount("m", b_i=10 * BTC, k_i=10 * BTC, l_base=BTC, l_step=0)
    env = Env(params=P, mods=[(V0(), acc)], population=(), tasks_per_block=0, seed=seed)
    env._renew_offers()
    return env


def lister(env, u=2 * S, spread=0, budget=None, deadline=None):
    """A, dono de uma tarefa única (um token), no livro para listá-la."""
    task = env.new_task(V=S, u_A=u, c_B=S, deadline=deadline)
    ag = env.new_agent("A", Trader(), task, spread_bp=spread, budget=budget)
    env.join(ag)
    return ag


def worker(env, costs, budget=None):
    """B no livro, sem tarefa própria; costs: {A: custo de B na tarefa desse A}."""
    ag = env.new_agent("B", Trader(), budget=budget)
    for a, c in costs.items():
        ag.costs[a.task.task_id] = c
    env.join(ag)
    return ag


def price(rate_bp):
    return frac(S, rate_bp)


class TestWallet(unittest.TestCase):
    def test_lock_needs_free_balance(self):
        w = Wallet(100)
        w.lock(60)
        with self.assertRaises(Refused):
            w.lock(41)
        w.unlock(60)
        w.lock(100)
        self.assertEqual(w.free, 0)


class TestTokens(unittest.TestCase):
    def test_tasks_with_the_same_terms_are_distinct_tokens(self):
        def tokens(env):
            return [env.new_task(V=S, u_A=S, c_B=S).token for _ in range(2)]
        got = tokens(make())
        self.assertNotEqual(got[0], got[1])
        self.assertEqual(tokens(make()), got)                    # mesma semente, mesmos tokens

    def test_cost_is_private_to_each_worker_and_token(self):
        def costs(env):
            t1, t2 = env.new_task(V=S, u_A=S, c_B=S // 3), env.new_task(V=S, u_A=S, c_B=S // 3)
            own, other = env.new_agent("B", Trader(), t1), env.new_agent("B", Trader())
            return [env.cost(own, t1), env.cost(own, t2), env.cost(other, t1), env.cost(other, t2)]
        got = costs(make())
        self.assertEqual(got[0], S // 3)                         # na tarefa da própria chegada: c_B
        self.assertEqual(len(set(got[1:])), 3)                   # cada par (B, token) tem o seu custo
        self.assertTrue(all(S // 10 <= c <= 11 * S // 10 for c in got))
        self.assertEqual(costs(make()), got)                     # sorteios iguais para qualquer política

    def test_deadline_closes_the_listing_in_time_to_deliver(self):
        env = make()
        a = lister(env, deadline=4)
        self.assertEqual((env.last_height(a.task), a.expires), (2, 2))   # trade aberto no bloco 3 entregaria no 5
        env.run(0)
        expired = [turn for turn, kind, _, _ in env.log.events if kind == "listing_expired"]
        self.assertEqual(expired, [3 * P.t_b])

    def test_counter_answered_after_the_deadline_does_not_open_a_trade(self):
        env = make()
        a = lister(env, spread=-1000, deadline=4)                 # último bloco útil: 2
        b = env.new_agent("B", Trader())
        b.costs[a.task.task_id] = 93 * S // 100                  # contrapropõe 0,94·S
        env.at(2 * P.t_b, env.join, b)                           # entra no livro no bloco 2
        env.run(4)                                               # renova as ofertas de M_i até o bloco 3
        self.assertEqual(env.log.count("counter_proposed"), 1)  # A só responderia no bloco 3
        self.assertEqual((len(env.trades), env.log.count("counter_refused")), (0, 1))
        self.assertEqual((a.wallet.locked, b.wallet.locked), (0, 0))


class TestListing(unittest.TestCase):
    def test_lister_locks_deposit_until_the_deadline(self):
        env = make()
        a = lister(env, spread=-500)
        env.book_step()
        V = price(9500)
        self.assertEqual((a.listing.rate_bp, a.wallet.locked), (9500, V + frac(V, P.d_bp)))
        self.assertEqual(env.log.count("listed"), 1)
        env.run(0)                                               # ninguém lança: o prazo vence e o depósito volta
        self.assertEqual((a.wallet.locked, a.wallet.balance, len(env.trades)), (0, P.trader_budget, 0))
        self.assertEqual(env.log.count("listing_expired"), 1)

    def test_no_free_balance_no_listing(self):
        env = make()
        a = lister(env, budget=S // 2)
        env.book_step()
        self.assertIsNone(a.listing)
        self.assertEqual(env.log.count("book_refused"), 1)

    def test_lister_lowers_its_price_inside_the_band_until_it_gains(self):
        env = make()
        a = lister(env, u=97 * S // 100)                         # a S não lhe dá ganho; a 0,96·S dá
        env.book_step()
        self.assertEqual(a.listing.rate_bp, 9600)

    def test_workers_do_not_list_capacity(self):
        env = make()
        b = worker(env, {})
        env.book_step()
        self.assertEqual((b.listing, env.log.count("listed")), (None, 0))


class TestTake(unittest.TestCase):
    def test_take_at_listing_price_opens_trade_without_recruiter(self):
        env = make()
        a = lister(env, spread=-500)
        env.book_step()
        b = worker(env, {a: S // 10})
        env.book_step()
        self.assertEqual(len(env.trades), 1)
        tr = env.trades[0]
        self.assertEqual((tr.task.V, tr.task.token, tr.rec, tr.agents), (price(9500), a.task.token, None,
                                                                         {"A": a, "B": b}))
        self.assertEqual(a.listing.state, "working")               # saiu do livro: B trabalha nela
        env.run(0)
        self.assertEqual((tr.outcome, tr.phi, env.G["m"]), ("CC", 1, 1.0))
        for role, ag in (("A", a), ("B", b)):
            self.assertEqual(ag.wallet.locked, 0)
            self.assertEqual(ag.wallet.balance - P.trader_budget, tr.money(role, P))

    def test_worker_picks_the_task_that_gains_it_most_not_the_highest_price(self):
        env = make()
        dear = lister(env, spread=0)                             # paga S, mas é difícil para este B
        easy = lister(env, spread=-800)                          # paga 0,92·S e é fácil
        env.book_step()
        worker(env, {dear: S // 2, easy: S // 10})
        env.book_step()
        self.assertEqual(env.trades[0].agents["A"], easy)
        self.assertEqual(env.trades[0].task.c_B, S // 10)


class TestCounter(unittest.TestCase):
    def test_counter_when_price_does_not_cover_the_workers_cost(self):
        env = make()
        a = lister(env, spread=-1000)                            # paga 0,90·S
        env.book_step()
        b = worker(env, {a: 93 * S // 100})                      # só lhe dá ganho a partir de 0,94·S
        env.book_step()
        self.assertEqual((len(env.trades), b.proposal.rate_bp), (0, 9400))
        self.assertEqual(b.wallet.locked, frac(price(9400), P.d_bp))
        env.book_step()                                          # A responde no bloco seguinte
        self.assertEqual(env.log.count("counter_accepted"), 1)
        self.assertEqual((env.trades[0].task.V, env.trades[0].agents), (price(9400), {"A": a, "B": b}))

    def test_refused_counter_then_worker_moves_to_another_token(self):
        env = make()
        tight = lister(env, u=93 * S // 100, spread=-1000)      # a 0,94·S, A já não ganha nada
        env.book_step()
        b = worker(env, {tight: 93 * S // 100})
        env.book_step()
        env.book_step()
        self.assertEqual((env.log.count("counter_refused"), b.wallet.locked, len(env.trades)), (1, 0, 0))
        other = lister(env)
        b.costs[other.task.task_id] = 93 * S // 100
        env.book_step()                                          # a ordem no bloco é sorteada: B pode agir
        env.book_step()                                          # antes da listagem; no seguinte, a toma
        self.assertEqual(env.trades[0].agents, {"A": other, "B": b})

    def test_no_overlap_no_trade_and_everything_unlocks(self):
        env = make()
        a = lister(env, u=95 * S // 100, spread=-1000)          # paga no máximo 0,94·S
        b = worker(env, {a: 105 * S // 100})                     # só faz por 1,06·S ou mais
        env.run(0)
        self.assertEqual((len(env.trades), env.log.count("counter_refused")), (0, 1))
        self.assertEqual((a.wallet.locked, b.wallet.locked), (0, 0))
        self.assertTrue(a.done and b.done)


class TestNames(unittest.TestCase):
    def test_no_two_agents_share_a_pseudonym(self):
        """Um post é endereçado pelo nome: dois agentes com o mesmo nome leriam os posts um do outro."""
        env = make()
        ags = [env.new_agent("B", Trader()) for _ in range(2_000)]
        self.assertEqual(len({ag.handle for ag in ags}), len(ags))
        self.assertTrue(all(env.agent_of[ag.handle] is ag for ag in ags))


class TestNoBroker(unittest.TestCase):
    def test_workers_cross_match_instead_of_arrival_pairing(self):
        env = make()
        t1 = env.new_task(V=S, u_A=2 * S, c_B=2 * S)             # chegada 1: o B dela não dá conta
        t2 = env.new_task(V=S, u_A=S // 2, c_B=S // 10)          # chegada 2: o A dela não paga a banda
        env.spawn(t1, Trader(), Trader(), True, True)
        b2 = env.spawn(t2, Trader(), Trader(), True, True)["B"]
        b2.costs[t1.task_id] = S // 10
        env.run(0)
        self.assertEqual(len(env.trades), 1)
        tr = env.trades[0]
        self.assertEqual((tr.agents["A"].task, tr.agents["B"], tr.task.c_B), (t1, b2, S // 10))

    def test_book_deal_dissolves_pair_and_refunds_the_intake(self):
        env = make()
        t1 = env.new_task(V=S, u_A=2 * S, c_B=2 * S)
        pair = env.spawn(t1, Trader(), Trader(), True, False)["A"].pair   # A pronto; o B dele, latente e caro
        env.send_intake(pair, "A")
        b2 = env.spawn(env.new_task(V=S, u_A=S // 2, c_B=S // 10), Trader(), Trader(), False, True)["B"]
        b2.costs[t1.task_id] = S // 10
        env.run(0)
        self.assertIsNone(env.trades[0].rec)
        self.assertTrue(pair.done and pair.refunded)
        self.assertEqual(env.log.count("dissolved"), 2)

    def test_recruited_deal_uses_the_listing_price(self):
        env = make()
        a = env.spawn(env.new_task(V=S, u_A=2 * S, c_B=S // 10), Trader(), Trader(), True, False)["A"]
        a.spread_bp = -500
        env.run(0)
        tr = env.trades[0]
        self.assertEqual((tr.rec, tr.recruited, tr.task.V), ("m", frozenset("B"), price(9500)))
        self.assertEqual((a.wallet.locked, a.done), (0, True))


if __name__ == "__main__":
    unittest.main()
