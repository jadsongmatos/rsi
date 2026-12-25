"""O que cada versão do modelo responde nos julgamentos e nos pedidos de sim ou não, em partidas que ela não imitou.

    python3 traces/v2.12/lora/julga.py SAIDA.json NOME=ADAPTADOR...

O modelo de fábrica entra sempre. Cada um lê a partida inteira como o v0 a jogou, e a cada pedido se vê que resposta ele
daria. O v0 julga pela prova e paga toda vítima: a resposta dele é a certa. Pede rl-env/lora/requirements.txt.
"""
import argparse
import json
import os
import sys
import tempfile
import time
from collections import defaultdict

import torch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../rl-env"))
from lora import treinar  # noqa: E402
from lora.jogo import demonstrar  # noqa: E402

treinar.EXEMPLOS = 98                       # outras sementes que as da imitação
FORA = ("lastro", "oferta", "indicar")      # respostas livres: não há uma certa


def partidas(t, a):
    """Cada partida em tokens, com o lugar e o conteúdo de cada resposta do v0."""
    tok = t.processing_class
    marca = tok("<parameter=resposta>\n", add_special_tokens=False).input_ids
    for i, x in enumerate(treinar.linhas(treinar.sementes(98, 0, a.imitar), "treino", a.cenarios)):
        msgs = demonstrar(x["semente"], x["cenario"], blocos=a.blocos, turnos=a.turnos)
        ditas = [(de["content"].split("assunto=")[1].split()[0],
                  para["tool_calls"][0]["function"]["arguments"]["resposta"])
                 for de, para in zip(msgs[1:], msgs[2:-1]) if para["role"] == "assistant"]
        lote = t.data_collator([t.train_dataset[i]])
        ids, conta = lote["input_ids"][0].tolist(), lote["labels"][0].tolist()
        onde = [k + len(marca) for k in range(len(ids) - len(marca))
                if ids[k:k + len(marca)] == marca and conta[k] != -100]
        assert len(onde) == len(ditas)
        assert all(tok.decode(ids[k:k + 40]).startswith(r) for k, (_, r) in zip(onde, ditas))
        yield x, lote["input_ids"], onde, ditas


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("saida")
    ap.add_argument("adaptadores", nargs="*", metavar="NOME=PASTA")
    ap.add_argument("--modelo", default=treinar.MODELO)
    ap.add_argument("--partidas", type=int, default=12)
    o = ap.parse_args()
    a = treinar.argumentos(["--saida", tempfile.mkdtemp(), "--modelo", o.modelo, "--imitar", str(o.partidas),
                            "--blocos", "10", "--turnos", "20"])
    t = treinar.imitador(a)                 # o LoRA novo ainda é zero: "default" é o modelo de fábrica
    tok, m, todas = t.processing_class, t.model.eval(), list(partidas(t, a))
    nomes = {"fábrica": "default"}
    for p in o.adaptadores:
        nome, pasta = p.split("=", 1)
        m.load_adapter(pasta, adapter_name=nome)
        nomes[nome] = nome
    prim = {r: tok(r, add_special_tokens=False).input_ids[0] for r in ("A", "B", "sim", "não")}
    out = []
    for nome, adaptador in nomes.items():
        inicio, soma = time.time(), defaultdict(lambda: [0, 0, 0.0])
        m.set_adapter(adaptador)
        for x, ids, onde, ditas in todas:
            with torch.no_grad():
                z = m(input_ids=ids, logits_to_keep=torch.tensor(onde) - 1).logits[0].float().softmax(-1)
            for p, (assunto, certa) in zip(z, ditas):
                if assunto in FORA:
                    continue
                disse, s = tok.decode([int(p.argmax())]), soma[assunto, certa]
                s[0], s[1], s[2] = s[0] + (disse == certa), s[1] + 1, s[2] + float(p[prim[certa]])
                out.append(dict(modelo=nome, semente=x["semente"], cenario=x["cenario"], assunto=assunto, certa=certa,
                                disse=disse, p=round(float(p[prim[certa]]), 4)))
        print(f"{nome}: " + "; ".join(f"{q} {r}: {c} de {n}, p média {s / n:.2f}" for (q, r), (c, n, s)
                                      in sorted(soma.items())), f"({time.time() - inicio:.0f} s)", flush=True)
    with open(o.saida, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main()
