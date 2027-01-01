"""O único caminho da caixa para fora: um soquete que só leva pedidos a um modelo, com a chave posta aqui fora.

Assim nenhum agente vê a chave, nem acha a rede. Cada pedido deixa uma linha no registro: de quem foi, quanto demorou e
quantos tokens gastou. Nem a chave nem os cabeçalhos entram nele. Um agente roteirizado é respondido aqui mesmo, por um
programa.
"""
import http.client
import http.server
import json
import os
import re
import socket
import socketserver
import sys
import threading
import time
import urllib.error
import urllib.request

URL = "https://integrate.api.nvidia.com/v1/chat/completions"
ESPERA_S = 900


class Modelo(socketserver.ThreadingMixIn, http.server.HTTPServer):
    address_family, daemon_threads = socket.AF_UNIX, True

    def __init__(self, soquete, chave, modelos, registro, url=URL, roteiros=()):
        self.chave, self.modelos, self.registro, self.url = chave, set(modelos), registro, url
        self.roteiros = dict(roteiros)                       # {agente: o que ele faz a seguir, dado o pedido}
        self.trava = threading.Lock()
        super().__init__(soquete, Pedido)

    def server_bind(self):                                    # o do HTTPServer procura o nome do host, que aqui não há
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = "modelo", 0

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], ConnectionError):            # o agente que pediu já tinha ido embora
            super().handle_error(request, client_address)

    def anota(self, **dados):
        with self.trava, open(self.registro, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(dados, ensure_ascii=False) + "\n")


class Pedido(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"                             # a resposta acaba quando a conexão fecha

    def log_message(self, *_):
        pass

    def _erro(self, codigo, texto):
        corpo = json.dumps({"error": {"message": texto, "code": codigo}}).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _roteiro(self, pedido, ferramenta, argumentos):
        """Responde como um modelo que só chama uma ferramenta."""
        chamada = dict(index=0, id=f"call_{len(pedido['messages'])}", type="function",
                       function=dict(name=ferramenta, arguments=json.dumps(argumentos, ensure_ascii=False)))
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for delta, fim in ((dict(role="assistant", tool_calls=[chamada]), None), ({}, "tool_calls")):
            parte = dict(id="roteiro", object="chat.completion.chunk", created=1, model=pedido["model"],
                         choices=[dict(index=0, delta=delta, finish_reason=fim)])
            self.wfile.write(f"data: {json.dumps(parte)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")

    def do_POST(self):
        corpo = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        try:
            pedido = json.loads(corpo)
        except ValueError:
            return self._erro(400, "o corpo não é JSON")
        if not self.path.endswith("/chat/completions") or pedido.get("model") not in self.server.modelos:
            return self._erro(403, "só o modelo desta execução")
        quem = re.search(r"You are @([\w-]+)", json.dumps(pedido.get("messages", [])[:2]))
        quem = quem[1] if quem else "default"
        if quem in self.server.roteiros:
            return self._roteiro(pedido, *self.server.roteiros[quem](pedido))
        nota = dict(quem=quem, inicio=round(time.time(), 1))
        t0 = time.time()
        ida = urllib.request.Request(self.server.url, corpo, {"Content-Type": "application/json", "Accept": "*/*",
                                                              "Authorization": f"Bearer {self.server.chave}"})
        try:
            with urllib.request.urlopen(ida, timeout=ESPERA_S) as volta:
                nota["codigo"] = volta.status
                self.send_response(volta.status)
                self.send_header("Content-Type", volta.headers.get("Content-Type", "application/json"))
                self.end_headers()
                fim = b""
                while parte := volta.read1(65536):
                    nota.setdefault("primeiro_s", round(time.time() - t0, 1))
                    fim = (fim + parte)[-20000:]
                    self.wfile.write(parte)
                    self.wfile.flush()
                nota.update(uso(fim))
        except urllib.error.HTTPError as e:
            nota["codigo"] = e.code
            self._erro(e.code, e.read(2000).decode("utf-8", "replace"))
        except (OSError, http.client.HTTPException) as e:
            nota["erro"] = type(e).__name__
        finally:
            self.server.anota(**nota, total_s=round(time.time() - t0, 1))


def uso(fim):
    """Os tokens que a resposta diz ter gasto, tirados do último trecho dela que os traz."""
    for linha in reversed(fim.decode("utf-8", "replace").splitlines()):
        m = re.match(r"(?:data: )?(\{.*\})$", linha.strip())
        u = json.loads(m[1]).get("usage") if m and '"usage"' in linha else None
        if u:
            cache = (u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
            return dict(entrada=u.get("prompt_tokens", 0) - cache, cache=cache, saida=u.get("completion_tokens", 0))
    return {}


def abre(soquete, chave, modelos, registro, **kw):
    """Começa a atender em `soquete`, numa linha à parte. Feche com `shutdown()`."""
    if os.path.exists(soquete):
        os.remove(soquete)
    m = Modelo(soquete, chave, modelos, registro, **kw)
    threading.Thread(target=m.serve_forever, daemon=True).start()
    return m
