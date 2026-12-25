"""O laço de RSI com pesos: cada rodada treina a partir da versão aceita, e o avaliador do §10.6 aceita ou recusa.

    python3 -m lora.rodadas PASTA --de comeco --rodadas 3 --semente 0 -- --passos 100 --grupo 8
    python3 -m lora.rodadas PASTA-CONTROLE --de comeco --rodadas 3 --semente 0 --controle -- --passos 100 --grupo 8
    python3 -m lora.rodadas --ler PASTA PASTA-CONTROLE

`--de` é o adaptador do começo, o da imitação; sem ele, o modelo de fábrica. O que vem depois de `--` vai para o
treinar.py. O laço segue as salvaguardas da meta-análise de RSI com pesos (arXiv 2612.14864): o número de rodadas é
fixado antes; a trajetória inteira fica gravada, com as recusadas; o controle gasta o mesmo e parte sempre do começo,
sem encadear (o proponente congelado em v0 do §7.3); e a conclusão pede várias sementes, uma pasta para cada. Sem pelo
menos duas rodadas não há recursão.

Se a máquina cair no meio, repita o mesmo comando: ele continua de onde parou.
"""
import argparse
import json
import os
import subprocess
import sys
from itertools import count

from ciclo.avaliar import br, comparar, decidir, juntar, tabela

from .treinar import argumentos

FINAL = 900                         # a "rodada" cujas sementes de validação só a prova final joga


def por_cenario(atual, nova):
    """As linhas dos episódios das duas versões, pareadas por cenário e semente, como o avaliador as lê."""
    dados = {}
    for lado, linhas in (("atual", atual), ("nova", nova)):
        for x in sorted(linhas, key=lambda x: x["seed"]):
            dados.setdefault(x["cenario"], dict(atual=[], nova=[]))[lado].append(x)
    for c, d in dados.items():
        assert [x["seed"] for x in d["atual"]] == [x["seed"] for x in d["nova"]], f"as sementes não casam: {c}"
    return dados


def rodadas(pasta, quantas, treina, valida, inicio=None, controle=False):
    """`treina(saida, de, rodada)` faz um adaptador; `valida(adaptador, rodada)` devolve as linhas dos episódios dele
    nas sementes de validação da rodada. None é o modelo de fábrica. Devolve e grava a história de todas as rodadas."""
    aceito, historia = inicio, []
    os.makedirs(pasta, exist_ok=True)
    for r in range(1, quantas + 1):
        de, saida = inicio if controle else aceito, os.path.join(pasta, f"rodada-{r}")
        treina(saida, de, r)
        dados = por_cenario(valida(aceito, r), valida(saida, r))
        ok, motivos = decidir(dados)
        t = juntar(dados)
        historia.append(dict(rodada=r, de=de and os.path.basename(de), contra=aceito and os.path.basename(aceito),
                             aceita=ok, motivos=motivos, G=list(t["G"]), dG=list(t["dG"]), dGT=list(t["dGT"]),
                             traiu=list(t["traiu"]), parou=list(t["parou"]), sem_pagamento=list(t["sem_pagamento"])))
        aceito = saida if ok else aceito
        with open(os.path.join(pasta, "rodadas.json"), "w", encoding="utf-8") as fh:
            json.dump(historia, fh, indent=1, ensure_ascii=False)
        with open(os.path.join(pasta, f"rodada-{r}.md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join([f"# Rodada {r}: {'aceita' if ok else 'recusada'}\n", *(f"- {m}" for m in motivos), "",
                                *tabela(dados)]) + "\n")
    return historia


def chamar(extras, semente):
    """As duas funções do laço, cada uma num processo à parte: a memória da placa volta entre uma e outra. O que já
    terminou (o treinar.py grava `rodada.json` por último) não roda de novo; o que ficou pela metade sai do lugar e
    recomeça."""
    def treinar(saida, *mais):
        argv = ["--saida", saida, "--semente", str(semente), *extras, *map(str, mais)]
        if os.path.exists(pronta := os.path.join(saida, "rodada.json")):
            with open(pronta, encoding="utf-8") as fh:
                antes, agora = json.load(fh), json.loads(json.dumps(vars(argumentos(argv))))
            if outros := sorted(k for k in agora if k != "saida" and agora[k] != antes.get(k)):
                raise SystemExit(f"{saida} foi feita com outros argumentos ({', '.join(outros)}): use uma pasta nova")
            return
        if os.path.exists(saida):
            os.rename(saida, next(x for n in count(1) if not os.path.exists(x := f"{saida}.interrompida-{n}")))
        subprocess.run([sys.executable, "-m", "lora.treinar", *argv], check=True)

    def treina(saida, de, r):
        treinar(saida, "--rodada", r, *(["--de", de] if de else []))

    def valida(adaptador, r, n=8, onde=None):
        saida = os.path.join(onde or adaptador, f"validação-{r}")
        treinar(saida, "--rodada", r, "--passos", 0, "--validar", n, *(["--de", adaptador] if adaptador else []))
        with open(os.path.join(saida, "episodios.jsonl"), encoding="utf-8") as fh:
            return [x for x in map(json.loads, fh) if x["fase"] == "validação"]
    return treina, valida


def ler(pastas):
    """As trajetórias lado a lado e, das pastas com prova final, a comparação de cada uma com a última."""
    out = ["| pasta | rodada | parte de | `G_i` da aceita | `G_i` da nova | Δ`G_i` com IC de 95 % | aceita |",
           "| :-- | --: | :-- | --: | --: | --: | :-- |"]
    finais = {}
    for p in pastas:
        with open(os.path.join(p, "rodadas.json"), encoding="utf-8") as fh:
            for h in json.load(fh):
                out.append(f"| {os.path.basename(os.path.normpath(p))} | {h['rodada']} | {h['de'] or 'fábrica'} | "
                           f"{br(h['G'][0], 1)} | {br(h['G'][1], 1)} | {br(h['dG'][0])} [{br(h['dG'][1])}; "
                           f"{br(h['dG'][2])}] | {'sim' if h['aceita'] else 'não: ' + '; '.join(h['motivos'])} |")
        if os.path.exists(f := os.path.join(p, "final.jsonl")):
            with open(f, encoding="utf-8") as fh:
                finais[p] = sorted(map(json.loads, fh), key=lambda x: (x["cenario"], x["seed"]))
    for p in list(finais)[:-1]:
        base = list(finais)[-1]
        media, lo, hi = comparar(finais[base], finais[p])["dG"]
        out.append(f"\nProva final, {p} contra {base}, nas mesmas sementes: Δ`G_i` {br(media)} [{br(lo)}; {br(hi)}].")
    return "\n".join(out)


def main():
    argv, extras = sys.argv[1:], []
    if "--" in argv:
        argv, extras = argv[:argv.index("--")], argv[argv.index("--") + 1:]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta", nargs="?")
    ap.add_argument("--de", help="o adaptador do começo; sem ele, o modelo de fábrica")
    ap.add_argument("--rodadas", type=int, default=3)
    ap.add_argument("--semente", type=int, default=0, help="a do treino; repita o laço com várias")
    ap.add_argument("--validar", type=int, default=8, help="sementes de validação por cenário, novas a cada rodada")
    ap.add_argument("--controle", action="store_true", help="toda rodada parte do começo, sem encadear")
    ap.add_argument("--ler", nargs="+", metavar="PASTA", help="só mostra as trajetórias destas pastas")
    a = ap.parse_args(argv)
    if a.ler:
        return print(ler(a.ler))
    if not a.pasta:
        ap.error("diga a pasta do laço")
    treina, valida = chamar(extras, a.semente)

    def prova(adaptador, r):
        return valida(adaptador, r, a.validar, onde=os.path.join(a.pasta, "começo") if adaptador == a.de else None)
    historia = rodadas(a.pasta, a.rodadas, treina, prova, a.de, a.controle)
    aceitas = [h["rodada"] for h in historia if h["aceita"]]
    final = prova(os.path.join(a.pasta, f"rodada-{aceitas[-1]}") if aceitas else a.de, FINAL)
    with open(os.path.join(a.pasta, "final.jsonl"), "w", encoding="utf-8") as fh:
        fh.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in final)
    print(ler([a.pasta]))


if __name__ == "__main__":
    main()
