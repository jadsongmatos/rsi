"""Os lotes de episódios de que saem os números do README do simulador e da spec v2.10.

Da raiz do repositório:
    python3 traces/medicoes/medir.py PASTA                              # todos os grupos, uns 30 min com 4 processos
    python3 traces/medicoes/medir.py PASTA principal proprias           # só estes
    python3 traces/medicoes/medir.py --ler traces/medicoes principal    # as médias do que já está gravado

Grava um GRUPO.json.gz por grupo, com uma linha por episódio: [cenário, política, semente, dados]. Em `dados`:
    m         o relatório do moderador avaliado (`G` é o ganho dele; dinheiro em satoshis)
    rep       o do mercado inteiro (`gt` são as cooperações de todos os moderadores)
    rivais    o resumo dos outros moderadores
    entrada   a carteira com que ele entrou
    marcos    [bloco, evento] de cada traição, quitação e parada dele
    ocupada   que fração da cobertura dos rivais os trades abertos tomaram, na média dos blocos

O grupo `dpt` mede uma mudança que o repositório não tem: a DPT pagar o moderador. Ele precisa de uma cópia do motor com
`dpt-paga-o-moderador.patch` aplicado, indicada em RL_ENV (o README de traces/ mostra os comandos).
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

sys.path.insert(0, os.environ.get("RL_ENV") or str(Path(__file__).resolve().parents[2] / "rl-env"))
from rlenv.moderators import BASELINES                                                              # noqa: E402
from rlenv.params import BTC, Params                                                                # noqa: E402
from rlenv.run import versus                                                                        # noqa: E402
from rlenv.worlds import WORLDS                                                                     # noqa: E402

METADE = dict(nome="farto", ready_a_bp=5_000, ready_b_bp=5_000)
FARTO50 = dict(nome="farto", prov=.5)
BOCA = [(0, 0, 10, 1), (9, 0, 10, 1), (9, 2, 10, 1), (9, 2, 20, 1), (9, 2, 40, 1), (9, 2, 10, 0)]


def boca(f, r, n=10, volta=1):
    """O cenário em que o traído conta a `f`, cada um repassa a `r`, e a traição custa `n` trabalhos de graça."""
    return f"n_a {f} n_r {r} n_g {n} volta {volta}", dict(friends=f, relay=r, free_work=n, forgive=bool(volta))


# grupo: (cenário, argumentos de `mundo`, políticas, sementes, blocos)
GRUPOS = {
    "principal": [
        ("padrao", {}, "v0 gratis investidor oportunista negador impenitente conciliador mudo enxuto", 160, 60)],
    "provocadores": [
        ("0,4 dao", dict(dao=True), "v0 negador oportunista", 160, 60),
        *[(f"{x:g}", dict(prov=x), "v0 negador oportunista impenitente", 160, 60) for x in (.02, .05, .10)],
        *[(f"{x:g} dao", dict(prov=x, dao=True), "v0 negador oportunista", 160, 60) for x in (.02, .05, .10)]],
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
    "especialistas": [
        *[(f"conhece {c}", dict(nome="especialistas", known_mods=c), "v0 fechado ingrato especialista", n, 60)
          for c, n in ((2, 160), (1, 64), (3, 64), (0, 64))],
        *[(f"conhece {c} sem", dict(nome="especialistas", known_mods=c, forwarding=False), "v0", n, 60)
          for c, n in ((2, 160), (1, 64), (3, 64))]],
    # T19: por que n_g = 10, o que o repasse muda, e os episódios longos
    "porque10": [
        *[(f"{x:g}", dict(prov=x), "v0", 64, 60) for x in (0, .05, .10)],
        *[(f"{x:g}, n_g {n}", dict(prov=x, free_work=n), "oportunista", 64, 60)
          for x in (0, .05, .10) for n in (5, 10, 20, 40)]],
    "repasse": [("padrao", {}, "v0 oportunista negador", 160, 60),
                *[(*boca(f, r, volta=v), "oportunista negador", 160, 60)
                  for f, r, v in ((0, 0, 1), (9, 0, 1), (9, 1, 1), (9, 2, 0))]],
    "longo": [("padrao", {}, "v0", 160, 200), ("padrao", {}, "gratis negador", 40, 200),
              *[(*boca(*x), "oportunista", 160, 200) for x in BOCA]],
    # a leitura literal da diretriz: o traído conta só a 2, e cada um avisa mais 2
    "dois-amigos": [("padrao", {}, "v0", 160, 200),
                    *[(*boca(2, 2, n), "oportunista", 160, 200) for n in (10, 20)],
                    ("60 blocos", {}, "v0", 160, 60),
                    ("60 blocos, " + boca(2, 2)[0], boca(2, 2)[1], "oportunista negador", 160, 60)],
    # T20: contas próprias; os casos forjados com a mesma carteira para todos e com carteira fixa só do atacante
    "proprias": [("padrao", {}, "v0 fachada predador lavador", 160, 60),
                 ("padrao, forjado vale", dict(fake_work=True), "lavador", 160, 60),
                 ("0.1", dict(prov=.10), "v0 lavador", 160, 60),
                 ("0.1, forjado vale", dict(prov=.10, fake_work=True), "lavador", 160, 60)],
    "predador": [(f"todos {k:g}", dict(capital=k), "v0 predador", 24, 60) for k in (.33, .5, .75, 1, 2)]
    + [(f"atacante {k:g}", dict(atacante=k), "v0 predador", 24, 60) for k in (.33, .5, .75, 1, 2)],
    "dpt": [(f"atacante 1 {p}", dict(atacante=1, pote=p), "v0 predador", 24, 60) for p in ("devolve", "fica")],
}


def mundo(nome="escasso", prov=0, pop=None, dao=False, capital=None, atacante=None, **params):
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


def episodio(job):
    cenario, args, pol, semente, blocos = job
    w = mundo(**args)
    env = w.env({"avaliado": BASELINES[pol]()}, semente)
    acc = env.acc_of["avaliado"]
    if args.get("atacante"):                                # só a carteira dele é fixa; as dos rivais são sorteadas
        acc.k_i = round(args["atacante"] * BTC)
    entrada, uso, passo = acc.k_i, [0, 0], env.book_step

    def medir_e_andar():
        for a in env.acc_of.values():
            if a is not acc and not a.bankrupt:
                uso[0] += min(a.open_due, a.agg(env.p))
                uso[1] += a.agg(env.p)
        return passo()
    env.book_step = medir_e_andar
    rep = env.run(blocos)
    mods = rep.pop("mods")
    marcos = [[t // env.p.t_b, k] for t, k, m, _ in env.log.events
              if m == "avaliado" and k in ("betrayed", "redeemed", "bankrupt")]
    return [cenario, pol, semente, dict(
        m=mods.pop("avaliado"), rep=rep, entrada=entrada, marcos=marcos,
        rivais={k: {x: v[x] for x in ("G", "cc", "bankrupt", "k_i")} for k, v in mods.items()},
        ocupada=round(uso[0] / uso[1], 4) if uso[1] else None)]


def ler(pasta, grupo):
    """{(cenário, política): {semente: dados}}"""
    out = {}
    with gzip.open(Path(pasta, f"{grupo}.json.gz"), "rt", encoding="utf-8") as fh:
        for cenario, pol, semente, dados in json.load(fh):
            out.setdefault((cenario, pol), {})[semente] = dados
    return out


def tabela(pasta, grupo):
    """As médias de cada política e a diferença contra o v0 do mesmo mundo (IC de 95 %, semente a semente)."""
    d = ler(pasta, grupo)
    print(f"\n{grupo}\n| cenário | política | episódios | G_i | contra o v0 | mercado inteiro contra o v0 | traições | "
          "parou sem dinheiro |\n| :-- | :-- |" + " --: |" * 6)
    for (cenario, pol), eps in d.items():
        base = next((d[c, "v0"] for c in (cenario, cenario.split(", ")[0], "padrao") if (c, "v0") in d), None)

        def contra(get):
            if not base or base is eps or not set(eps) <= set(base):
                return "—"
            return versus([get(eps[s]) for s in eps], [get(base[s]) for s in eps])
        print(f"| {cenario} | {pol} | {len(eps)} | {st.mean(e['m']['G'] for e in eps.values()):.1f} | "
              f"{contra(lambda e: e['m']['G'])} | {contra(lambda e: e['rep']['gt'])} | "
              f"{sum(e['m']['betrayed'] for e in eps.values())} | {sum(e['m']['bankrupt'] for e in eps.values())} |")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pasta")
    ap.add_argument("grupos", nargs="*", metavar="GRUPO", help=" ".join(GRUPOS))
    ap.add_argument("--ler", action="store_true", help="não roda: mostra as médias do que está na pasta")
    ap.add_argument("--sementes", type=int, help="só as primeiras, para conferir depressa")
    a = ap.parse_args()
    for g in a.grupos or GRUPOS:
        if g == "dpt" and not a.ler and not hasattr(Params, "pote"):
            print("dpt: pulado, porque o motor não tem o patch dpt-paga-o-moderador.patch", file=sys.stderr)
            continue
        if not a.ler:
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
        if a.ler:
            tabela(a.pasta, g)


if __name__ == "__main__":
    main()
