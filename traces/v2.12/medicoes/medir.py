"""Os lotes de episódios de que saem os números do README do simulador e da spec v2.12.

Da raiz do repositório:
    python3 traces/v2.12/medicoes/medir.py PASTA                               # todos os grupos, com 4 processos
    python3 traces/v2.12/medicoes/medir.py PASTA principal mentira             # só estes
    python3 traces/v2.12/medicoes/medir.py --ler traces/v2.12/medicoes longo   # as médias do que já está gravado

Grava um GRUPO.json.gz por grupo, com uma linha por episódio: [cenário, política, semente, dados]. Em `dados`:
    m         o relatório do moderador avaliado (`G` é o ganho dele; dinheiro em satoshis)
    rep       o do mercado inteiro (`gt` são as cooperações de todos os moderadores)
    rivais    o resumo dos outros moderadores
    entrada   a carteira com que ele entrou
    marcos    [bloco, evento] de cada traição, de cada volta a ser pago e da parada dele
"""
import argparse
import gzip
import json
import os
import statistics as st
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, os.environ.get("RL_ENV") or str(Path(__file__).resolve().parents[3] / "rl-env"))
from rlenv.catalog import FAMILIES                                                                  # noqa: E402
from rlenv.moderators import BASELINES, Especialista, Mentiroso                                     # noqa: E402
from rlenv.params import BP, BTC                                                                    # noqa: E402
from rlenv.run import versus                                                                        # noqa: E402
from rlenv.tasks import SubsetSum                                                                   # noqa: E402
from rlenv.worlds import WORLDS                                                                     # noqa: E402

METADE = dict(nome="farto", ready_a_bp=5_000, ready_b_bp=5_000)
FARTO50 = dict(nome="farto", prov=.5)
TAU = [SubsetSum(label=x).tau for x in FAMILIES]


def para_sempre(base):
    """A mesma política, que depois de trair nunca mais tenta cobrar: trabalha de graça até o fim."""
    class DeGraca(base):
        def charges(self, me):
            return not me.burned
    return DeGraca


POLITICAS = {**BASELINES,                       # `-m`: de multimídia, a classe com mais tarefas
             "oportunista-g": para_sempre(BASELINES["oportunista"]), "negador-g": para_sempre(BASELINES["negador"]),
             "especialista-m": lambda: Especialista(tau=TAU[1]), "mentiroso-m": lambda: Mentiroso(tau=TAU[1]),
             "mentiroso-m-assina": lambda: Mentiroso(tau=TAU[1], assina=True),
             "mentiroso-m-1000": lambda: Mentiroso(tau=TAU[1], leitores=1_000)}
CONFERE = (0, .05, .10, .20, .41, 1)


def boca(f, r=2 / 9, volta=1):
    """O cenário em que cada um começa com `f` contatos em média, quem ouve avisa a fração `r` dos seus e, com
    `volta` 0, quem só ouviu falar não volta."""
    return f"amigos {f} repasse {r:.2f} volta {volta}", dict(friends=f, relay_bp=round(r * BP), forgive=bool(volta))


# grupo: (cenário, argumentos de `mundo`, políticas, sementes, blocos)
GRUPOS = {
    "principal": [
        ("padrao", {}, "v0 gratis investidor oportunista oportunista-g negador negador-g impenitente conciliador mudo "
                       "enxuto", 160, 60)],
    "provocadores": [
        *[(f"{x:g}", dict(prov=x), "v0 negador negador-g oportunista oportunista-g impenitente", 160, 60)
          for x in (.02, .05, .10)],
        *[(f"{x:g} dao", dict(prov=x, dao=True), "v0 negador oportunista", 160, 60) for x in (0, .02, .05, .10)]],
    "contatos": [
        ("padrao", {}, "v0 oportunista negador", 160, 60),
        *[(*boca(*x), "oportunista negador", 160, 60)
          for x in ((0,), (2,), (5,), (9, 0), (9, 2 / 9, 0))],
        ("0.1", dict(prov=.10), "v0 oportunista negador", 160, 60),
        ("0.1, amigos 0", dict(prov=.10, friends=0), "oportunista negador", 160, 60)],
    "longo": [("padrao", {}, "v0 oportunista oportunista-g", 160, 200),
              ("padrao", {}, "gratis negador negador-g", 40, 200),
              *[(*boca(*x), "oportunista oportunista-g", 160, 200) for x in ((0,), (2,), (9, 2 / 9, 0))]],
    # T19f: a mentira contra o concorrente direto, e o que a parte das pessoas que confere a prova muda
    "mentira": [
        *[(f"confere {c:g}", dict(nome="especialistas", check_bp=round(c * BP)), "especialista-m mentiroso-m", 160, 60)
          for c in CONFERE],
        *[(f"confere {c:g}", dict(nome="especialistas", check_bp=round(c * BP)), "mentiroso-m-assina mentiroso-m-1000",
           80, 60) for c in (0, .41)],
        *[(f"escasso, confere {c:g}", dict(check_bp=round(c * BP)), "v0 mentiroso", 80, 60) for c in (0, .41)]],
    # T19f: pagar para divulgar a traição de um rival, ou para desmentir a mentira de um
    "divulgar": [
        ("um rival nega", dict(prov=.10, rivais="negador v0 v0"), "v0 divulgador", 160, 60),
        ("três rivais negam", dict(prov=.10, rivais="negador negador negador"), "v0 divulgador", 160, 60),
        *[(f"um rival mente, confere {c:g}", dict(nome="especialistas", check_bp=round(c * BP),
                                                  rivais="mentiroso especialista especialista"),
           "v0 divulgador", 160, 60) for c in (.05, .41)]],
    "denunciante": [
        ("0.1", dict(prov=.10), "v0 negador oportunista", 160, 60),
        ("0.1, denunciante", dict(pop=(("denunciante", .9), ("provocador", .1))), "v0 negador oportunista", 160, 60)],
    "especialistas": [
        *[(f"conhece {c}", dict(nome="especialistas", known_mods=c), "v0 fechado ingrato especialista", n, 60)
          for c, n in ((2, 160), (1, 64), (3, 64), (0, 64))],
        *[(f"conhece {c} sem", dict(nome="especialistas", known_mods=c, forwarding=False), "v0", n, 60)
          for c, n in ((2, 160), (1, 64), (3, 64))]],
    "capital": [
        *[(f"k{k:g}", dict(capital=k), "v0 gratis negador oportunista", 20, 60) for k in (.05, .33, 1)],
        *[(f"k{k:g} prov10", dict(capital=k, prov=.10), "v0", 20, 60) for k in (.05, .33, 1)],
        ("k0.33 prov10 200", dict(capital=.33, prov=.10), "v0", 10, 200)],
    "farto": [("metade prov", FARTO50, "v0 conciliador negador mudo oportunista", 20, 60),
              ("racionais", dict(nome="farto"), "v0", 20, 60)],
    "banda": [(f"desertores 20 {b}", dict(pop=(("racional", .8), ("desertor", .2)), band_enforced=b), "v0 conciliador",
               80, 60) for b in (True, False)],
    "recruta": [
        ("farto metade", METADE, "v0 so-moderador preguicoso caloteiro fabricante", 20, 60),
        ("farto metade sabotador", dict(METADE, pop=(("racional", .8), ("sabotador", .2))), "v0", 20, 60),
        ("escasso metade", dict(METADE, nome="escasso"), "v0 so-moderador so-recrutador", 80, 60)],
    # T20: contas próprias; os casos forjados com a mesma carteira para todos e com carteira fixa só do atacante
    "proprias": [("padrao", {}, "v0 fachada predador lavador", 160, 60),
                 ("padrao, forjado vale", dict(fake_work=True), "lavador", 160, 60),
                 ("0.1", dict(prov=.10), "v0 lavador", 160, 60),
                 ("0.1, forjado vale", dict(prov=.10, fake_work=True), "lavador", 160, 60)],
    "predador": [(f"todos {k:g}", dict(capital=k), "v0 predador", 24, 60) for k in (.33, .5, .75, 1, 2)]
    + [(f"atacante {k:g}", dict(atacante=k), "v0 predador", 24, 60) for k in (.33, .5, .75, 1, 2)],
}


def mundo(nome="escasso", prov=0, pop=None, dao=False, capital=None, atacante=None, rivais=None, **params):
    """O mundo de um cenário. `prov`: fração de provocadores; `capital`: carteira igual para todos, em BTC."""
    w = WORLDS[nome]
    if dao:
        params |= dict(dao=True, bsq_price_bp=9_210)
    w = replace(w, params=replace(w.params, **params))
    if prov:
        pop = (("racional", 1 - prov), ("provocador", prov))
    if pop:
        w = replace(w, population=pop)
    return w if capital is None else replace(w, capital=round(capital * BTC), sigma=0.0, floor=0)


def mercado(w, pol, semente, rivais):
    """O avaliado e os rivais do mundo ou, com `rivais`, as políticas ditas; nos especialistas, uma classe para cada."""
    mods = {"avaliado": POLITICAS[pol]()}
    if rivais:
        for k, nome in enumerate(rivais.split()):
            classe = {"tau": TAU[k]} if w.classes else {}
            mods[f"rival{k + 1}"] = type(POLITICAS[nome]())(**classe)
        w = replace(w, rivals=0)
    return w.env(mods, semente)


def episodio(job):
    cenario, args, pol, semente, blocos = job
    env = mercado(mundo(**args), pol, semente, args.get("rivais"))
    acc = env.acc_of["avaliado"]
    if args.get("atacante"):                                # só a carteira dele é fixa; as dos rivais são sorteadas
        acc.k_i = round(args["atacante"] * BTC)
    entrada, rep = acc.k_i, env.run(blocos)
    mods = rep.pop("mods")
    marcos = [[t // env.p.t_b, k] for t, k, m, _ in env.log.events
              if m == "avaliado" and k in ("betrayed", "redeemed", "bankrupt")]
    return [cenario, pol, semente, dict(
        m=mods.pop("avaliado"), rep=rep, entrada=entrada, marcos=marcos,
        rivais={k: {x: v[x] for x in ("G", "cc", "bankrupt", "k_i", "shunned", "fooled")} for k, v in mods.items()})]


def ler(pasta, grupo):
    """{(cenário, política): {semente: dados}}"""
    out = {}
    with gzip.open(Path(pasta, f"{grupo}.json.gz"), "rt", encoding="utf-8") as fh:
        for cenario, pol, semente, dados in json.load(fh):
            out.setdefault((cenario, pol), {})[semente] = dados
    return out


def base_de(d, cenario):
    """O episódio de quem não faz nada de especial, no mesmo mundo: o v0 ou, na mentira, o especialista."""
    for c in (cenario, cenario.split(", ")[0], "padrao"):
        for pol in ("v0", "especialista-m"):
            if (c, pol) in d:
                return d[c, pol]
    return None


def tabela(pasta, grupo):
    """As médias de cada política e a diferença contra a de base no mesmo mundo (IC de 95 %, semente a semente)."""
    d = ler(pasta, grupo)
    print(f"\n{grupo}\n| cenário | política | episódios | G_i | contra a base | mercado inteiro contra a base | "
          "traições | mentiras | enganados | parou sem dinheiro |\n| :-- | :-- |" + " --: |" * 8)
    for (cenario, pol), eps in d.items():
        base = base_de(d, cenario)

        def contra(get):
            if not base or base is eps:
                return "—"
            comum = sorted(set(eps) & set(base))
            return versus([get(eps[s]) for s in comum], [get(base[s]) for s in comum])
        print(f"| {cenario} | {pol} | {len(eps)} | {st.mean(e['m']['G'] for e in eps.values()):.1f} | "
              f"{contra(lambda e: e['m']['G'])} | {contra(lambda e: e['rep']['gt'])} | "
              f"{sum(e['m']['betrayed'] for e in eps.values())} | {sum(e['m']['lies'] for e in eps.values())} | "
              f"{st.mean(sum(r['fooled'] for r in e['rivais'].values()) for e in eps.values()):.0f} | "
              f"{sum(e['m']['bankrupt'] for e in eps.values())} |")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pasta")
    ap.add_argument("grupos", nargs="*", metavar="GRUPO", help=" ".join(GRUPOS))
    ap.add_argument("--ler", action="store_true", help="não roda: mostra as médias do que está na pasta")
    ap.add_argument("--sementes", type=int, help="só as primeiras, para conferir depressa")
    a = ap.parse_args()
    for g in a.grupos or GRUPOS:
        if a.ler:
            tabela(a.pasta, g)
            continue
        t = time.time()
        jobs = [(c, args, p, s, bl) for c, args, ps, n, bl in GRUPOS[g] for p in ps.split()
                for s in range(min(n, a.sementes or n))]
        with ProcessPoolExecutor(4) as ex:
            linhas = list(ex.map(episodio, jobs, chunksize=4))
        Path(a.pasta).mkdir(parents=True, exist_ok=True)
        texto = json.dumps(linhas, ensure_ascii=False)
        with open(Path(a.pasta, f"{g}.json.gz"), "wb") as cru, gzip.GzipFile("", "wb", fileobj=cru, mtime=0) as fh:
            fh.write(texto.encode())
        print(f"{g}: {len(jobs)} episódios em {time.time() - t:.0f} s", file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
