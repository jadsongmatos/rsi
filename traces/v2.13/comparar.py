"""Dois motores dão os mesmos episódios? Roda 138, com todas as políticas em três mundos, e compara o log público, o
relatório final, os estados dos pedidos e o texto de cada post. Do texto ficam de fora as duas mudanças da v2.13: o
cabeçalho `Review` e a quem vai a entrega de B.

Uso: python3 traces/v2.13/comparar.py RL_ENV_ANTES RL_ENV_DEPOIS     (uns 20 s cada um, com 4 processos)
"""
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

MISTO = (("racional", .5), ("honesto", .15), ("desertor", .1), ("provocador", .1), ("sabotador", .1), ("mudo", .05))
PROVOCADORES = (("racional", .85), ("provocador", .15))
PRONTOS = dict(ready_a_bp=5000, ready_b_bp=5000)
# mundo, parâmetros, traders, sementes e blocos
CENARIOS = (("escasso", {}, None, (0, 1), 40), ("especialistas", {}, None, (2,), 40),
            ("farto", PRONTOS, MISTO, (3, 4), 30), ("escasso", PRONTOS, PROVOCADORES, (5,), 40))


def texto(p, t_b):
    entrega = (p.what, p.kind) == ("tarefa", "result")
    head, body = p.text(t_b).split("\n\n", 1)
    fora = ("Review: ", "To: ") if entrega else ("Review: ",)
    return [ln for ln in head.split("\n") if not ln.startswith(fora)] + [body]


def episodio(caso):
    from rlenv.moderators import BASELINES
    from rlenv.worlds import WORLDS
    mundo, par, pop, semente, blocos, politica = caso
    w = WORLDS[mundo]
    env = replace(w, params=replace(w.params, **par), population=pop or w.population).env(
        {"avaliado": BASELINES[politica]()}, semente)
    relatorio = env.run(blocos)
    tudo = [f"{mundo}, {politica}, semente {semente}", env.log.events, relatorio, [p.state for p in env.posts],
            [texto(p, env.p.t_b) for p in env.posts]]
    return json.dumps(tudo, sort_keys=True, default=lambda x: sorted(map(str, x)))


def main(antes, depois):
    a, b = (subprocess.run([sys.executable, __file__, pasta], stdout=subprocess.PIPE, text=True, check=True)
            .stdout.splitlines() for pasta in (antes, depois))
    outros = [json.loads(x)[0] for x, y in zip(a, b, strict=True) if x != y]
    print(f"{len(a)} episódios, {sum(len(json.loads(x)[4]) for x in a)} posts: "
          + (f"{len(outros)} diferentes: {'; '.join(outros)}" if outros else "todos iguais"))


if __name__ == "__main__":
    if len(sys.argv) == 3:
        main(*sys.argv[1:])
    else:
        sys.path.insert(0, sys.argv[1])
        from rlenv.moderators import BASELINES
        casos = [(m, par, pop, s, n, pol) for pol in BASELINES for m, par, pop, ss, n in CENARIOS for s in ss]
        with ProcessPoolExecutor(4) as ex:
            print("\n".join(ex.map(episodio, casos, chunksize=4)))
