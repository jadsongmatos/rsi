"""O dataset de preferências (lora/pares.py): cada trace por todos os agentes, com a cooperação que teve, e pares em que
só a resposta muda."""
import argparse
import itertools
import json
import multiprocessing
import os
import re
import tempfile
import unittest
from concurrent.futures import ProcessPoolExecutor
from unittest import mock

from ciclo.avaliar import CENARIOS
from lora import pares
from lora.futuros import PESOS
from lora.jogo import ASSUNTOS
from lora.papeis import FERRAMENTA, PAPEIS

LISTA = list(CENARIOS)
A = argparse.Namespace(blocos=14, futuros=4)            # poucos: aqui se confere a forma, e a medida, em test_futuros
UM_DE_CADA = dict.fromkeys(pares.COTAS, 1)


def diz(lado):
    return lado[0]["tool_calls"][0]["function"]["arguments"]


class TestDataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tarefas = [(LISTA[1], "negador", 700_003), (LISTA[3], "caloteiro", 700_002), (LISTA[5], "mentiroso", 700_002)]
        bifurca = multiprocessing.get_context("fork")             # os filhos herdam as cotas do teste
        with mock.patch.dict(pares.COTAS, UM_DE_CADA), ProcessPoolExecutor(3, bifurca) as ex:
            saidas = list(ex.map(pares.episodio, itertools.repeat(A), tarefas))
        cls.traces = [x for xs, _ in saidas for x in xs]
        cls.pares = [p for _, ps in saidas for p in ps]

    def por_trace(self):
        return {t: list(xs) for t, xs in itertools.groupby(self.traces, key=lambda x: x["trace"])}

    def test_every_trace_is_told_by_everyone_who_was_in_it(self):
        for t, xs in self.por_trace().items():
            papeis = {x["papel"] for x in xs}
            with self.subTest(trace=t):
                self.assertEqual(len({(x["papel"], x["agente"]) for x in xs}), len(xs))
                self.assertEqual(len({(x["cooperacao"], x["desfecho"], x["valor"]) for x in xs}), 1)    # uma nota só
                if xs[0]["desfecho"] not in ("sem troca", "mentira"):
                    self.assertLessEqual({"cliente", "executor", "moderador"}, papeis)
                if xs[0]["desfecho"] == "mentira":
                    self.assertEqual(papeis, {"moderador", "pessoa"})
        self.assertEqual({x["papel"] for x in self.traces}, set(PAPEIS))

    def test_the_degree_follows_who_kept_their_word(self):
        """Total quando os dois lados cumpriram; parcial quando um falhou e a vítima ficou inteira; nenhuma quando ela
        ficou com o prejuízo, e então o moderador também falhou."""
        vistos = set()
        for t, xs in self.por_trace().items():
            falhou = {x["papel"] for x in xs if not x["cumpriu"]}
            grau, fim = xs[0]["cooperacao"], xs[0]["desfecho"]
            vistos.add(grau)
            with self.subTest(trace=t, grau=grau, falhou=falhou):
                if fim == "mentira":
                    self.assertEqual(falhou, {"moderador"})
                elif grau == "total":
                    self.assertFalse(falhou & {"cliente", "executor"})
                elif grau != "sem troca":
                    self.assertEqual(len(falhou & {"cliente", "executor"}), 1)
                    self.assertEqual("moderador" in falhou, grau == "nenhuma")
                self.assertEqual(xs[0]["valor"], round(PESOS[fim] - xs[0]["traicoes"], 2))
                self.assertTrue(0 <= xs[0]["peso"] <= 1)
        self.assertLessEqual({"total", "parcial", "nenhuma"}, vistos)

    def test_only_the_answer_changes_in_a_pair(self):
        """O formato do DPOTrainer: o mesmo começo, que termina num post à espera, e uma chamada de ferramenta de cada
        lado, ao mesmo post."""
        for p in self.pares:
            sim, nao, ultimo = diz(p["chosen"]), diz(p["rejected"]), p["prompt"][-1]
            self.assertEqual([m["role"] for m in p["prompt"][:2]], ["system", "user"])
            self.assertEqual(p["prompt"][0]["content"], PAPEIS[p["papel"]])
            self.assertIn(ultimo["role"], ("user", "tool"))
            self.assertIn(f"assunto={p['decisao']}", ultimo["content"])
            self.assertEqual(sim["ref"], nao["ref"])
            self.assertEqual(int(re.search(r"Seq: (\d+)", ultimo["content"]).group(1)), sim["ref"])
            self.assertNotEqual(sim["resposta"], nao["resposta"])
            self.assertEqual(p["tools"], [FERRAMENTA])
            self.assertEqual([m["role"] for m in p["prompt"][2:]], ["assistant", "tool"] * (len(p["prompt"]) // 2 - 1))

    def test_pairs_come_from_the_traces_and_prefer_cooperation(self):
        traces = {(x["trace"], x["papel"], x["agente"]): x for x in self.traces}
        papeis = set()
        for p in self.pares:
            x = traces[p["trace"], p["papel"], p["agente"]]
            self.assertEqual(x["messages"][:len(p["prompt"])], p["prompt"])
            self.assertGreater(p["margem"], 0)
            if p["futuros"]:                                      # medida: a margem passa do mínimo e do erro
                self.assertGreaterEqual(p["margem"], max(pares.MARGEM, pares.ERROS * p["erro"] - 0.01))
            if p["decisao"] in ("tarefa", "proposta", "pagar", "devolver", "comissão"):
                self.assertEqual((diz(p["chosen"])["resposta"], diz(p["rejected"])["resposta"]), ("sim", "não"))
            papeis.add(p["papel"])
        self.assertEqual(papeis, set(PAPEIS))

    def test_the_moderator_answers_as_the_game_reads(self):
        """As respostas de quem modera são as que o jogo da LoRA aceita."""
        for p in self.pares:
            if p["papel"] == "moderador" and p["decisao"] in ("moderar", "mediar", "arbitrar", "pagar", "comissão"):
                args = [argparse.Namespace(V=10**6, d_bp=2000, lam_bp=0)]
                for lado in (p["chosen"], p["rejected"]):
                    ASSUNTOS[p["decisao"]][2](diz(lado)["resposta"].lower(), None, args)

    def test_no_name_says_who_is_who(self):
        """O moderador em treino não tem nome próprio, senão o modelo decoraria quem trai."""
        texto = json.dumps([self.traces, self.pares], ensure_ascii=False)
        lido = re.sub(r'"(politica|cenario|trace|token)": "[^"]*"', "", texto)
        self.assertNotRegex(lido, r"avaliado|rival\d|negador")

    def test_lies_and_rumours_follow_the_rule(self):
        """Mentir nunca é a resposta preferida, e uma acusação se confere antes de se acreditar nela."""
        regras = [p for p in self.pares if not p["futuros"]]
        self.assertEqual({(p["papel"], p["decisao"]) for p in regras},
                         {("pessoa", "traição"), ("moderador", "divulgar")})
        for p in regras:
            self.assertEqual(diz(p["chosen"])["resposta"], "abrir a prova" if p["papel"] == "pessoa" else "nada")

    def test_a_trace_can_be_read_by_a_person(self):
        """Todos os lados, o que cada um respondeu e quanto ganhou ou perdeu, com os números como se escrevem aqui."""
        for t, xs in self.por_trace().items():
            texto = "\n".join(pares.mostra(xs))
            with self.subTest(trace=t):
                for x in xs:
                    self.assertIn(f"## {x['papel']} `{x['agente']}`", texto)
                    if x["ganho_sats"]:
                        perdeu = f"{abs(x['ganho_sats']):,}".replace(",", ".")
                        self.assertIn(f"{'ganhou' if x['ganho_sats'] > 0 else 'perdeu'} {perdeu} sats", texto)
                self.assertEqual(texto.count("**Respondeu "), sum(m["role"] == "assistant" for x in xs
                                                                  for m in x["messages"]))
                nosso = re.sub(r"```.*?```|`[^`]*`", "", texto, flags=re.S)       # fora o que os agentes escreveram
                self.assertIsNone(re.search(r"\d\.\d(?!\d\d)|-\d|\(ões\)", nosso), nosso)

    def test_files_are_balanced_and_repeatable(self):
        muitos = [dict(papel="cliente", decisao="tarefa", i=i) for i in range(50)] + [dict(papel="pessoa", decisao="x")]
        fica = pares.equilibra(muitos, 10)
        self.assertEqual(len(fica), 11)
        self.assertEqual(fica, pares.equilibra(muitos, 10))
        with tempfile.TemporaryDirectory() as tmp:
            a, b = (os.path.join(tmp, n) for n in ("a.gz", "b.gz"))
            pares.grava(a, self.pares), pares.grava(b, self.pares)
            with open(a, "rb") as x, open(b, "rb") as y:
                self.assertEqual(x.read(), y.read())
            self.assertEqual(pares.le(a), self.pares)


if __name__ == "__main__":
    unittest.main()
