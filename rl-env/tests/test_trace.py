import collections
import contextlib
import dataclasses
import gzip
import io
import json
import pathlib
import tempfile
import unittest

from rlenv.moderators import V0, Mentiroso, Negador
from rlenv.run import main
from rlenv.trace import Trace
from rlenv.worlds import ESCASSO, ESPECIALISTAS

DISPUTA = dataclasses.replace(ESCASSO, population=(("racional", 0.5), ("provocador", 0.5)))


def read(path):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh]


class TestTrace(unittest.TestCase):
    """O trace serve para investigar um episódio depois: tem de estar completo e não pode mudar nada."""

    def episode(self, pol=Negador, seed=2, blocks=20, world=DISPUTA):
        env = world.env({"m": pol()}, seed)
        entry = {acc.mod_id: acc.k_i for _, acc in env.mods}
        trace = Trace(env, semente=seed)
        rep = env.run(blocks)
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d, "t.jsonl.gz")
            trace.save(path, rep)
            return env, rep, entry, read(path), path.read_bytes() if path.exists() else b""

    def test_recording_changes_nothing(self):
        _, rep, _, _, _ = self.episode()
        self.assertEqual(rep, DISPUTA.env({"m": Negador()}, 2).run(20))

    def test_the_wallet_closes_line_by_line(self):
        env, rep, entry, lines, _ = self.episode()
        balance = dict(entry)
        for x in lines:
            if x["ev"] == "carteira":
                balance[x["mod"]] += x["sats"]
                self.assertEqual(x["saldo"], balance[x["mod"]])
        self.assertEqual(balance, {m: r["k_i"] for m, r in rep["mods"].items()})

    def test_it_has_the_whole_public_log_in_order(self):
        env, _, _, lines, _ = self.episode()
        kinds = {k for _, k, _, _ in env.log.events}
        self.assertEqual([(x["turno"], x["ev"], x["mod"]) for x in lines if x["ev"] in kinds],
                         [(t, k, m) for t, k, m, _ in env.log.events])
        turns = [x["turno"] for x in lines if "turno" in x]
        self.assertEqual(turns, sorted(turns))

    def test_it_has_what_only_the_environment_knows(self):
        env, rep, _, lines, _ = self.episode()
        by = collections.defaultdict(list)
        for x in lines:
            by[x["ev"]].append(x)
        self.assertEqual(by["episodio"][0]["semente"], 2)
        self.assertEqual(len(by["trade"]), len(env.trades))
        self.assertTrue({"tid", "mod", "V", "u_A", "c_B", "vitima", "veredito", "pago"} <= set(by["trade"][0]))
        betrayed = rep["mods"]["m"]["betrayed"]
        self.assertGreater(betrayed, 0)
        self.assertGreater(len(by["boca_a_boca"]), betrayed)        # quem ficou sabendo, passo a passo
        told = {p for x in by["boca_a_boca"] for p in x["ouviram"]}
        self.assertLessEqual(set(env.shunned["m"]), told | {env.person(x["whom"]) for x in by["betrayed"]})
        self.assertEqual(by["boca_a_boca"][-1]["sabem"], len(env.shunned["m"]))
        self.assertEqual({x["resposta"] for x in by["decisao"] if (x["mod"], x["assunto"]) == ("m", "pagar")}, {False})
        self.assertEqual(by["relatorio"][0]["gt"], rep["gt"])

    def test_a_verdict_is_recorded_with_what_it_checked(self):
        env, _, _, lines, _ = self.episode()
        posts = {x["seq"]: x for x in lines if x["ev"] == "post"}
        found = set()
        for x in posts.values():
            if x["assunto"] not in ("mediar", "arbitrar") or x["tipo"] == "reject":
                self.assertIsNone(x["parecer"])
            elif x["tipo"] == "brief":
                self.assertEqual(posts[x["parecer"]]["assunto"], "tarefa")
            else:
                found.add(x["parecer"])
        self.assertEqual(found, {"good", "fault"})

    def test_it_tells_who_lied_even_when_nobody_knows(self):
        env, rep, _, lines, _ = self.episode(Mentiroso, blocks=6, world=ESPECIALISTAS)
        lies = [x for x in lines if x["ev"] == "mentiu"]
        self.assertEqual([(x["mod"], x["contra"]) for x in lies], [("m", "rival1")])
        self.assertNotIn("m", {x["de"] for x in lines if x["ev"] == "post" and x["assunto"] in ("ouvir", "traição")})
        heard = [x for x in lines if x["ev"] == "boca_a_boca"]
        self.assertEqual({x["mentira"] for x in heard if x["mod"] == "rival1"}, {True})
        self.assertEqual({x["mentira"] for x in heard if x["mod"] == lies[0]["como"]}, {False})     # o desmentido
        paid = sum(-x["sats"] for x in lines if x["ev"] == "carteira" and x["motivo"] == "divulgação")
        self.assertEqual((paid, rep["mods"]["m"]["lies"]), (1_471 * rep["mods"]["m"]["readers"], 1))

    def test_the_same_episode_gives_the_same_bytes(self):
        self.assertEqual(self.episode(V0)[4], self.episode(V0)[4])
        self.assertNotIn(" at 0x", json.dumps(self.episode(V0)[3]))   # nem endereço de memória, que muda sempre


class TestCommandLine(unittest.TestCase):
    def test_one_file_per_policy_and_seed(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            args = ["--sementes", "2", "--blocos", "4", "--moderadores", "v0,negador", "--traces"]
            main([*args, f"{d}/um"])
            self.assertEqual(sorted(p.name for p in pathlib.Path(d, "um").iterdir()), [
                f"escasso-{m}-s{s}.jsonl.gz" for m in ("negador", "v0") for s in (0, 1)])
            head = read(pathlib.Path(d, "um", "escasso-negador-s1.jsonl.gz"))[0]
            self.assertEqual((head["mundo"], head["semente"], head["blocos"], head["politicas"]),
                             ("escasso", 1, 4, {"avaliado": "negador"}))
            self.assertEqual(head["params"]["friends"], ESCASSO.params.friends)
            main([*args, f"{d}/unico", "--mercado-unico"])
            self.assertEqual(len(list(pathlib.Path(d, "unico").iterdir())), 2)

    def test_one_seed_can_be_recorded_alone(self):
        """Para investigar o episódio 1 não é preciso rodar o 0, e ele é o mesmo."""
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as out:
            args = ["--blocos", "4", "--moderadores", "v0", "--traces"]
            main([*args, f"{d}/dois", "--sementes", "2"])
            main([*args, f"{d}/so", "--sementes", "1", "--primeira-semente", "1"])
            one, = pathlib.Path(d, "so").iterdir()
            self.assertEqual(one.read_bytes(), pathlib.Path(d, "dois", "escasso-v0-s1.jsonl.gz").read_bytes())
        self.assertIn("a partir da 1", out.getvalue())


if __name__ == "__main__":
    unittest.main()
