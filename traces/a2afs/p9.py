"""Cliente 9P2000 mínimo, só com a biblioteca padrão: lê e escreve os arquivos que uma execução do a2afs serve.

Uso: python3 -I p9.py SOQUETE     (o soquete `user` da execução; pede uma tarefa com prazo e espera a entrega)
"""
import socket
import struct
import sys
import time

NOTAG, NOFID, ROOT = 0xFFFF, 0xFFFFFFFF, 0
TVERSION, TATTACH, RERROR, TWALK, TOPEN, TREAD, TWRITE, TCLUNK = 100, 104, 107, 110, 112, 116, 118, 120
OREAD, OWRITE = 0, 1


def text(s):
    b = s.encode()
    return struct.pack("<H", len(b)) + b


class P9:
    def __init__(self, path, user="user"):
        self.sock, self.fid = socket.socket(socket.AF_UNIX), ROOT
        self.sock.connect(path)
        self.msize, = struct.unpack("<I", self.rpc(TVERSION, struct.pack("<I", 65536) + text("9P2000"), NOTAG)[:4])
        self.rpc(TATTACH, struct.pack("<II", ROOT, NOFID) + text(user) + text(""))

    def recv(self, n):
        out = b""
        while len(out) < n:
            part = self.sock.recv(n - len(out))
            if not part:
                raise EOFError("conexão fechada")
            out += part
        return out

    def rpc(self, kind, body, tag=1):
        self.sock.sendall(struct.pack("<IBH", 7 + len(body), kind, tag) + body)
        size, answer, _ = struct.unpack("<IBH", self.recv(7))
        body = self.recv(size - 7)
        if answer == RERROR:
            raise OSError(body[2:].decode())
        return body

    def open(self, path, mode):
        self.fid += 1
        names = [n for n in path.split("/") if n]
        walked = self.rpc(TWALK, struct.pack("<IIH", ROOT, self.fid, len(names)) + b"".join(map(text, names)))
        if struct.unpack("<H", walked[:2])[0] != len(names):
            raise FileNotFoundError(path)
        self.rpc(TOPEN, struct.pack("<IB", self.fid, mode))
        return self.fid

    def read(self, path):
        fid, out = self.open(path, OREAD), b""
        while True:
            answer = self.rpc(TREAD, struct.pack("<IQI", fid, len(out), self.msize - 24))
            if not (n := struct.unpack("<I", answer[:4])[0]):
                break
            out += answer[4:4 + n]
        self.rpc(TCLUNK, struct.pack("<I", fid))
        return out.decode()

    def write(self, path, s):
        fid, data = self.open(path, OWRITE), s.encode()
        self.rpc(TWRITE, struct.pack("<IQI", fid, 0, len(data)) + data)
        self.rpc(TCLUNK, struct.pack("<I", fid))


def main(path):
    p = P9(path)
    print("== tasks/ndb antes\n" + p.read("tasks/ndb"))
    p.write("board/post", "Kind: brief\nTo: worker-1\nDue: 45m\n\n"
                          "Corrigir o bug #42 do cliente X e entregar em conserto.py\n")
    answer = p.read("board/post")
    print("== board/post\n" + answer)
    task = "tasks/" + answer.split("Seq:")[1].split()[0]
    for _ in range(60):
        if "state=completed" in p.read(f"{task}/status"):
            break
        time.sleep(0.5)
    for name in ("status", "out", "artifacts/ndb", "json"):
        print(f"== {name}\n" + p.read(f"{task}/{name}"))


if __name__ == "__main__":
    main(sys.argv[1])
