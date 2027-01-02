"""O que o Qwen 3.5 2B aprende com os pares?

Treina com alguns, pelo DPOTrainer, e mede em outros, de episódios que não viu, o que ele prefere e o que ele escreve. É
preciso olhar as duas coisas: o DPO só compara os dois lados do par, e um modelo pode preferir sempre a resposta certa e
já não saber escrever nenhuma.

Uso, de dentro de rl-env/, com as bibliotecas do lora/requirements.txt (P é ../traces/v2.15/prova):
  python3 P/qwen.py SAIDA --treino 0                  # o modelo de fábrica
  python3 P/qwen.py SAIDA --perdas sigmoid            # só o DPO
  python3 P/qwen.py SAIDA --perdas sigmoid sft        # o DPO e a imitação da resposta preferida
  python3 P/qwen.py --ler P/fabrica.jsonl P/dpo.jsonl P/dpo-e-imitacao.jsonl    # a tabela; não pede biblioteca

Em CPU, com quatro núcleos, o treino levou 17 minutos, e cada medida, de 7 a 12.
"""
import argparse
import copy
import json
import random
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[2] / "rl-env"))
from lora.pares import diz, le, num  # noqa: E402
from sem_ler import fixa  # noqa: E402

CURTO = 4200                        # caracteres do `prompt`, em JSON: em CPU, os longos demoram demais
LIMITE = 72                         # tokens do que ele escreve: a resposta certa mais longa destes pares tem 56
CHAMADA = re.compile(r"<tool_call>\n<function=responder>\n<parameter=ref>\n(\d+)\n</parameter>\n<parameter=resposta>\n"
                     r"([^\n]+)\n</parameter>\n</function>\n</tool_call>")
T0 = time.time()


def avisa(*x):
    print(f"[{time.time() - T0:7.1f} s]", *x, flush=True)


def escolhe(ds, quantos, semente):
    """Pares curtos e medidos, o mesmo tanto de cada decisão de cada papel até acabar, para nenhuma tomar a conta."""
    por = defaultdict(list)
    for i, x in enumerate(ds):
        if x["futuros"] and len(json.dumps(x["prompt"], ensure_ascii=False)) < CURTO:
            por[x["papel"], x["decisao"]].append(i)
    r = random.Random(semente)
    filas, fica = [r.sample(v, len(v)) for _, v in sorted(por.items())], []
    while len(fica) < quantos and any(filas):
        for fila in filas:
            if fila and len(fica) < quantos:
                fica.append(fila.pop())
    return ds.select(fica)


def prefere(modelo, x):
    """A log-probabilidade da resposta preferida menos a da rejeitada. O que veio antes só é lido uma vez."""
    import torch
    lido = modelo(input_ids=torch.tensor([x["prompt_ids"]]), use_cache=True, logits_to_keep=1)
    notas = []
    for lado in ("chosen_ids", "rejected_ids"):
        r = torch.tensor([x[lado]])
        seg = modelo(input_ids=r, past_key_values=copy.deepcopy(lido.past_key_values), use_cache=True).logits
        lp = torch.cat([lido.logits[:, -1:], seg[:, :-1]], 1).float().log_softmax(-1)
        notas.append(lp.gather(-1, r[..., None]).sum().item())
    return round(notas[0] - notas[1], 3)


def escreve(modelo, tok, x, ref):
    """A resposta que ele dá, sempre com o token mais provável. Se não fechar a chamada, o texto como saiu."""
    import torch
    ids, fim = torch.tensor([x["prompt_ids"]]), tok.convert_tokens_to_ids(["</tool_call>", "<|im_end|>"])
    saiu = modelo.generate(input_ids=ids, max_new_tokens=LIMITE, do_sample=False, eos_token_id=fim, pad_token_id=fim[1])
    texto = tok.decode(saiu[0, ids.shape[1]:])
    chamada = CHAMADA.fullmatch(texto.strip())
    return chamada[2] if chamada and int(chamada[1]) == ref else f"fora do formato: {texto}"


def prova(a):
    import torch
    from datasets import load_dataset
    from trl import DPOConfig, DPOTrainer

    from lora.treinar import argumentos, carregar
    pares = load_dataset("json", data_dir=str(AQUI.parent / "dpo"),
                         data_files={"treino": "treino.jsonl.gz", "validacao": "validacao.jsonl.gz"})
    va = escolhe(pares["validacao"], a.validacao, 1)
    cfg = DPOConfig(a.saida, max_length=None, bf16=True, use_cpu=not torch.cuda.is_available(), num_train_epochs=1,
                    per_device_train_batch_size=1, gradient_accumulation_steps=2, learning_rate=a.taxa,
                    loss_type=a.perdas, lr_scheduler_type="constant", logging_steps=1, save_strategy="no",
                    report_to="none")
    de = (["--modelo", a.modelo] if a.modelo else []) + (["--de", a.de] if a.de else [])
    treino = DPOTrainer(**carregar(argumentos(["--saida", a.saida, *de])), args=cfg, eval_dataset=va,
                        train_dataset=escolhe(pares["treino"], a.treino, 0) if a.treino else va)
    avisa(f"{a.treino} pares de treino, {len(va)} de validação, perdas {a.perdas}, taxa {a.taxa}")
    if a.treino:
        treino.train()
        treino.save_model()
        avisa("a perda em cada passo:", [round(x["loss"], 3) for x in treino.state.log_history if "loss" in x])
    treino.model.eval()
    Path(a.saida).mkdir(parents=True, exist_ok=True)
    with open(Path(a.saida) / "notas.jsonl", "w", encoding="utf-8") as fh, torch.no_grad(), \
            torch.autocast(treino.model.device.type, torch.bfloat16):
        for y, x in zip(va, treino.eval_dataset):
            ref = y["chosen"][0]["tool_calls"][0]["function"]["arguments"]["ref"]
            fh.write(json.dumps(dict(trace=y["trace"], papel=y["papel"], decisao=y["decisao"], certa=diz(y["chosen"]),
                                     rejeitada=diz(y["rejected"]), prefere=prefere(treino.model, x),
                                     escreveu=escreve(treino.model, treino.processing_class, x, ref)),
                                ensure_ascii=False) + "\n")
            fh.flush()
    avisa("medido")


def tabela(arquivos):
    """Cada arquivo é uma coluna. `Sem ler` é a resposta fixa de cada decisão, tirada dos pares de treino."""
    colunas = {Path(f).stem: [json.loads(x) for x in open(f, encoding="utf-8")] for f in arquivos}
    treino, validacao = (le(AQUI.parent / "dpo" / f"{f}.jsonl.gz") for f in ("treino", "validacao"))
    sem, pares = fixa(treino), next(iter(colunas.values()))
    assert all([x["trace"] for x in c] == [x["trace"] for x in pares] for c in colunas.values()), "pares diferentes"
    todos = {(p["trace"], diz(p["chosen"])): " ".join(re.findall(r"^par=(\d+)", p["prompt"][-1]["content"], re.M))
             for p in validacao if p["decisao"] == "pares"}         # quem responde `todos` diz o mesmo que esta lista

    def como(x):
        y = todos.get((x["trace"], x["certa"])) if x["escreveu"] == "todos" else x["escreveu"]
        return "certa" if y == x["certa"] else "rejeitada" if y == x["rejeitada"] else \
            "fora" if x["escreveu"].startswith("fora do formato") else "outra"
    print("| | Sem ler |" + "".join(f" {c} |" for c in colunas) + "\n| :-- | --: |" + " --: |" * len(colunas))
    for grupo, e in (("", lambda x: True), (" ao julgar", lambda x: x["decisao"] in ("mediar", "arbitrar"))):
        ps = [x for x in pares if e(x)]
        sabe = sum(sem(x["papel"], x["decisao"], x["certa"], x["rejeitada"]) for x in ps)
        print(f"| Prefere a certa{grupo}, de {len(ps)} | {num(sabe, 'g')} |"
              + "".join(f" {sum(x['prefere'] > 0 for x in c if e(x))} |" for c in colunas.values()))
        quais = [Counter(como(x) for x in c if e(x)) for c in colunas.values()]
        for k, nome in dict(certa="Escreve a certa", rejeitada="Escreve a rejeitada", outra="Escreve outra resposta",
                            fora="Não fecha a chamada direito").items():
            print(f"| {nome}{grupo} | |" + "".join(f" {q[k]} |" for q in quais))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("saida", nargs="?", help="onde guardar a LoRA e as notas")
    ap.add_argument("--modelo", help="outro modelo, ou uma pasta com ele")
    ap.add_argument("--de", help="parte desta LoRA")
    ap.add_argument("--treino", type=int, default=24)
    ap.add_argument("--validacao", type=int, default=36)
    ap.add_argument("--taxa", type=float, default=1e-4)
    ap.add_argument("--perdas", nargs="+", default=["sigmoid", "sft"], help="as do DPOConfig do TRL, somadas")
    ap.add_argument("--ler", nargs="+", help="só mostra a tabela destes arquivos de notas")
    a = ap.parse_args()
    tabela(a.ler) if a.ler else prova(a)


if __name__ == "__main__":
    main()
