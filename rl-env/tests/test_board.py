"""O quadro (§3.2, T21): um mecanismo só, o do a2afs, para tudo o que os agentes pedem e dizem uns aos outros."""
import collections
import dataclasses
import random
import unittest
from pathlib import Path

from rlenv.board import Post, agent_id
from rlenv.env import Env
from rlenv.market import ModAccount, Offer
from rlenv.moderators import V0, Caloteiro, Ingrato, Mentiroso, Negador, Predador
from rlenv.params import BTC, Params, mediated_split
from rlenv.recruit import PairInfo
from rlenv.traders import Forced, Sabotador, Trader
from rlenv.worlds import ESPECIALISTAS, FARTO

TABELA = Path(__file__).resolve().parents[2] / "tabela-verdade-sem-contestacao.md"
FINAL = {"completed", "rejected", "canceled", "failed"}
CHEIO = dataclasses.replace(                          # tudo o que o motor sabe fazer, num mercado só
    ESPECIALISTAS, params=dataclasses.replace(ESPECIALISTAS.params, ready_a_bp=5000, ready_b_bp=5000),
    population=(("racional", 0.7), ("desertor", 0.1), ("provocador", 0.1), ("sabotador", 0.1)))


def market(*pols, params=None):
    mods = [(pol, ModAccount(f"m{i}" if i else "m", b_i=10 * BTC, k_i=10 * BTC, l_base=BTC, l_step=0))
            for i, pol in enumerate(pols)]
    env = Env(params or Params(), mods, population=(), tasks_per_block=0, seed=3)
    env._renew_offers()
    return env


def episode(pol, world=CHEIO, seed=2, blocks=25):
    env = world.env({"m": pol()}, seed)
    env.run(blocks)
    return env


class TestText(unittest.TestCase):
    """O texto de um post é o que o a2afs serve em board/<seq>; o leitor dele confere em traces/a2afs."""

    def test_a_post_is_headers_a_blank_line_and_the_body(self):
        lst = Post(7, 16, "#4C91", (), "brief", "tarefa", due=40, body=dict(token="ab12", V=5, mods=frozenset("yx")))
        self.assertEqual(lst.text(8), "Seq: 7\nDate: 2026-01-01T00:20:00.000Z\nFrom: t-4c91\nKind: brief\n"
                                      "Due: 2026-01-01T00:50:00.000Z\n\nassunto=tarefa token=ab12 V=5 mods=\"x y\"")
        ans = Post(9, 16, "so-moderador", ("#4C91",), "result", "indicar", ref=lst, introduces="Rival 1")
        self.assertEqual(ans.text(8), "Seq: 9\nDate: 2026-01-01T00:20:00.000Z\nFrom: so-moderador\nTo: t-4c91\n"
                                      "Kind: result\nRef: 7\nIntroduces: rival-1\n\nassunto=indicar")

    def test_a_review_says_what_to_check_and_what_was_found(self):
        job = Post(7, 16, "#4C91", (), "brief", "tarefa")
        ask = Post(8, 16, "#4C91", ("m",), "brief", "mediar", ref=job, due=40, review=job)
        self.assertEqual(ask.text(8).split("\n\n")[0].splitlines()[-2:], ["Due: 2026-01-01T00:50:00.000Z", "Review: 7"])
        ans = Post(9, 16, "m", ("#4C91",), "result", "mediar", ref=ask, review="fault")
        self.assertEqual(ans.text(8).split("\n\n")[0].splitlines()[-2:], ["Ref: 8", "Review: fault"])

    def test_what_the_policy_reads_is_spelled_out(self):
        offer = Offer("m", frozenset({"t"}), 1, 2, 100, 10)
        text = Post(1, 0, "m", (), "message", "oferta", body=dict(args=(offer,))).text(8)
        self.assertIn(" fee_bp=100 ", text)
        self.assertNotIn("lam_bp", text)                               # sem valor, não se escreve
        pairs = Post(1, 0, "system", ("m",), "system", "pares",
                     body=dict(args=([PairInfo(i, "t", 5, True, False, None) for i in (3, 4)],))).text(8)
        self.assertEqual(pairs.split("\n\n")[1], "assunto=pares\npid=3 tau=t V=5 ready_A=sim ready_B=não\n"
                                                  "pid=4 tau=t V=5 ready_A=sim ready_B=não")

    def test_names_are_a2afs_ids(self):
        self.assertEqual([agent_id(x) for x in ("#4C91", 17, "rival1", "p3A", "avaliado")],
                         ["t-4c91", "p-17", "rival1", "p3a", "avaliado"])


class TestStates(unittest.TestCase):
    def test_a_request_is_a_task(self):
        env = market(V0())
        ask = lambda **kw: env.post("#A", "m", "brief", "teste", **kw)  # noqa: E731
        done, no, silent, wip = ask(), ask(), ask(), ask()
        self.assertEqual(env.inbox("m"), [done, no, silent, wip])
        env.reply(done, True)
        env.reply(no, False)
        self.assertIsNone(env.reply(silent, None))
        env.accept(wip, until=9)
        self.assertEqual([p.state for p in (done, no, silent, wip)], ["completed", "rejected", "canceled", "working"])
        self.assertEqual((env.inbox("m"), wip.until), ([], 9))
        env.reply(wip, "feito")
        last = env.posts[-1]
        self.assertEqual((wip.state, last.kind, last.frm, last.to, last.ref, last.valor),
                         ("completed", "result", "m", ("#A",), wip, "feito"))

    def test_silence_waits_for_the_deadline(self):
        env, late = market(V0()), []
        kept, missed = (env.post("#A", "m", "brief", "teste", due=4) for _ in range(2))
        for p in (kept, missed):
            env.reply(p, None)
            env.expect(p, late.append, p)
        env.at(3, env.reply, kept, True)
        env.run(0)
        self.assertEqual((kept.state, missed.state, late), ("completed", "canceled", [missed]))

    def test_a_review_is_answered_only_by_what_was_found(self):
        """Como no a2afs: um `result` que não diz `good` nem `fault` não responde a uma conferência."""
        env = market(V0())
        job = env.post("#A", "#B", "brief", "tarefa")
        said, mute, no = (env.post("#A", "m", "brief", "arbitrar", ref=job, review=job) for _ in range(3))
        env.reply(said, "B", review="good")
        self.assertIsNone(env.reply(mute, "talvez", review=None))
        env.reply(no, False, review=None)
        self.assertEqual([p.state for p in (said, mute, no)], ["completed", "canceled", "rejected"])
        self.assertEqual([(p.kind, p.review) for p in env.posts[-2:]], [("result", "good"), ("reject", None)])

    def test_a_post_does_not_change(self):
        p = Post(1, 0, "m", (), "message", "oferta", body=dict(V=5))
        with self.assertRaises(TypeError):
            p.body["V"] = 6
        self.assertEqual((p.V, hasattr(p, "u_A")), (5, False))


class TestEverythingIsAPost(unittest.TestCase):
    """Nada acontece entre dois agentes sem um post, e cada pedido tem um desfecho."""

    @classmethod
    def setUpClass(cls):
        class Trai(Negador, Caloteiro, Ingrato):
            pass
        cls.envs = [episode(V0), episode(Trai), episode(V0, dataclasses.replace(FARTO, population=(
            ("racional", 0.7), ("provocador", 0.3))))]

    def test_every_request_ends(self):
        for env in self.envs:
            self.assertEqual({p.state for p in env.posts if p.kind == "brief"} - FINAL, set())
            self.assertEqual([p.seq for p in env.posts], list(range(1, len(env.posts) + 1)))

    def test_only_who_was_asked_answers(self):
        for env in self.envs:
            for p in env.posts:
                if p.kind in ("result", "reject") and p.what != "tarefa":     # a tarefa é de quem a tomou
                    self.assertEqual((p.ref.kind, p.ref.what, p.ref.to), ("brief", p.what, (p.frm,)))
                    self.assertIn(p.ref.frm, p.to)

    def test_the_board_tells_what_the_log_counts(self):
        """Cada evento público tem o seu post, e não há post de interação que o log não conte."""
        total = collections.Counter()
        for env in self.envs:
            n = collections.Counter((p.what, p.kind) for p in env.posts)
            lists = sum(p.what == "tarefa" and p.kind == "brief" and not p.to for p in env.posts)
            log = env.log.count
            pairs = {
                "listagens": (lists, log("listed")),
                "contrapropostas": (n["preço", "brief"], log("counter_proposed")),
                "contrapropostas aceitas": (n["preço", "result"], log("counter_accepted")),
                "trades": (n["trade", "message"], log("trades")),
                "entregas": (n["tarefa", "result"], log("valid_deliveries")),
                "contratações": (n["moderar", "brief"], log("trades") + log("case_refused") + sum(
                    "agents" in d for _, k, _, d in env.log.events if k == "book_refused")),
                "mediações": (n["mediar", "brief"], log("med_opened")),
                "propostas de acordo": (n["mediar", "result"], log("med_proposed")),
                "arbitragens": (n["arbitrar", "brief"], log("arbitrations")),
                "pagamentos": (n["pagar", "result"], log("paid") + log("paid_wrong")),
                "reembolsos": (n["reembolso", "result"] + n["compensação", "result"], log("reimbursed")),
                "pedidos a recrutador": (n["recrutar", "brief"], log("intakes")),
                "devoluções pedidas": (n["devolver", "brief"], log("refund_owed")),
                "devoluções": (n["devolver", "result"], log("refund_honored")),
                "propostas a não prontos": (n["propor", "brief"], log("proposals")),
                "recusas assinadas": (n["propor", "reject"], log("cm_burned")),
                "indicações": (n["indicar", "result"], log("forwarded") + log("forward_declined")),
                "comissões": (n["comissão", "brief"], log("ref_owed")),
                "comissões pagas": (n["comissão", "result"], log("ref_paid")),
                "lastro": (n["lastro", "message"], log("lastro"))}
            for name, (board, counted) in pairs.items():
                self.assertEqual(board, counted, name)
                total[name] += board
        self.assertEqual({k for k, v in total.items() if not v}, set())       # os três episódios passam por tudo

    def test_a_verdict_is_a_review_of_the_task(self):
        """Mediar e arbitrar são conferir o trabalho de B: `good` se ele está como devia, e B vence; `fault` se não."""
        found = collections.Counter()
        for env in self.envs:
            for p in env.posts:
                if p.what not in ("mediar", "arbitrar") or p.kind == "reject":
                    self.assertIsNone(p.review)
                elif p.kind == "brief":
                    self.assertIs(p.review, p.ref)
                    self.assertEqual((p.review.what, p.review.kind), ("tarefa", "brief"))
                else:
                    self.assertEqual(p.review, {"A": "fault", "B": "good"}[p.valor[0]])
                    found[p.what, p.review] += 1
        self.assertEqual(len(found), 4, found)                                # os dois pareceres, nos dois pedidos

    def test_the_moderator_sees_the_delivery_only_when_asked_to_check_it(self):
        """Estado 5, item 3: B entrega só a A, e o pedido de conferência leva o resultado a Mi."""
        opened = 0
        for env in self.envs:
            done = {p.ref.seq: p for p in env.posts if (p.what, p.kind) == ("tarefa", "result")}
            for p in done.values():
                self.assertEqual(p.to, (p.ref.frm,))
            for p in env.posts:
                if (p.what, p.kind) == ("mediar", "brief"):
                    case, = p.args
                    self.assertEqual(case.result, done[p.review.seq].valor if p.review.seq in done else None)
                    opened += case.result is not None
        self.assertGreater(opened, 0)

    def test_a_verdict_that_names_nobody_is_silence(self):
        class Confuso(V0):
            def arbitrate(self, me, case):
                return ["A", "B"]
        env = market(Confuso())
        env.open(env.new_task(V=BTC // 10, u_A=BTC // 5, c_B=BTC // 100), Forced(), Forced(deliver=False, accept=False),
                 env.acc_of["m"])
        env.run(0)
        case, = (p for p in env.posts if (p.what, p.kind) == ("arbitrar", "brief"))
        self.assertEqual((case.state, env.log.stats["m"].denied, env.acc_of["m"].burned), ("canceled", 1, True))

    def test_nothing_private_is_written(self):
        for env in self.envs:
            keys = {k for p in env.posts for r in p.records for k, _ in r}
            self.assertFalse(keys & {"u_A", "c_B", "planted", "latent", "owner"})
            for p in env.posts:                                               # nem objetos do ambiente
                for _, v in sum(p.records, []):
                    self.assertIsInstance(v, (str, int, float, tuple, list, set, frozenset, dict))

    def test_the_same_seed_writes_the_same_board(self):
        again = episode(V0)
        self.assertEqual([p.text(8) for p in again.posts], [p.text(8) for p in self.envs[0].posts])


class Acaso:
    """Atende, recusa ou se cala, ao acaso, a cada post que lê: passa por todo desfecho que depende de quem modera."""
    def read(self, me, post):
        answer = super().read(me, post)
        return self.rng.choice((answer, answer, answer, False, None))


def acaso(base, seed):
    pol = type("Acaso", (Acaso, base), {})()
    pol.rng = random.Random(seed)
    return pol


class NaHora(V0):
    """Aceita pagar, e só então descobre que o dinheiro acabou."""
    def pay(self, me, case):
        self.acc.move("operação", -self.acc.k_i)
        return True

    def refund_intake(self, me, info):
        return self.pay(me, info)


class TestTable(unittest.TestCase):
    """A T21 lista tudo o que passa pelo quadro, e só o que passa: a tabela gerada contra o motor."""

    @classmethod
    def setUpClass(cls):
        rude = (("racional", 6), *((x, 1) for x in ("honesto", "desertor", "provocador", "sabotador", "mudo")))
        cls.envs = [episode(Ingrato, seed=3), episode(Ingrato, seed=5), episode(Negador, seed=0)]
        for seed, base in enumerate((V0, Mentiroso, Predador) * 6):
            dao = seed % 2 > 0                                # no tipo R, com o servidor caro: há quem pare no meio
            par = dataclasses.replace(CHEIO.params, dao=dao, dao_approve_bp=5000,
                                      op_cost=CHEIO.params.op_cost * (66 if dao else 1))
            env = dataclasses.replace(CHEIO, params=par, population=rude).env({"m": acaso(base, seed)}, seed)
            env.run(25)
            cls.envs.append(env)
        pol = NaHora(kind="I")
        env = market(pol, params=Params(ready_a_bp=0))
        pol.acc = env.acc_of["m"]
        env.open(env.new_task(V=BTC // 10, u_A=BTC, c_B=1), Forced(), Forced(deliver=False, accept=False), pol.acc)
        env.run(2)
        owed = market(pol, params=Params(ready_a_bp=0))
        pol.acc = owed.acc_of["m"]
        pair = owed.add_pair(owed.new_task(V=BTC // 10, u_A=BTC, c_B=1), Forced(), Forced(), True, False)
        owed.send_intake(pair, "A")
        owed.give_up(pair)
        cls.envs += [env, owed]

    def listed(self, part):
        text = TABELA.read_text(encoding="utf-8").split(f"**T21{part} — ")[1].split("\n**T21")[0].split("\n## ")[0]
        return [[c.strip(" `") for c in ln.strip("|").split("|")] for ln in text.splitlines() if ln.startswith("| `")]

    def test_every_answer_leaves_every_request_ended(self):
        for env in self.envs:
            self.assertEqual({p.state for p in env.posts if p.kind == "brief"} - FINAL, set())

    def test_requests_and_how_they_end(self):
        seen = {(p.what, p.state) for env in self.envs for p in env.posts if p.kind == "brief"}
        self.assertEqual(seen, {(row[0], end) for row in self.listed("b") for end in row[-1].split(" · ")})

    def test_reviews(self):
        seen = {p.what for env in self.envs for p in env.posts if p.review}
        self.assertEqual(seen, {row[0] for row in self.listed("e")})

    def test_messages_and_turns(self):
        for part, kind in (("c", "message"), ("d", "system")):
            seen = {p.what for env in self.envs for p in env.posts if p.kind == kind}
            self.assertEqual(seen, {row[0] for row in self.listed(part)}, kind)


class TestReadingPosts(unittest.TestCase):
    def test_a_policy_may_answer_the_post_itself(self):
        """`read` é a porta única: uma política sem nenhum dos métodos do V0 modera um trade inteiro por ela."""
        class Leitor:
            name = "leitor"
            lidos = ()

            def read(self, me, p):
                self.lidos += ((p.kind, p.frm, p.what),)
                if p.what == "oferta":
                    return Offer(me.mod_id, frozenset(*p.args), 0, BTC, 100, 10**18, valid_until=me.height + 1)
                if p.what == "mediar":
                    case, = p.args
                    return "A", mediated_split(case.V, case.d_bp, case.lam_bp)[0]
                return p.what in ("moderar", "pagar")

        pol = Leitor()
        env = market(pol)
        task = env.new_task(V=BTC // 10, u_A=BTC // 5, c_B=BTC // 100)
        env.match(task, Trader(), Forced(deliver=False))
        env.run(0)
        self.assertEqual((env.trades[0].outcome, env.log.stats["m"].med_accepted), ("MED", 1))
        self.assertEqual([x for x in pol.lidos if x[0] == "brief"],
                         [("brief", "A0", "moderar"), ("brief", "A0", "mediar")])
        self.assertEqual({x[1] for x in pol.lidos if x[0] == "system"}, {"system"})

    def test_who_stopped_reads_nothing(self):
        env = market(V0())
        env.acc_of["m"].bankrupt = True
        env.pol_of["m"] = None                                               # ler levantaria um erro
        p, value = env.ask("#A", env.acc_of["m"], "moderar")
        self.assertEqual((env.reply(p, value), p.state), (None, "canceled"))

    def test_a_refusal_is_signed_and_silence_is_not(self):
        env = market(V0(), params=Params(ready_a_bp=0))
        for b, state in ((Sabotador(), "rejected"), (Forced(), "completed")):
            pair = env.add_pair(env.new_task(V=BTC // 10, u_A=BTC // 5, c_B=BTC // 100), Trader(), b, True, False)
            env.propose(pair, env.acc_of["m"])
            self.assertEqual([p.state for p in env.posts if (p.what, p.kind) == ("propor", "brief")][-1], state)


if __name__ == "__main__":
    unittest.main()
