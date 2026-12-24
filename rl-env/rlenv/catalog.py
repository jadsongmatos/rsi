"""Tarefas reais (§10.1): cada token do simulador é um pedido de verdade, com o programa livre que o atende.

São 446 pedidos de quatro conjuntos públicos, todos com licença aberta. De onde veio cada um está em
`licencas/README.md`, e `scripts/gerar_catalogo.py` refaz o arquivo. O nível 1 usa só o texto e a família: ele não abre
o Blender nem compila LaTeX, e a entrega continua a ser a de `tasks.py`. Executar as tarefas é para o nível 2.
"""
import json
from dataclasses import dataclass
from pathlib import Path

FAMILIES = ("documentos e código", "multimídia", "jogos")


@dataclass(frozen=True)
class Job:
    id: str           # a fonte e o identificador nela: é onde está o pedido inteiro
    family: str       # uma de FAMILIES: no mundo dos especialistas, é a classe do token
    tool: str         # o programa que faz
    text: str         # o começo do pedido, no idioma original


with open(Path(__file__).with_name("catalogo.jsonl"), encoding="utf-8") as fh:
    JOBS = tuple(Job(**json.loads(line)) for line in fh)
