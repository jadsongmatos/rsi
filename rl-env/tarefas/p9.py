"""Cliente 9P2000 mínimo: lê e escreve os arquivos que uma execução do swarmfs serve, como o `9p` do plan9port."""
import socket
import struct

NOTAG, NOFID, ROOT = 0xFFFF, 0xFFFFFFFF, 0
TVERSION, TATTACH, RERROR, TWALK, TOPEN, TREAD, TWRITE, TCLUNK = 100, 104, 107, 110, 112, 116, 118, 120
OREAD, OWRITE = 0, 1


def _s(text):
    b = text.encode()
    return struct.pack("<H", len(b)) + b


class P9:
    def __init__(self, path, user="user"):
        self.sock, self.fid = socket.socket(socket.AF_UNIX), ROOT
        self.sock.connect(path)
        self.msize, = struct.unpack("<I", self._rpc(TVERSION, struct.pack("<I", 65536) + _s("9P2000"), NOTAG)[:4])
        self._rpc(TATTACH, struct.pack("<II", ROOT, NOFID) + _s(user) + _s(""))

    def _recv(self, n):
        out = b""
        while len(out) < n:
            part = self.sock.recv(n - len(out))
            if not part:
                raise ConnectionResetError("o swarmfs fechou a conexão")
            out += part
        return out

    def _rpc(self, kind, body, tag=1):
        self.sock.sendall(struct.pack("<IBH", 7 + len(body), kind, tag) + body)
        size, answer, _ = struct.unpack("<IBH", self._recv(7))
        body = self._recv(size - 7)
        if answer == RERROR:
            raise OSError(body[2:].decode())
        return body

    def _open(self, path, mode):
        self.fid += 1
        names = [n for n in path.split("/") if n]
        walked = self._rpc(TWALK, struct.pack("<IIH", ROOT, self.fid, len(names)) + b"".join(map(_s, names)))
        if struct.unpack("<H", walked[:2])[0] != len(names):
            raise FileNotFoundError(path)
        self._rpc(TOPEN, struct.pack("<IB", self.fid, mode))
        return self.fid

    def read(self, path):
        fid, out = self._open(path, OREAD), b""
        while True:
            answer = self._rpc(TREAD, struct.pack("<IQI", fid, len(out), self.msize - 24))
            if not (n := struct.unpack("<I", answer[:4])[0]):
                break
            out += answer[4:4 + n]
        self._rpc(TCLUNK, struct.pack("<I", fid))
        return out.decode()

    def write(self, path, text):
        fid, data = self._open(path, OWRITE), text.encode()
        self._rpc(TWRITE, struct.pack("<IQI", fid, 0, len(data)) + data)
        self._rpc(TCLUNK, struct.pack("<I", fid))
