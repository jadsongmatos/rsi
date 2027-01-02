"""Quantos pares se acertam sem ler nada?

Para cada decisão de cada papel, conta nos pares de treino que tipo de resposta mais ganha: "sim", "A", ou escolher algo
em vez de `nada`. Depois dá sempre essa resposta. Dois lados do mesmo tipo, como dois preços, são cara ou coroa: meio
acerto. Quem treina com os pares só mostra que lê se passar disto.

Uso, de dentro de rl-env/:  python3 ../traces/v2.15/prova/sem_ler.py ../traces/v2.15/dpo
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "rl-env"))
from lora.pares import diz, le, num  # noqa: E402

FIXAS = {"sim", "não", "nada", "A", "B", "abrir a prova", "acreditar"}


def tipo(resposta):
    """A resposta, ou "uma escolha" se ela tem números e nomes, que uma resposta fixa não teria como saber."""
    return resposta if resposta in FIXAS else "uma escolha"


def fixa(treino):
    """A função que diz se a resposta fixa de uma decisão acerta um par: 1, 0 ou meio."""
    ganha = defaultdict(Counter)
    for p in treino:
        sim, nao = tipo(diz(p["chosen"])), tipo(diz(p["rejected"]))
        if sim != nao:
            ganha[p["papel"], p["decisao"]][sim] += 1

    def acerta(papel, decisao, certa, rejeitada):
        n = ganha[papel, decisao]
        sim, nao = n[tipo(certa)], n[tipo(rejeitada)]
        return .5 if sim == nao else float(sim > nao)
    return acerta


def main():
    treino, validacao = (le(Path(sys.argv[1]) / f"{f}.jsonl.gz") for f in ("treino", "validacao"))
    acerta, por = fixa(treino), defaultdict(list)
    certos = {nome: [acerta(p["papel"], p["decisao"], diz(p["chosen"]), diz(p["rejected"])) for p in ps]
              for nome, ps in (("treino", treino), ("validação", validacao))}
    certos["todos"] = certos["treino"] + certos["validação"]
    for p, x in zip(treino + validacao, certos["todos"]):
        por[p["papel"], p["decisao"]].append(x)
    print("| Papel | Decisão | Pares | Sem ler, acerta |\n| :-- | :-- | --: | --: |")
    for (papel, decisao), xs in sorted(por.items(), key=lambda kv: (sum(kv[1]) / len(kv[1]), kv[0])):
        print(f"| {papel} | {decisao} | {len(xs)} | {100 * sum(xs) / len(xs):.0f} % |")
    for nome, xs in certos.items():
        print(f"\n{nome}: {num(sum(xs) / len(xs) * 100, '.1f')} % de {num(len(xs), ',')} pares")


if __name__ == "__main__":
    main()
