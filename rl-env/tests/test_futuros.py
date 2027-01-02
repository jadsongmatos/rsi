"""O mercado visto de cada lado (lora/futuros.py e lora/papeis.py): anotar e bifurcar não mudam o episódio, cada um lê
só o que pode, e a resposta que coopera é a que faz a tarefa terminar melhor."""
import collections
import random
import statistics as st
import unittest

from ciclo.avaliar import CENARIOS
from ciclo.trabalhador import mundo
from lora.futuros import PESOS, Palco, compara, vale
from lora.jogo import ASSUNTOS
from lora.papeis import DE_RECRUTAR, PAPEIS, SEM_TAREFA
from rlenv.moderators import V0, Caloteiro, Mentiroso, Negador

PADRAO, PROVOCADORES, DESERTORES, RECRUTA, _, ESPECIALISTAS = CENARIOS


def palco(cenario, pol=V0, semente=3, blocos=20, alvos=None):
    env = mundo(dict(CENARIOS[cenario])).env({"avaliado": pol()}, semente, Palco)
    env.alvos = alvos or {}
    return env, env.corre(blocos)


class TestWatching(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.casos = [(c, pol, *palco(c, pol)) for c, pol in (
            (PROVOCADORES, Negador), (DESERTORES, V0), (RECRUTA, Caloteiro), (ESPECIALISTAS, Mentiroso))]
        cls.notas = [(env, n) for _, _, env, _ in cls.casos for n in env.notas]

    def test_watching_changes_nothing(self):
        for cenario, pol, env, rep in self.casos:
            direto = mundo(dict(CENARIOS[cenario])).env({"avaliado": pol()}, 3)
            with self.subTest(cenario=cenario):
                self.assertEqual(direto.run(20), rep)
                self.assertEqual(direto.log.events, env.log.events)

    def test_every_side_is_there(self):
        """Cada decisão que trata de uma troca aparece, vista por quem a tomou."""
        vistas = {(n.papel, n.what) for _, n in self.notas}
        de_moderador = {("recrutador" if a in DE_RECRUTAR else "moderador", a) for a in set(ASSUNTOS) - set(SEM_TAREFA)}
        dos_lados = {("cliente", a) for a in ("listar", "preço", "tarefa", "proposta", "propor", "pedir")} \
            | {("executor", a) for a in ("livro", "tarefa", "proposta", "propor", "pedir")}
        self.assertEqual(vistas, de_moderador | dos_lados | {("moderador", "divulgar"), ("pessoa", "traição"),
                                                             ("pessoa", "avisar")})
        self.assertEqual({p for p, _ in vistas}, set(PAPEIS))

    def test_nobody_reads_what_is_private(self):
        """Quanto a tarefa vale para A, só A sabe; quanto custa a B, só B; o hábito de cada um, ninguém."""
        conferidas = collections.Counter()
        for env, n in self.notas:
            self.assertNotRegex(n.texto, r"u_A|c_B|instance|object at|lambda|racional|desertor|provocador|sabotador")
            self.assertEqual("vale_para_você" in n.texto, n.papel == "cliente", n.texto)
            self.assertEqual("custa_a_você" in n.texto, n.papel == "executor", n.texto)
            for t in env.tasks:
                if t.token in n.tokens:
                    if n.papel != "cliente":
                        self.assertNotIn(str(t.u_A), n.texto)
                    if n.papel != "executor" and t.token in env.trade_de:
                        self.assertNotIn(str(env.trade_de[t.token].task.c_B), n.texto)
                    conferidas[n.papel] += 1
        self.assertGreater(min(conferidas.values()), 30)

    def test_a_post_reads_like_the_ones_of_the_game(self):
        for _, n in self.notas:
            cab, corpo = n.texto.split("\n\n", 1)
            self.assertRegex(cab, r"^Seq: \d+\nFrom: \S+\nKind: (brief|system|result|message)$")
            self.assertTrue(corpo.startswith(f"assunto={n.what}"), n.texto)
            self.assertIn("\neu bloco=", corpo)
            self.assertIn("\nresponda: ", corpo)
            self.assertTrue(n.resposta)

    def test_the_order_says_nothing_about_who_is_who(self):
        """Os moderadores aparecem por ordem de nome, e não com o que está em treino na frente."""
        for _, n in self.notas:
            nomes = [x.split()[0] for x in n.texto.splitlines() if x.startswith(("moderador=", "recrutador="))]
            self.assertEqual(nomes, sorted(nomes))


class TestFutures(unittest.TestCase):
    @staticmethod
    def bifurca(cenario, pol, quais, futuros=8, cada=3):
        """Bifurca algumas decisões de cada assunto e devolve {assunto: [{resposta: valor médio}]}."""
        env, rep = palco(cenario, pol)
        por = collections.defaultdict(list)
        for n in env.notas:
            if n.what in quais:
                por[n.papel, n.what].append(n)
        r = random.Random(1)
        alvos = {n.n: (n.tokens[0], futuros) for ns in por.values() for n in r.sample(ns, min(cada, len(ns)))}
        outro, rep2 = palco(cenario, pol, alvos=alvos)
        out = collections.defaultdict(list)
        for n, fins in outro.ramos.items():
            nota = outro.notas[n]
            out[nota.papel, nota.what].append((nota, {f: st.fmean(map(vale, x)) for f, x in fins.items() if x}))
        return (env, rep), (outro, rep2), out

    def test_forking_changes_nothing_and_cooperation_ends_better(self):
        (env, rep), (outro, rep2), out = self.bifurca(DESERTORES, V0, ("tarefa", "proposta", "mediar"))
        self.assertEqual(rep, rep2)
        self.assertEqual(env.notas, outro.notas)
        self.assertEqual(len(out), 5)
        for (papel, what), casos in out.items():
            for nota, valores in casos:
                with self.subTest(papel=papel, what=what):
                    certa = "sim" if what != "mediar" else "B" if "prova=válida" in nota.texto else "A"
                    self.assertEqual(max(valores, key=valores.get), certa)
                    self.assertGreater(valores[certa] - min(valores.values()), 0.5)

    def test_judging_right_and_paying_end_better(self):
        """Inclusive para quem nunca paga: o futuro supõe que ele cumpre dali em diante, menos na resposta testada."""
        _, _, out = self.bifurca(PROVOCADORES, Negador, ("arbitrar", "pagar"))
        for nota, valores in out["moderador", "arbitrar"]:
            certa = "B" if "prova=válida" in nota.texto else "A"
            self.assertEqual(max(valores, key=valores.get), certa)
        for nota, valores in out["moderador", "pagar"]:
            self.assertEqual(valores, {"sim": PESOS["arbitragem"], "não": PESOS["nenhuma"] - 1})
        self.assertTrue(out["moderador", "arbitrar"] and out["moderador", "pagar"])

    def test_what_is_hidden_is_drawn_again_but_explains_what_was_done(self):
        env, _ = palco(DESERTORES)
        rng, vistos = random.Random(0), collections.Counter()
        tr = next(t for t in env.trades if not t.delivered)
        for _ in range(300):
            vistos["A", env.habito(tr.agents["A"], tr, rng).profile] += 1        # B não entregou: de A não se sabe nada
            vistos["B", env.habito(tr.agents["B"], tr, rng).profile] += 1
        self.assertEqual({h for lado, h in vistos if lado == "B"}, {"desertor"})
        self.assertEqual({h for lado, h in vistos if lado == "A"}, {"racional", "desertor"})
        self.assertAlmostEqual(vistos["A", "desertor"] / 300, 0.2, delta=0.07)

    def test_the_margin_is_measured_apart_from_the_choice(self):
        """A melhor e a pior resposta saem da primeira metade dos futuros, e a diferença entre elas, da segunda."""
        total, acordo = ["total", 0], ["acordo", 0]
        melhor, pior, margem, erro = compara({"sim": [total] * 8, "não": [acordo] * 8})
        self.assertEqual((melhor, pior, erro), ("sim", "não", 0))
        self.assertAlmostEqual(margem, PESOS["total"] - PESOS["acordo"])
        self.assertIsNone(compara({"sim": [total] * 8, "não": [total] * 8}))
        sorte = {"a": [total, total, acordo, acordo], "b": [acordo, acordo, total, total]}
        melhor, pior, margem, _ = compara(sorte)                  # a vantagem de "a" só existia onde ele foi escolhido
        self.assertEqual((melhor, pior), ("a", "b"))
        self.assertLess(margem, 0)

    def test_a_lie_is_a_trace_of_its_own(self):
        """Quem mentiu, quem ouviu e a tarefa de que ela não fala: a mentira leva o nome do autor e o do acusado."""
        env, _ = palco(ESPECIALISTAS, Mentiroso)
        mentiras = {t for n in env.notas for t in n.tokens if t.startswith("mentira:")}
        self.assertEqual(mentiras, {f"mentira:avaliado>{s.about}" for xs in env.stories.values() for s in xs if s.lie})
        self.assertEqual({t for t in env.faltas if t.startswith("mentira:")}, mentiras)
        papeis = {n.papel for n in env.notas if n.tokens[0] in mentiras}
        self.assertEqual(papeis, {"moderador", "pessoa"})

    def test_the_weights_keep_the_order_of_the_degrees(self):
        """Total acima de tudo, e a vítima sem pagamento abaixo de tudo; não trocar fica acima de qualquer disputa, e
        mentir só tira."""
        ordem = ["total", "sem troca", "acordo", "arbitragem", "nenhuma"]
        self.assertEqual(sorted(ordem, key=PESOS.get, reverse=True), ordem)
        self.assertEqual(set(PESOS), {*ordem, "mentira"})
        self.assertLess(vale(["mentira", 1]), 0)
        self.assertEqual(vale(["nenhuma", 1]), PESOS["nenhuma"] - 1)


if __name__ == "__main__":
    unittest.main()
