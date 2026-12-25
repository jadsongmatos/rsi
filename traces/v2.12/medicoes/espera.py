"""Quantos trabalhos de graça até alguém voltar a pagar quem traiu, contando também as vezes em que ninguém voltou.

Da raiz do repositório, com 4 processos e em cerca de 1 min:
    python3 traces/v2.12/medicoes/espera.py traces/v2.12/medicoes          # roda de novo e grava espera.json.gz
    python3 traces/v2.12/medicoes/espera.py --ler traces/v2.12/medicoes    # só lê o que está gravado

Cada traição que queima a reputação abre uma espera. Ela termina quando alguém volta a pagá-lo e o trade dá (C, C), ou é
cortada pela traição seguinte ou pelo fim do episódio. Olhar só as que terminaram daria um número baixo demais: as
longas são as que mais ficam cortadas. O estimador de Kaplan-Meier conta as duas. O arquivo tem, por caso, um par
[trabalhos de graça, voltaram a pagá-lo?] por espera.
"""
import argparse
import gzip
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import medir

# caso: (grupo e cenário de medir.py com as sementes em que ele traiu, política, argumentos do mundo, blocos)
CASOS = {"60 blocos": ("principal", "padrao", "oportunista", {}, 60),
         "60 blocos, 10 % de provocadores": ("provocadores", "0.1", "oportunista", dict(prov=.10), 60),
         "200 blocos": ("longo", "padrao", "oportunista", {}, 200),
         "60 blocos, negador": ("principal", "padrao", "negador", {}, 60)}


def esperas(job):
    pol, args, blocos, semente = job
    env = medir.mercado(medir.mundo(**args), pol, semente, None)
    env.run(blocos)
    out, n, aberta = [], 0, False
    for _, evento, mod, dados in env.log.events:
        if mod != "avaliado":
            continue
        if evento == "rep_burned":
            if aberta:
                out.append([n, False])
            n, aberta = 0, True
        elif evento == "free_work":
            n += dados["share"]
        elif evento == "redeemed":
            assert aberta and n == dados["free"], (n, dados)
            out.append([n, True])
            aberta = False
    return out + ([[n, False]] if aberta else [])


def sobrevida(xs):
    """[(n, parte que ainda não voltou a ser paga depois de n trabalhos)], por Kaplan-Meier."""
    s, curva = 1.0, []
    for n in sorted({n for n, voltou in xs if voltou}):
        s *= 1 - sum(voltou and m == n for m, voltou in xs) / sum(m >= n for m, _ in xs)
        curva.append((n, s))
    return curva


def quantil(xs, q):
    """Depois de quantos trabalhos a parte q das esperas já terminou; None se nunca chega lá."""
    return next((n for n, s in sobrevida(xs) if s <= 1 - q + 1e-12), None)


def resumo(xs):
    return dict(esperas=len(xs), voltaram=sum(voltou for _, voltou in xs),
                **{f"q{q}": quantil(xs, q / 100) for q in (25, 50, 75)})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta")
    ap.add_argument("--ler", action="store_true")
    ap.add_argument("--processos", type=int, default=4)
    a = ap.parse_args()
    arq = Path(a.pasta, "espera.json.gz")
    if not a.ler:
        with ProcessPoolExecutor(a.processos) as ex:
            dados = {}
            for caso, (grupo, cenario, pol, args, blocos) in CASOS.items():
                traiu = [s for s, e in medir.ler(a.pasta, grupo)[cenario, pol].items() if e["m"]["rep_burned"]]
                dados[caso] = [x for xs in ex.map(esperas, [(pol, args, blocos, s) for s in sorted(traiu)]) for x in xs]
        arq.write_bytes(gzip.compress(json.dumps(dados).encode(), mtime=0))
    print("| caso | esperas | terminaram | 25 % em até | metade em até | 75 % em até |\n| :-- |" + " --: |" * 5)
    for caso, xs in json.loads(gzip.decompress(arq.read_bytes())).items():
        r = resumo(xs)
        print(f"| {caso} | {r['esperas']} | {r['voltaram']} |",
              " | ".join("—" if r[k] is None else f"{r[k]:g}" for k in ("q25", "q50", "q75")), "|")


if __name__ == "__main__":
    main()
