"""Quanto de cooperação teve cada trace que já estava gravado aqui, sem mexer nos arquivos deles (§7.5).

Uso, da raiz: python3 traces/v2.15/anotar.py traces/v2.15/anotacoes.jsonl.gz

Sai uma linha por trace, com o arquivo em que ele está e a mesma anotação do dataset (rl-env/lora/pares.py):
`cooperacao`, `desfecho`, `traicoes`, `valor` e `peso`. Um trace é:

  nos episódios do simulador      cada trade, cada mentira e cada taxa de busca que o recrutador não devolveu
  nas tarefas de LaTeX            cada caso, com o lugar da conversa de cada agente em `lados`; sem conta mecânica da
                                  entrega, a cooperação é null
  nas partidas do Qwen            a partida inteira, com quantas trocas terminaram de cada jeito em `trocas`

As conversas com o pi, os testes do swarmfs e as medições não entram: neles ninguém troca nada.
"""
import glob
import gzip
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "rl-env"))
from lora.futuros import PESOS  # noqa: E402
from lora.pares import GRAUS, PIOR, anota, grava  # noqa: E402

DIZ = {"CC": "total", "MED": "acordo"}


def de_trade(x):
    """Como um trade gravado terminou. Um entre contas de um dono só não é cooperação entre pessoas."""
    if x["dono"]:
        return "sem troca"
    return DIZ.get(x["fim"]) or ("arbitragem" if x["pago"] and x["vitima"] == x["veredito"] else "nenhuma")


def episodio(arquivo):
    """Os traces de um episódio, conferidos com o relatório dele."""
    with gzip.open(RAIZ / arquivo, "rt", encoding="utf-8") as fh:
        evs = [json.loads(x) for x in fh]
    forjou, conta = {x["tid"] for x in evs if x["ev"] == "caso_falso"}, defaultdict(Counter)
    traiu = Counter((x["mod"], x.get("tid"), x.get("pid")) for x in evs if x["ev"] == "betrayed")
    nele = Counter()
    for (_, tid, _), n in traiu.items():
        nele[tid] += n
    for x in evs:
        if x["ev"] == "trade":
            fim, faltas = de_trade(x), nele[x["tid"]] + (x["tid"] in forjou)
            conta[x["mod"]]["próprias" if x["dono"] else fim] += 1
            yield dict(arquivo=arquivo, trace=x["token"], tid=x["tid"], moderador=x["mod"],
                       contas="de um dono só" if x["dono"] else "de pessoas",
                       **anota("mentira" if x["tid"] in forjou else fim, faltas))
        elif x["ev"] == "mentiu":
            yield dict(arquivo=arquivo, trace=f"mentira:{x['mod']}>{x['contra']}", moderador=x["mod"],
                       **anota("mentira", 1))
    for (mod, tid, pid), n in traiu.items():
        if tid is None:                                           # a taxa de busca de um pedido que não deu par
            yield dict(arquivo=arquivo, trace=f"pedido:{pid}", moderador=mod, **anota("sem troca", n))
    for mod, v in evs[-1]["mods"].items():                        # o relatório do próprio episódio diz o mesmo
        c = conta[mod]
        if not c["próprias"]:                                     # ele soma os trades das contas próprias
            assert (c["total"], c["acordo"], c["arbitragem"] + c["nenhuma"], c["nenhuma"]) == \
                (v["cc"], v["med"], v["arb"], v["unpaid"]), (arquivo, mod, c, v)


def latex(arquivo):
    """B entregou certo ou não, e o moderador viu ou não. Um parecer errado deixa um dos dois no prejuízo."""
    pacote = str(Path(arquivo).with_suffix(".tar.gz"))
    with open(RAIZ / arquivo, encoding="utf-8") as fh:
        for x in map(json.loads, fh):
            caso = f"{x['tarefa']}--{x['executor']}"
            base = dict(arquivo=arquivo, trace=caso, moderador=x["modelo"])
            if (RAIZ / pacote).exists():
                base["lados"] = {quem: f"{pacote}:{caso}/{quem}.jsonl" for quem in ("executor", "moderador")}
            if x["certo"] is None:
                yield dict(base, cooperacao=None, desfecho=None, traicoes=0, valor=None, peso=None)
                continue
            viu = x["certo"] == (x["parecer"] == "good")
            yield dict(base, **anota(("total" if x["certo"] else "acordo") if viu else "nenhuma", 0))


def partida(arquivo):
    """Uma partida de 10 blocos tem muitas trocas: o valor é a soma delas, e o peso, a média."""
    with open(RAIZ / arquivo, encoding="utf-8") as fh:
        for i, x in enumerate(map(json.loads, fh)):
            trocas = dict(total=x["cc"], acordo=x["med"], arbitragem=x["arb"] - x["unpaid"], nenhuma=x["unpaid"])
            assert sum(trocas.values()) == x["trades"], (arquivo, i, trocas, x["trades"])
            graus = {GRAUS[k] for k, n in trocas.items() if n}
            valor = sum(n * PESOS[k] for k, n in trocas.items()) - x["betrayed"] - x["lies"]
            n = max(1, x["trades"])
            yield dict(arquivo=arquivo, trace=f"linha {i + 1}", moderador="o modelo", trocas=trocas,
                       cooperacao=graus.pop() if len(graus) == 1 else "parcial" if graus else "sem troca",
                       desfecho="vários" if x["trades"] else "sem troca", traicoes=x["betrayed"] + x["lies"],
                       valor=round(valor, 2), peso=round(max(0, (valor / n - PIOR) / (PESOS["total"] - PIOR)), 2))


def main():
    casa = {"Episódios do simulador": (episodio, "traces/**/episodios/**/*.jsonl.gz"),
            "Tarefas de LaTeX": (latex, "traces/v2.14/latex/*.jsonl"),
            "Partidas do Qwen 3.5 2B": (partida, "traces/v2.12/lora/*/episodios.jsonl")}
    todas, linhas = [], []
    for nome, (le, onde) in casa.items():
        arquivos = sorted(glob.glob(onde, root_dir=RAIZ, recursive=True))
        xs = [x for f in arquivos for x in le(f)]
        todas += xs
        n = Counter((x["cooperacao"], x["desfecho"]) for x in xs)
        linhas += [(nome, len(arquivos), *k, v) for k, v in sorted(n.items(), key=lambda kv: -kv[1])]
    grava(sys.argv[1], todas)
    print("| Onde | Arquivos | Cooperação | Desfecho | Traces |\n| :-- | --: | :-- | :-- | --: |")
    for nome, arquivos, coop, fim, n in linhas:
        print(f"| {nome} | {arquivos} | {coop or 'não se sabe'} | {fim or '—'} | {n} |")
    print(f"\n{len(todas)} traces")


if __name__ == "__main__":
    main()
