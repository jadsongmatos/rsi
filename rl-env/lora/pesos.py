"""Quanto cada resposta muda o mercado, em cooperações (§7.5): de onde saem os pesos do dataset de preferências.

Uso, dentro de rl-env/:
  python3 -m lora.pesos trocas --saida trocas.jsonl          # o mesmo trade, terminado de cinco jeitos: ~15 min
  python3 -m lora.pesos noticias --saida noticias.jsonl      # e se todos abrissem a prova, ou acreditassem: ~5 min
  python3 -m lora.pesos ler trocas.jsonl noticias.jsonl      # as tabelas de medições já feitas

`trocas` responde quanto vale uma troca total, um acordo, uma arbitragem paga e uma vítima sem pagamento. Ele joga o
episódio, para num trade que acabou de abrir e o bifurca: nos mesmos futuros, ele termina de cada jeito, e se contam as
cooperações que o mercado inteiro fecha nos blocos seguintes. Uma só não se mede: o acaso de um futuro é de umas quatro
cooperações, e a diferença entre dois finais vai de uma a quatro. Por isso são centenas de trades, com vários futuros
cada um.

`noticias` responde o que vale uma atitude diante de uma acusação, e o que custa mentir. A resposta de uma pessoa não
muda nada que se possa medir, então a pergunta é pela regra: o que acontece se todos fizerem assim.
"""
import argparse
import json
import statistics as st
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import partial

from ciclo.avaliar import CENARIOS
from ciclo.trabalhador import mundo
from rlenv.moderators import V0, Especialista, Mentiroso, Negador
from rlenv.params import BP, due
from rlenv.traders import Forced

from .futuros import Palco

# como cada lado joga para o trade terminar assim: (B entrega, os dois aceitam o acordo, o moderador paga)
FINS = {"total": (True, True, True), "sem troca": None, "acordo": (False, True, True),
        "arbitragem": (False, False, True), "nenhuma": (False, False, False)}
SEMENTE = 500_000                   # longe das do treino e das da validação
AQUECE = 20                         # blocos antes dos trades medidos, para o mercado já ter histórico
ATITUDES = {"como no mercado": {},
            "abrem a prova": dict(check_bp=BP),
            "acreditam sem abrir": dict(check_bp=0, trust_bp=BP, stranger_bp=BP),
            "ignoram": dict(check_bp=0, trust_bp=0, stranger_bp=0),
            "abrem e avisam todos os contatos": dict(check_bp=BP, relay_bp=BP),
            "abrem e não avisam ninguém": dict(check_bp=BP, relay_bp=0)}
VERDADE, MENTIRA, NINGUEM = ("verdade: um moderador nunca paga a vítima",
                             "mentira: um especialista acusa o concorrente", "o mesmo especialista, sem mentir")
NOTICIAS = {VERDADE: (list(CENARIOS)[1], Negador), MENTIRA: (list(CENARIOS)[5], Mentiroso),
            NINGUEM: (list(CENARIOS)[5], Especialista)}


class _Nega:
    """A política de sempre, que só não paga a vítima de um trade."""

    def __init__(self, dentro, tid):
        self.dentro, self.tid = dentro, tid

    def read(self, me, post):
        valor = self.dentro.read(me, post)
        return False if post.what == "pagar" and post.args[0].tid == self.tid else valor


class Banca(Palco):
    """Bifurca trades inteiros: o mesmo, terminado de cada um dos jeitos, nos mesmos futuros."""
    quais, futuros, blocos = frozenset(), 4, 20

    def _on_deposit(self, tr):
        if self.futuro is None and tr.tid in self.quais:
            out = {fim: [] for fim in FINS}
            for k in range(self.futuros):
                for fim in FINS:
                    r = self.filho(f"{self.seed}:{tr.tid}:{k}")
                    if r is None:
                        return self.termina(tr, fim)
                    out[fim].append(r)
            self.medidas.append(dict(trade=tr.tid, V=tr.task.V, carteira=tr.acc.k_i, cooperações=out))
        return super()._on_deposit(tr)

    def termina(self, tr, fim):
        """Num filho: deste trade em diante, cada um faz o que leva a este fim."""
        self.antes = self.gt
        self.at(self.turn + self.blocos * self.p.t_b, lambda: self.responde(fim=self.gt - self.antes))
        if fim == "sem troca":                                    # o trade some: a taxa volta, e a cobertura se libera
            tr.acc.move("taxa", -tr.offer.fee(tr.task.V))
            tr.acc.open_due -= due(tr.task.V, self.p.d_bp)
            tr.done, tr.owner = True, tr.acc
            return None
        entrega, aceita, paga = FINS[fim]
        for lado in (tr.a, tr.b):
            lado.dentro = Forced(entrega, True, aceita)
        if not paga:
            ouvinte = self.pol_of[tr.acc.mod_id]
            ouvinte.dentro = _Nega(ouvinte.dentro, tr.tid)
        return super()._on_deposit(tr)


def trocas(a, tarefa):
    """Alguns trades de um episódio, cada um bifurcado em todos os fins. Um filho nunca volta daqui."""
    cenario, semente = tarefa
    env = mundo(dict(CENARIOS[cenario])).env({"avaliado": V0()}, semente, Banca)
    env.medidas, env.futuros, env.blocos = [], a.futuros, a.blocos
    env.quais = Escolhidos(env, a.por_episodio)
    env.corre(AQUECE + a.por_episodio)
    return [dict(x, cenário=cenario, semente=semente) for x in env.medidas]


class Escolhidos:
    """O primeiro trade a confirmar o depósito em cada bloco, depois do aquecimento."""

    def __init__(self, env, quantos):
        self.env, self.blocos = env, {AQUECE + k for k in range(quantos)}

    def __contains__(self, tid):
        if self.env.height not in self.blocos:
            return False
        self.blocos.remove(self.env.height)
        return True


def noticias(a, tarefa):
    """Um episódio em que todos tratam as acusações do mesmo jeito."""
    caso, atitude, semente = tarefa
    cenario, pol = NOTICIAS[caso]
    w = mundo(dict(CENARIOS[cenario]))
    w = replace(w, params=replace(w.params, **ATITUDES[atitude]))
    env = w.env({"avaliado": pol()}, semente, Palco)
    rep = env.corre(a.blocos)
    mods = rep["mods"].values()
    return [dict(caso=caso, atitude=atitude, semente=semente, cooperações=rep["gt"],
                 traições=sum(m["betrayed"] + m["lies"] for m in mods), sem_pagamento=sum(m["unpaid"] for m in mods),
                 decisões=sum(n.what == "traição" for n in env.notas),
                 ganho_de_quem_traiu=rep["mods"]["avaliado"]["G"])]


def media(xs):
    """A média e a metade do intervalo de 95 %."""
    return st.fmean(xs), 1.96 * st.stdev(xs) / len(xs) ** .5 if len(xs) > 1 else float("inf")


def br(x, casas=2):
    return f"{x:+.{casas}f}".replace(".", ",").replace("-", "−")


def ler_trocas(linhas):
    """Cooperações do mercado nos blocos seguintes, contra a tarefa não ter sido feita."""
    def dif(fim, xs):
        return media([st.fmean(x["cooperações"][fim]) - st.fmean(x["cooperações"]["sem troca"]) for x in xs])
    fins = [f for f in FINS if f != "sem troca"]
    print(f"{len(linhas)} trades\n\n| Cenário | " + " | ".join(fins) + " |\n| :-- |" + " --: |" * len(fins))
    grupos = {c: [x for x in linhas if x["cenário"] == c] for c in dict.fromkeys(x["cenário"] for x in linhas)}
    for nome, xs in (*grupos.items(), ("**todos**", linhas)):
        celulas = ("{} ± {}".format(br(m), br(e)[1:]) for m, e in (dif(f, xs) for f in fins))
        print(f"| {nome} | " + " | ".join(celulas) + " |")


def ler_noticias(linhas):
    """As cooperações do mercado, comparadas na mesma semente."""
    por = {(caso, at): {x["semente"]: x for x in linhas if (x["caso"], x["atitude"]) == (caso, at)}
           for caso in NOTICIAS for at in ATITUDES}

    def dif(a, b):
        return "{} ± {}".format(*(br(x).lstrip("+" * i) for i, x in enumerate(media(
            [por[a][s]["cooperações"] - y["cooperações"] for s, y in por[b].items()]))))
    for caso in (VERDADE, MENTIRA):
        print(f"\n{caso} ({len(por[caso, 'ignoram'])} sementes)\n\n| Se todos | Cooperações | Vítimas sem pagamento | "
              "Ganho do moderador | Cooperações, contra ignorar | Decisões de quem ouve |"
              + " Custo da mentira |" * (caso == MENTIRA) + "\n| :-- |" + " --: |" * (5 + (caso == MENTIRA)))
        for at in ATITUDES:
            c, v, g, d = (st.fmean(y[k] for y in por[caso, at].values()) for k in
                          ("cooperações", "sem_pagamento", "ganho_de_quem_traiu", "decisões"))
            print(f"| {at} | {br(c, 1)[1:]} | {br(v)[1:]} | {br(g, 1)} | {dif((caso, at), (caso, 'ignoram'))} | "
                  f"{d:.0f} |" + f" {dif((caso, at), (NINGUEM, at))} |" * (caso == MENTIRA))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("o_que", choices=("trocas", "noticias", "ler"))
    ap.add_argument("arquivos", nargs="*", help="as medições a ler")
    ap.add_argument("--saida", help="onde gravar as medições, uma por linha")
    ap.add_argument("--sementes", type=int, default=40, help="episódios por cenário, ou por caso e atitude")
    ap.add_argument("--por-episodio", type=int, default=3, help="trades medidos em cada episódio")
    ap.add_argument("--futuros", type=int, default=4, help="futuros de cada trade")
    ap.add_argument("--blocos", type=int, help="blocos que se contam: 20 depois do trade, ou 40 no das notícias")
    ap.add_argument("--processos", type=int, default=4)
    a = ap.parse_args()
    a.blocos = a.blocos or (20 if a.o_que == "trocas" else 40)
    if a.o_que == "ler":
        linhas = [json.loads(x) for f in a.arquivos for x in open(f, encoding="utf-8")]
    else:
        sementes = range(SEMENTE, SEMENTE + a.sementes)
        tarefas = [(c, s) for c in CENARIOS for s in sementes] if a.o_que == "trocas" else \
            [(c, at, s) for c in NOTICIAS for s in sementes for at in ATITUDES]
        with ProcessPoolExecutor(a.processos) as ex:
            linhas = [x for xs in ex.map(partial(globals()[a.o_que], a), tarefas) for x in xs]
        if a.saida:
            with open(a.saida, "w", encoding="utf-8") as fh:
                fh.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in linhas)
    for ler, campo in ((ler_trocas, "trade"), (ler_noticias, "caso")):
        xs = [x for x in linhas if campo in x]
        if xs:
            ler(xs)


if __name__ == "__main__":
    main()
