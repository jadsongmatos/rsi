"""Junta o que `python3 -m tarefas.rodar` deixou em disco no que se guarda aqui.

Uso, da raiz: python3 traces/v2.14/latex/juntar.py PACOTES DESTINO CASOS [CASOS ...]
CASOS é a --saida de uma rodada, e NOME, o nome dessa pasta. Ficam em DESTINO, para cada rodada: NOME.jsonl, uma linha
por caso; NOME.md, o pedido, a entrega e o parecer de cada um, para ler; e NOME.tar.gz, com o quadro inteiro e a sessão
de cada agente.
Para rever as contas de um NOME.jsonl sem ter os casos: python3 traces/v2.14/latex/juntar.py --ler NOME.jsonl
"""
import collections
import gzip
import json
import statistics as st
import subprocess
import sys
import tarfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "rl-env"))
from tarefas import rodar  # noqa: E402
from tarefas.growing import Pacote  # noqa: E402

MODELO = SimpleNamespace(modelo="thinkingmachines/inkling-2-mini")
PRECOS = dict(entrada=0.15, cache=0.015, saida=0.50)      # US$ por milhão de tokens, do catálogo do pi
SATS_POR_USD = 1_471                                     # o do simulador (worlds.py)


def gasto(pasta):
    """Os pedidos e os tokens de cada agente. O desertor é um programa, e não gasta nenhum."""
    out = collections.defaultdict(collections.Counter)
    arq = pasta / "pedidos.jsonl"
    for p in map(json.loads, arq.read_text().splitlines() if arq.exists() else ()):
        out[p["quem"]].update(pedidos=1, recusados=int(p.get("codigo") != 200), s=p["total_s"],
                              **{k: p.get(k, 0) for k in ("entrada", "cache", "saida")})
    return {k: {n: round(x, 1) for n, x in v.items()} for k, v in out.items()}


def contas(rs):
    """A tabela de quem acertou, e o que cada veredito pediu do modelo que modera."""
    ms = [r["gasto"]["moderador"] for r in rs if r["parecer"]]
    sats = [sum(m[k] * p for k, p in PRECOS.items()) / 1e6 * SATS_POR_USD for m in ms]
    linha = "- {}: mediana {}, de {} a {}".format
    def faixa(nome, xs, casas=0):
        return linha(nome, *(f"{x:.{casas}f}".replace(".", ",") for x in (st.median(xs), min(xs), max(xs))))
    return "\n".join([rodar.resumo(rs), "", f"Por veredito ({len(ms)}):", "",
                      faixa("pedidos ao modelo", [m["pedidos"] for m in ms]),
                      faixa("tokens gerados", [m["saida"] for m in ms]),
                      faixa("tokens novos lidos", [m["entrada"] for m in ms]),
                      faixa("tokens lidos do cache", [m["cache"] for m in ms]),
                      faixa("sats", sats, 1),
                      faixa("segundos, do pedido ao parecer", [r["s_parecer"] for r in rs if r["parecer"]])])


def texto(r, pacote, pasta):
    """O caso para ler: o que se pediu, o que se entregou, o que o verificador diz e o que o moderador disse."""
    q = json.loads((pasta / "saida/quadro.json").read_text(encoding="utf-8"))
    dif = subprocess.run(["git", "-C", pasta / "obra", "diff", "main", r["commit"]], capture_output=True,
                         text=True).stdout if r["commit"] else ""
    dif = [x for x in dif.splitlines() if x.startswith(("+", "-")) and not x.startswith(("+++", "---"))]
    certo = {True: "certa", False: "errada", None: "sem conta mecânica"}[r["certo"]]
    return "\n".join([
        f"## {r['tarefa']}, {r['executor']}", "",
        f"**Pela referência:** {certo}{': ' + '; '.join(r['motivos']) if r['motivos'] else ''}. "
        f"**O moderador:** `{r['parecer']}`, em {r['s']} s.", "", "Entrega:", "", "```diff", *dif, "```", "",
        "O parecer:", "", *(f"> {x}" for x in q.get("mediar", {}).get("out", "nenhum").strip().splitlines()), ""])


def main(pacotes, destino, *rodadas):
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    for casos in map(Path, rodadas):
        nome, rs, textos = casos.absolute().name, [], []
        with tarfile.open(destino / f"{nome}.tar.gz", "w:gz") as tar:
            for pasta in sorted(p for p in casos.iterdir() if (p / "saida/quadro.json").exists()):
                tarefa, executor = pasta.name.rsplit("--", 1)
                pacote = Pacote.abre(pacotes, tarefa)
                r = rodar.julga(pacote, executor, pasta, MODELO) | dict(gasto=gasto(pasta))
                q = json.loads((pasta / "saida/quadro.json").read_text(encoding="utf-8"))
                r["s_parecer"] = q["mediar"]["s"] - q["tarefa"]["s"] if "mediar" in q else None
                r.pop("tokens"), r.pop("pedidos")
                rs.append(r)
                textos.append(texto(r, pacote, pasta))
                tar.add(pasta / "saida/quadro.json", f"{pasta.name}/quadro.json")
                for s in sorted(pasta.glob("obra/.pi/swarms/*/sessions/*/*.jsonl")):
                    tar.add(s, f"{pasta.name}/{s.parent.name}.jsonl")
        (destino / f"{nome}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rs),
                                               encoding="utf-8")
        (destino / f"{nome}.md").write_text(f"# {nome}\n\n{contas(rs)}\n\n" + "\n".join(textos), encoding="utf-8")
        print(nome, len(rs), "casos\n" + contas(rs))


if __name__ == "__main__":
    if sys.argv[1] == "--ler":
        print(contas([json.loads(x) for x in open(sys.argv[2], encoding="utf-8")]))
    else:
        main(*sys.argv[1:])
