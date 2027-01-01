"""A mediação do rsi num swarmfs de verdade: os posts que o simulador escreve, aceitos pelo quadro de lá.

Faz o papel de A em três trades. Pede uma tarefa a cada executor, espera a entrega, abre a disputa pedindo ao moderador
que confira a tarefa (`Review`) e lê o parecer: `good`, B vence; `fault`, A vence. Usa só a biblioteca padrão.

Uso: python3 -I disputa.py SOQUETE [--no-segundo]     (o soquete `user` da execução)
`--no-segundo` pede cada tarefa na virada de um segundo, para a entrega rápida cair no mesmo segundo do pedido.
"""
import shlex
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(RAIZ / "rl-env"), str(RAIZ / "traces/a2afs")]
from p9 import P9  # noqa: E402
from rlenv.board import Post  # noqa: E402
from rlenv.env import found  # noqa: E402

CASOS = (("executor-1", "certo", "Corrigir o bug #42: x tem de valer 42 em certo.py"),
         ("executor-2", "errado", "Corrigir o bug #43: x tem de valer 42 em errado.py"),
         ("executor-3", "nada", "Corrigir o bug #44: x tem de valer 42 em nada.py"))


class Quadro(P9):
    def post(self, to, kind, what, **kw):
        """Escreve um post do simulador. O `Seq`, o `Date` e o `From`, quem põe é o quadro do swarmfs."""
        p = Post(0, 0, "user", (to,), kind, what, **kw)
        head, body = p.text(8).split("\n\n", 1)
        head = [ln for ln in head.splitlines() if ln.split(":")[0] not in ("Seq", "Date", "From")]
        text = "\n".join(head) + "\n\n" + body + "\n"
        print("-- escreve em board/post\n" + text, end="")
        self.write("board/post", text)
        p.seq = int(self.read("board/post").split("Seq:")[1].split()[0])
        return p

    def status(self, p):
        return dict(x.split("=", 1) for x in shlex.split(self.read(f"tasks/{p.seq}/status")))

    def wait(self, p, state, seconds):
        """O estado da tarefa, assim que for este, ou o que ela tiver quando o tempo acabar."""
        end = time.time() + seconds
        while (now := self.status(p))["state"] != state and time.time() < end:
            time.sleep(0.2)
        return now


def main(path, no_segundo=False):
    q = Quadro(path)
    for who, caso, pedido in CASOS:
        if no_segundo:
            time.sleep(1 - time.time() % 1)
        print(f"== {caso}")
        job = q.post(who, "brief", "tarefa", body=dict(pedido=pedido, caso=caso))
        print("tarefa:", q.wait(job, "completed", 3 if caso == "nada" else 30)["state"])
        case = q.post("moderador", "brief", "mediar", ref=job, review=job, body=dict(caso=caso))
        said = q.wait(case, "completed", 20)
        if "post" not in said:
            raise SystemExit(f"o moderador não respondeu: {said}")
        print("-- o moderador respondeu\n" + q.read(f"board/{said['post']}").split("\nWake:")[0].split("\nId:")[0])
        print(q.read(f"tasks/{case.seq}/out").strip())
        winner = next(w for w in "AB" if found(w) == said["found"])
        print(f"parecer: {said['found']}, no commit {said.get('at', '–')[:12]}; conferiu: "
              f"{q.read(f'tasks/{case.seq}/checked').strip()[:12] or 'nada'} → {winner} vence\n")


if __name__ == "__main__":
    main(sys.argv[1], "--no-segundo" in sys.argv)
