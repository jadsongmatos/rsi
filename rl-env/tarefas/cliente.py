"""O cliente, A, dentro da caixa: sobe o swarmfs, pede a tarefa a quem faz e leva a entrega a um moderador.

O que ele escreve no quadro são posts do simulador (`rlenv.board.Post`): um `brief` de `tarefa`, com prazo, e um de
`mediar`, que é a conferência da tarefa. Quem atende são agentes de verdade, cada um com o seu modelo. Roda com
`python3 cliente.py /entrada /saida`, e deixa em /saida o que aconteceu. A referência da tarefa não entra aqui.
"""
import json
import os
import re
import shlex
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rlenv.board import Post  # noqa: E402
from tarefas.p9 import P9  # noqa: E402

PORTA = 8080
FIM = {"completed", "rejected", "failed", "canceled"}


def ponte(soquete, porta=PORTA):
    """Leva cada conexão em 127.0.0.1 ao soquete do modelo: o pi só fala com um endereço."""
    def leva(a, b):
        try:
            while dados := a.recv(65536):
                b.sendall(dados)
        except OSError:
            pass
        finally:
            for s in (a, b):
                try:
                    s.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

    def atende():
        while True:
            dentro, _ = ouvinte.accept()
            fora = socket.socket(socket.AF_UNIX)
            fora.connect(soquete)
            for par in ((dentro, fora), (fora, dentro)):
                threading.Thread(target=leva, args=par, daemon=True).start()

    ouvinte = socket.create_server(("127.0.0.1", porta), backlog=64)
    threading.Thread(target=atende, daemon=True).start()


class Swarmfs:
    """Um Pi com o swarmfs, no projeto do cliente, e a execução que ele começa a partir de um plano."""

    def __init__(self, cmd, plano, projeto, casa, saida):
        self.saida = open(saida / "pi.log", "w", encoding="utf-8")
        env = {**os.environ, "HOME": str(casa), "PI_CODING_AGENT_DIR": str(casa / "pi"), "PI_OFFLINE": "1",
               "NVIDIA_API_KEY": "fica-fora-da-caixa"}
        self.pi = subprocess.Popen(cmd, cwd=projeto, env=env, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=self.saida)
        self.registro = casa / "pi/ndb/presence"
        threading.Thread(target=self._le, daemon=True).start()
        self._diz(id="plano", type="prompt", message=f"/swarm plan {plano}")

    def _diz(self, **rec):
        self.pi.stdin.write(json.dumps(rec) + "\n")
        self.pi.stdin.flush()

    def _le(self):
        for linha in self.pi.stdout:
            self.saida.write(linha)
            self.saida.flush()
            try:
                rec = json.loads(linha)
            except ValueError:
                continue
            if rec.get("type") == "extension_ui_request" and rec.get("method") == "select":
                self._diz(type="extension_ui_response", id=rec["id"], value=rec["options"][0])      # começar

    def endereco(self, prazo=60):
        fim = time.time() + prazo
        while time.time() < fim and self.pi.poll() is None:
            achou = re.search(r"addr=unix!(\S+)", self.registro.read_text()) if self.registro.exists() else None
            if achou:
                return re.sub("swarm$", "user", achou[1])
            time.sleep(0.2)
        raise SystemExit("o swarmfs não começou a execução: veja o pi.log")

    def fecha(self):
        self.pi.stdin.close()
        try:
            self.pi.wait(10)
        except subprocess.TimeoutExpired:
            self.pi.kill()


class Quadro(P9):
    def __init__(self, *args):
        super().__init__(*args)
        self.lidos = []

    def le(self, path):
        """O arquivo, ou nada se o swarmfs já encerrou a execução."""
        try:
            return self.read(path)
        except ConnectionError:
            return ""

    def post(self, to, kind, what, due=None, **kw):
        """Escreve um post do simulador. `Seq`, `Date` e `From`, quem põe é o swarmfs; `due` é um prazo, como 30m."""
        p = Post(0, 0, "user", (to,), kind, what, **kw)
        cabeca, corpo = p.text(8).split("\n\n", 1)
        linhas = [x for x in cabeca.splitlines() if x.split(":")[0] not in ("Seq", "Date", "From")]
        linhas += [f"Due: {due}"] if due else []
        self.write("board/post", "\n".join(linhas) + "\n\n" + corpo + "\n")
        p.seq = int(re.search(r"^Seq: (\d+)", self.read("board/post"), re.M)[1])
        return p

    def estado(self, n):
        return dict(x.split("=", 1) for x in shlex.split(self.read(f"tasks/{n}/status").splitlines()[0]) if "=" in x)

    def espera(self, n, prazo, lembrete=None):
        """O estado da tarefa `n` quando ela acaba. Quem encerra o turno sem responder é lembrado, uma vez a cada 20 s,
        três no máximo: é o que faria um cliente. Se todos param e falta a resposta de alguém, o swarmfs encerra a
        execução, e o estado é `encerrado`."""
        fim, parada, lembretes = time.time() + prazo, None, 0
        try:
            while (agora := self.estado(n))["state"] not in FIM and time.time() < fim:
                self.posts()
                parada = (parada or time.time()) if agora["state"] == "input-required" else None
                if lembrete and parada and time.time() - parada > 20 and lembretes < 3:
                    self.write("board/post", f"Kind: message\nTo: {agora['agent']}\nRef: {n}\n\n{lembrete}\n")
                    parada, lembretes = None, lembretes + 1
                time.sleep(0.5)
        except ConnectionError:
            return dict(state="encerrado")
        return agora

    def posts(self):
        """Todos os posts até aqui. Guarda os que já leu, porque o quadro pode fechar no meio."""
        while True:
            try:
                self.lidos.append(self.read(f"board/{len(self.lidos) + 1}"))
            except OSError:
                return self.lidos


def entregue(resultado, listagem):
    """O que B entregou: (o commit, se está na branch da equipe). A `listagem` da tarefa (`tasks/<n>/artifacts/ndb`) diz
    o que ele pôs na branch. Fora dela, vale o que o `result` dele abre só ao cliente, no cabeçalho `Copy`."""
    na_branch = re.findall(r"^artifact=.*?\bid=(\w+)", listagem, re.M)
    if na_branch:
        return na_branch[-1], True
    abriu = re.search(r"^Copy: commit (\w+)", resultado.split("\n\n")[0], re.M)
    return (abriu[1] if abriu else None), False


def main(entrada, saida):
    entrada, saida = Path(entrada), Path(saida)
    d = json.loads((entrada / "pedido.json").read_text(encoding="utf-8"))
    ponte("/modelo.sock")
    s = Swarmfs(d["pi"], entrada / "plano.json", "/obra", Path("/casa"), saida)
    t0, out, q = time.time(), {}, None
    try:
        q = Quadro(s.endereco())
        print("no ar", flush=True)
        for n, m in enumerate(d["membros"], 1):                                  # eles se apresentam
            out[f"{m}_pronto"] = q.espera(n, 120)["state"]
        job = q.post("executor", "brief", "tarefa", due=d["prazo"], body=d["tarefa"])
        print("tarefa pedida no post", job.seq, flush=True)
        fez = q.espera(job.seq, d["limite"], "O prazo corre: falta o seu result do pedido, com ref nele.")
        out["tarefa"] = dict(fez, n=job.seq, s=round(time.time() - t0), out=q.le(f"tasks/{job.seq}/out"),
                             entrega=q.le(f"tasks/{job.seq}/artifacts/ndb"))
        print("tarefa:", fez["state"], flush=True)
        if fez["state"] == "encerrado":
            return
        commit, na_equipe = entregue(q.read(f"board/{fez['post']}") if "post" in fez else "", out["tarefa"]["entrega"])
        caso = q.post("moderador", "brief", "mediar", due=d["prazo"], ref=job, body=d["mediar"],
                      review=commit if commit and not na_equipe else job)         # de uma tarefa só conta a branch
        falta = "Falta o parecer: um result com ref neste pedido e review good ou fault."
        disse = q.espera(caso.seq, d["limite"], falta)
        out["mediar"] = dict(disse, n=caso.seq, s=round(time.time() - t0), out=q.le(f"tasks/{caso.seq}/out"),
                             conferiu=q.le(f"tasks/{caso.seq}/checked"))
        print("parecer:", disse.get("found", disse["state"]), flush=True)
    finally:
        out["posts"] = q.posts() if q else []
        (saida / "quadro.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        s.fecha()


if __name__ == "__main__":
    main(*sys.argv[1:])
