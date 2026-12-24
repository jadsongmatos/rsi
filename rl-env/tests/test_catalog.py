"""As tarefas do simulador são pedidos reais, de fontes com licença aberta e só com programas livres (§10.1)."""
import collections
import dataclasses
import re
import unittest
from pathlib import Path

from rlenv.catalog import FAMILIES, JOBS
from rlenv.moderators import V0, Predador
from rlenv.worlds import ESCASSO, ESPECIALISTAS

TEXTO, MULTIMIDIA, JOGOS = FAMILIES
LICENCAS = Path(__file__).resolve().parent.parent / "licencas" / "README.md"


class TestCatalogue(unittest.TestCase):
    def test_every_job_is_a_real_request_with_a_source(self):
        self.assertEqual((len(JOBS), len({j.id for j in JOBS})), (446, 446))
        for j in JOBS:
            self.assertTrue(10 < len(j.text) <= 160 and j.text == " ".join(j.text.split()), j)
        self.assertEqual(collections.Counter(j.family for j in JOBS), {TEXTO: 73, MULTIMIDIA: 233, JOGOS: 140})
        doc = LICENCAS.read_text(encoding="utf-8")
        for source, n in collections.Counter(j.id.split("/")[0] for j in JOBS).items():
            line, = [x for x in doc.splitlines() if x.startswith("| [") and re.sub(r"\W+", "-", source) in x.lower()]
            self.assertRegex(line, rf"\| {n}( de \d+)? \|")                    # a tabela das fontes diz o mesmo número
            self.assertRegex(line, r"\| (MIT|Apache-2\.0) \|")

    def test_only_open_source_programs(self):
        self.assertEqual({p for j in JOBS for p in j.tool.split(" + ")},
                         {"LaTeX", "Python", "LibreOffice Writer", "GIMP", "Inkscape", "Friction", "Filmcraft",
                          "Effectcraft", "Shotcut", "Kdenlive", "Audacity", "Blender", "Godot"})


class TestTokens(unittest.TestCase):
    """Cada token é uma dessas tarefas: não há duas iguais no mercado enquanto o catálogo não acaba."""

    def tasks(self, world, pol=V0, seed=1, blocks=20, rate=8.0):
        env = dataclasses.replace(world, rate=rate).env({"m": pol()}, seed)
        env.run(blocks)
        return env

    def test_none_repeats_before_the_catalogue_is_over(self):
        jobs = [t.job for t in self.tasks(ESCASSO, rate=60.0, blocks=9).tasks]
        self.assertGreater(len(jobs), len(JOBS))
        self.assertEqual(set(jobs[:len(JOBS)]), set(JOBS))
        self.assertEqual(jobs[len(JOBS):], jobs[:len(jobs) - len(JOBS)])
        self.assertNotEqual(jobs[:9], [t.job for t in self.tasks(ESCASSO, seed=2).tasks[:9]])

    def test_the_same_tasks_for_any_policy(self):
        """Nem os trades próprios de uma política tiram tarefas do mercado."""
        a, b = (self.tasks(ESPECIALISTAS, pol) for pol in (V0, Predador))
        self.assertGreater(sum(t.owner is not None for t in b.trades), 0)
        self.assertEqual([(t.token, t.job, t.tau) for t in a.tasks], [(t.token, t.job, t.tau) for t in b.tasks])
        for tr in b.trades:
            self.assertEqual(b.tau_of[tr.task.job.family], tr.task.tau)          # e o pedido dos próprios é da classe

    def test_the_family_is_the_class_of_the_specialists(self):
        env = self.tasks(ESPECIALISTAS, blocks=30)
        self.assertEqual(len(env.classes), len(FAMILIES))
        share = collections.Counter(t.job.family for t in env.tasks)
        for family in FAMILIES:
            self.assertEqual({t.tau for t in env.tasks if t.job.family == family}, {env.tau_of[family]})
            self.assertAlmostEqual(share[family] / len(env.tasks), sum(j.family == family for j in JOBS) / len(JOBS),
                                   delta=.08)

    def test_the_posts_carry_the_request(self):
        env = self.tasks(ESPECIALISTAS)
        by_token = {t.token: t.job for t in env.tasks}
        briefs = [p for p in env.posts if p.what == "tarefa" and p.kind == "brief"]
        self.assertGreater(len(briefs), 50)
        for p in briefs:
            job = by_token[p.token]
            self.assertEqual((p.pedido, p.programa, p.fonte), (job.text, job.tool, job.id))

    def test_the_request_is_part_of_the_token(self):
        task = self.tasks(ESCASSO).tasks[0]
        other = next(j for j in JOBS if j != task.job)
        self.assertNotEqual(task.token, dataclasses.replace(task, job=other).token)


if __name__ == "__main__":
    unittest.main()
