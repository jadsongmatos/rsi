#!/usr/bin/env python3
"""Gera rl-env/rlenv/catalogo.jsonl: os pedidos reais que viram tokens no simulador (§10.1).

Uso, da raiz, com as quatro fontes já baixadas (endereços e versões em rl-env/licencas/README.md):
  python3 -I scripts/gerar_catalogo.py --growing PASTA --refresh PASTA --gamecraft PASTA --deskcraft PASTA

Só entram tarefas feitas com programas livres. Ficam de fora o que pede Chrome, VS Code ou os arquivos proprietários do
RollerCoaster Tycoon 2 (OpenRCT2) e, do DeskCraft, as tarefas de sistema, de planilha e de vários programas. De cada uma
vai só o começo do pedido, sem nenhum arquivo de entrada.
"""
import argparse
import json
import os
import tomllib
from pathlib import Path

CORTE = 160
TEXTO, MULTIMIDIA, JOGOS = "documentos e código", "multimídia", "jogos"
REFRESH = {"Friction", "Filmcraft", "Effectcraft", "Shotcut", "Inkscape", "Blender"}
DESKCRAFT = {"writ": (TEXTO, "LibreOffice Writer"), "gimp": (MULTIMIDIA, "GIMP"), "inkscape": (MULTIMIDIA, "Inkscape"),
             "kdenlive": (MULTIMIDIA, "Kdenlive"), "audacity": (MULTIMIDIA, "Audacity"),
             "blender": (MULTIMIDIA, "Blender")}


def linhas(caminho):
    with open(caminho, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


def growing(pasta):
    programa = {"latex_project": "LaTeX", "code_repository": "Python"}
    for t in linhas(pasta / "workspace_tasks.jsonl"):
        yield t["task_id"], TEXTO, programa[t["workspace_type"]], t["title"]


def refresh(pasta):
    for t in linhas(pasta / "tasks.jsonl"):
        if set(t["app"].split(" + ")) <= REFRESH:
            yield t["task_id"], MULTIMIDIA, t["app"], t["description"]


def gamecraft(pasta):
    """O nome do jogo e a descrição: há jogos diferentes com a mesma descrição."""
    for d in sorted((pasta / "tasks").iterdir()):
        if d.is_dir() and d.name != "example":
            nome = (d / "instruction.md").read_text(encoding="utf-8").splitlines()[0].lstrip("# ")
            tarefa = tomllib.loads((d / "task.toml").read_text(encoding="utf-8"))["task"]
            yield d.name, JOGOS, "Godot", f"{nome}: {tarefa['description']}"


def deskcraft(pasta):
    """O pedido é a instrução ou, nas tarefas em conversa, a primeira mensagem do cliente."""
    raiz = pasta / "evaluation_examples" / "examples_per_task"
    for app, (familia, programa) in DESKCRAFT.items():
        for d in sorted((raiz / app).iterdir()):
            t = json.loads((d / "task.json").read_text(encoding="utf-8"))
            pedido = t.get("instruction") or t["phases"][0]["instruction"]
            yield f"{app}/{d.name.rstrip('.')}", familia, programa, pedido


def cortar(texto):
    texto = " ".join(texto.split())
    if len(texto) <= CORTE:
        return texto
    inicio = texto[:CORTE - 1]
    return (inicio.rsplit(" ", 1)[0] if " " in inicio[CORTE // 2:] else inicio) + "…"


def main():
    ap = argparse.ArgumentParser(description="Gera o catálogo de tarefas reais do simulador.")
    fontes = {"growing": ("growing-bench", growing), "refresh": ("refresh-gui", refresh),
              "gamecraft": ("gamecraft-bench", gamecraft), "deskcraft": ("deskcraft", deskcraft)}
    for nome in fontes:
        ap.add_argument(f"--{nome}", type=Path, required=True, metavar="PASTA")
    a = vars(ap.parse_args())
    saida = Path(__file__).resolve().parent.parent / "rl-env" / "rlenv" / "catalogo.jsonl"
    n = {}
    with open(f"{saida}.novo", "w", encoding="utf-8") as fh:
        for nome, (fonte, ler) in fontes.items():
            for tarefa, familia, programa, texto in ler(a[nome]):
                fh.write(json.dumps(dict(id=f"{fonte}/{tarefa}", family=familia, tool=programa, text=cortar(texto)),
                                    ensure_ascii=False) + "\n")
                n[fonte, familia] = n.get((fonte, familia), 0) + 1
    os.replace(f"{saida}.novo", saida)
    print(sum(n.values()), "tarefas:", ", ".join(f"{f} em {c}: {k}" for (f, c), k in n.items()))


if __name__ == "__main__":
    main()
