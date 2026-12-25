"""Os posts de seis episódios no texto do a2afs, para o leitor dele conferir. Uso, da raiz do repositório:

    python3 traces/v2.11/a2afs/exportar.py rl-env posts.json
"""
import json
import sys
from dataclasses import replace

sys.path.insert(0, sys.argv[1])
from rlenv.moderators import BASELINES  # noqa: E402
from rlenv.worlds import ESPECIALISTAS  # noqa: E402

# Metade das partes não está pronta, e há traders de todo tipo: assim aparecem todos os assuntos de post
mundo = replace(ESPECIALISTAS, params=replace(ESPECIALISTAS.params, ready_a_bp=5000, ready_b_bp=5000),
                population=(("racional", .7), ("desertor", .1), ("provocador", .1), ("sabotador", .1)))
saida = []
for pol, semente in (("v0", 1), ("negador", 2), ("predador", 3), ("ingrato", 4), ("mentiroso", 5), ("divulgador", 6)):
    env = mundo.env({"avaliado": BASELINES[pol]()}, semente)
    env.run(20)
    saida.append(dict(politica=pol, semente=semente, posts=[
        dict(texto=p.text(env.p.t_b), seq=p.seq, para=len(p.to), ref=p.ref.seq if p.ref else None,
             registros=[[[k, str(v)] for k, v in r] for r in p.records]) for p in env.posts]))
with open(sys.argv[2], "w", encoding="utf-8") as fh:
    json.dump(saida, fh, ensure_ascii=False)
print([len(x["posts"]) for x in saida], "posts")
