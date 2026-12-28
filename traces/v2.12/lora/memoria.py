"""Quanta memória o treino pede além do modelo: ler várias partidas de uma vez, e um passo com uma partida só.

    python3 traces/v2.12/lora/memoria.py ADAPTADOR le        lê N partidas de L tokens, como antes de cada resposta
    python3 traces/v2.12/lora/memoria.py ADAPTADOR treina    um passo com a partida curta e um com a inteira

Em CPU, e contada pela memória do processo: a base é o modelo com as bibliotecas. Numa placa a conta é outra, mas o
tamanho dos tensores é o mesmo. Pede rl-env/lora/requirements.txt e o psutil.
"""
import gc
import os
import sys
import tempfile
import threading
import time

import psutil
import torch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../rl-env"))
from lora import treinar  # noqa: E402

GB, EU = 2**30, psutil.Process()
ESPECIALISTAS = "especialistas (cada dono conhece 2 dos 4 moderadores)"


def medir(titulo, tokens, faz):
    gc.collect()
    base, pico, fim = EU.memory_info().rss, [0], threading.Event()

    def olha():
        while not fim.wait(.01):
            pico[0] = max(pico[0], EU.memory_info().rss)
    vigia = threading.Thread(target=olha)
    vigia.start()
    inicio = time.time()
    guardado = faz()
    segundos = time.time() - inicio
    fim.set()
    vigia.join()
    del guardado
    n = tokens() if callable(tokens) else tokens
    pediu = (pico[0] - base) / GB
    print(f"{titulo}: {n:.0f} tokens, {segundos:.0f} s, base {base / GB:.2f} GB, pico +{pediu:.2f} GB "
          f"({1000 * pediu / n:.3f} GB por mil tokens)", flush=True)


def aquecer(modelo):
    """Traz os pesos do disco para a memória: senão a leitura deles entraria na conta."""
    with torch.no_grad():
        for p in modelo.parameters():
            p.float().sum()


def le(adaptador):
    modelo = treinar.carregar(treinar.argumentos(["--saida", "x", "--de", adaptador]))["model"].eval()
    aquecer(modelo)
    for n, tamanho in ((1, 512), (1, 2048), (2, 2048), (4, 1024), (1, 4096)):
        ids = torch.randint(1000, 100_000, (n, tamanho))
        with torch.no_grad():
            medir(f"lê {n} de {tamanho}", ids.numel(), lambda: modelo(
                input_ids=ids, attention_mask=torch.ones_like(ids), use_cache=True, logits_to_keep=1))


def treina(adaptador):
    for decisoes in (12, 48):
        with tempfile.TemporaryDirectory() as d:
            a = treinar.argumentos(["--saida", d, "--de", adaptador, "--imitar", "1", "--turnos", str(decisoes),
                                    "--cenarios", ESPECIALISTAS])
            t = treinar.imitador(a, d)
            aquecer(t.model)
            medir(f"um passo, {decisoes} decisões",
                  lambda: next(x["num_tokens"] for x in t.state.log_history if "num_tokens" in x), t.train)


if __name__ == "__main__":
    dict(le=le, treina=treina)[sys.argv[2]](sys.argv[1])
