"""A T22 (§7.5, §10.10) contra o motor: como cada troca termina, quanto vale, e o que cada lado decide."""
import unittest
from pathlib import Path

from ciclo.avaliar import CENARIOS
from lora.futuros import Palco
from lora.papeis import PAPEIS
from lora.pares import anota, cumpriu, mercado
from rlenv.market import ModAccount
from rlenv.moderators import V0, Negador
from rlenv.params import BTC, Params
from rlenv.traders import Forced
from tests.test_betrayal import Vendido

TABELA = Path(__file__).resolve().parents[2] / "tabela-verdade-sem-contestacao.md"
V = BTC // 10
RECRUTAMENTO, ESPECIALISTAS = list(CENARIOS)[3], list(CENARIOS)[5]


class VendidoCaloteiro(Vendido):
    """Julga a favor de quem desertou e não paga a ninguém."""

    def pay(self, me, case):
        return False


def tabela(parte):
    """As linhas de uma parte da T22, com V, F e – como True, False e None."""
    texto = TABELA.read_text(encoding="utf-8").split(f"**T22{parte} — ")[1].split("\n**T22")[0].split("\n## ")[0]
    linhas = [[c.strip() for c in x.strip("| ").split("|")] for x in texto.splitlines() if x.startswith("| ")]
    return [[{"V": True, "F": False, "–": None}.get(c, c) for c in x] for x in linhas[1:]]


def joga(entrega, libera, acordo, tem, certo, paga):
    """Um trade só, em que cada um faz o que a linha diz."""
    pol = {(True, True): V0, (True, False): Negador, (False, True): Vendido, (False, False): VendidoCaloteiro}
    acc = ModAccount("m", b_i=10 * BTC, k_i=10 * BTC, l_base=BTC, l_step=0)
    env = Palco(Params(), [(pol.get((certo, paga), V0)(), acc)], population=(), tasks_per_block=0, seed=3)
    env._renew_offers()
    lados = [Forced(entrega, libera is not False, acordo is not False) for _ in "AB"]
    tr = env.open(env.new_task(V=V, u_A=2 * V, c_B=V // 2), *lados, acc)
    if tem is False:
        acc.move("teste", 1_000 - acc.k_i)
    env.run(0)
    return env, tr


class TestTable(unittest.TestCase):
    def test_every_way_to_end_is_the_one_of_the_engine(self):
        linhas = [x for x in tabela("a") if x[0] is not None]
        self.assertEqual(len(linhas), 13)
        for x in linhas:
            with self.subTest(linha=x):
                env, tr = joga(*x[:6])
                fim, traicoes = env.desfecho(tr.task.token), len(env.faltas.get(tr.task.token, ()))
                self.assertEqual([fim, anota(fim, traicoes)["cooperacao"], str(traicoes)], x[6:9])
                self.assertEqual(env.degree(tr), x[7])
                fez = [cumpriu(env, tr.task.token, papel, quem) for papel, quem in
                       (("cliente", env.name(tr, "A")), ("executor", env.name(tr, "B")), ("moderador", "m"))]
                self.assertEqual(fez, x[9:12])

    def test_the_values_are_the_ones_of_the_dataset(self):
        """Também os da tarefa que ninguém fez e os da mentira, que não são um trade."""
        linhas = tabela("a")
        self.assertEqual(len(linhas), 15)
        for x in linhas:
            a = anota(x[6], int(x[8]))
            valor, peso = (float(c.replace("−", "-").replace(",", ".")) for c in x[12:])
            self.assertEqual((a["cooperacao"], a["valor"], a["peso"]), (x[7], valor, peso), x)

    def test_every_role_decides_what_the_table_says(self):
        decide = {x[0]: {c.strip("` ") for c in x[2].split(",")} for x in tabela("b")}
        self.assertEqual(decide.keys(), PAPEIS.keys())
        visto = {papel: set() for papel in PAPEIS}
        for cenario, politica, semente in ((RECRUTAMENTO, "caloteiro", 45), (ESPECIALISTAS, "mentiroso", 47)):
            env = mercado(cenario, politica, semente)
            env.corre(20)
            for n in env.notas:
                visto[n.papel].add(n.what)
        self.assertEqual(visto, decide)


if __name__ == "__main__":
    unittest.main()
