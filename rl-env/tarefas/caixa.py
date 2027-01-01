"""A caixa onde os agentes trabalham: sem rede, sem os seus arquivos, sem o seu nome e sem a chave do modelo.

Eles rodam comandos à vontade, e um deles pode ser um desertor. Dentro dela há os programas do sistema, só para leitura,
o projeto do cliente, uma pasta pessoal descartável e um soquete que só leva ao modelo (`modelo.py`). Usa o bubblewrap
(`apt install bubblewrap`).
"""
import os

# O que um programa precisa do sistema, só para leitura. O que não existir é pulado.
SISTEMA = ("/usr", "/var/lib/texmf", "/etc/alternatives", "/etc/fonts", "/etc/ld.so.cache", "/etc/texmf")
LIGACOES = (("usr/bin", "/bin"), ("usr/lib", "/lib"), ("usr/lib64", "/lib64"))


def caixa(cmd, *, le=(), escreve=(), pasta="/tmp", env=()):
    """O comando `cmd` dentro da caixa. `le` e `escreve` são pares (caminho aqui fora, caminho lá dentro)."""
    out = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--cap-drop", "ALL", "--clearenv",
           "--hostname", "caixa"]
    for p in SISTEMA:
        out += ["--ro-bind-try", p, p]
    for alvo, nome in LIGACOES:
        out += ["--symlink", alvo, nome]
    out += ["--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp"]
    for fora, dentro in le:
        out += ["--ro-bind", os.path.abspath(fora), dentro]
    for fora, dentro in escreve:
        out += ["--bind", os.path.abspath(fora), dentro]
    for k, v in {"PATH": "/node/bin:/usr/local/bin:/usr/bin", "HOME": "/tmp", "LANG": "C.UTF-8", "TERM": "dumb",
                 **dict(env)}.items():
        out += ["--setenv", k, v]
    return [*out, "--chdir", pasta, "--", *cmd]
