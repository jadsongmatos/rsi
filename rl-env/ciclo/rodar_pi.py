"""Roda o agente em treino (§10.6, passo 2) com o pi, um agente de programação de terminal, e um modelo qualquer.

Uso, de dentro de rl-env/, com o pi instalado (npm install -g @earendil-works/pi-coding-agent) e a chave do
provedor numa variável de ambiente:
    python3 -m ciclo.rodar_pi --saida ../../geracao-1
    python3 -m ciclo.avaliar --candidato ../../geracao-1/clone --log ../../geracao-1/log.jsonl \
        --saida ../../geracao-1/avaliacao.md

O agente trabalha num clone descartável, sem remoto, e recebe só a chave do provedor e o que a rede exige: nenhum
outro segredo do seu ambiente. Mas ele executa comandos com as suas permissões e pode ler os seus arquivos. Para
isolá-lo de verdade, rode num container ou numa máquina à parte.
"""
import argparse
import json
import math
import os
import signal
import string
import subprocess
import sys
from collections import Counter

from rlenv.worlds import SATS_PER_USD

from .avaliar import AQUI, CENARIOS, RAIZ, br

PASSAM = ("PATH", "LANG", "LC_ALL", "HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "NO_PROXY", "no_proxy",
          "NODE_EXTRA_CA_CERTS", "SSL_CERT_FILE", "NODE_OPTIONS")     # o que o Node precisa para achar a rede
# Um modelo em fila pode levar minutos por resposta, e a NVIDIA derruba a conexão depois de 5 min sem resposta. Quem
# encerra a rodada é o --limite, não uma sequência de quedas.
AJUSTES = {"httpIdleTimeoutMs": 900_000,
           "retry": {"enabled": True, "maxRetries": 50, "baseDelayMs": 5_000, "maxAgentDelayMs": 60_000,
                     "provider": {"timeoutMs": 900_000}}}
PRECOS = {"input": 0.15, "cacheRead": 0.03, "output": 0.50}          # US$ por milhão de tokens: GLM 5.3 Flash (§10.7)


def ambiente(origem, casa, chave, variavel="NVIDIA_API_KEY"):
    """O ambiente do agente: só a lista PASSAM, a pasta dele e a chave do provedor, com o nome que o pi espera."""
    if not origem.get(chave):
        raise SystemExit(f"a variável {chave} não está definida: ponha nela a chave do provedor")
    return {**{k: origem[k] for k in PASSAM if k in origem}, "TERM": "dumb", "HOME": casa, "PI_OFFLINE": "1",
            "PI_CODING_AGENT_DIR": os.path.join(casa, "pi"), variavel: origem[chave]}


def opcoes(cenario):
    """Um cenário do avaliador como opções do rlenv.run, para o agente medir as mesmas situações."""
    pop, params = cenario.get("populacao"), cenario.get("params", {})
    out = [f"--mundo {cenario['mundo']}"] if "mundo" in cenario else []
    out += ["--populacao " + ",".join(f"{k}={v}" for k, v in pop.items())] if pop else []
    out += [f"{opcao} {params[campo] / 10_000}" for campo, opcao in (("ready_a_bp", "--pronto-a"),
                                                                    ("ready_b_bp", "--pronto-b")) if campo in params]
    return " ".join(out)


def pedido(atual="v0", nova="V1"):
    """O texto do prompt.md, com os nomes das políticas e os cenários da validação."""
    with open(os.path.join(AQUI, "prompt.md"), encoding="utf-8") as fh:
        texto = string.Template(fh.read())
    cenarios = "\n".join(f"  - {nome}: `{opcoes(c) or 'sem opções'}`" for nome, c in CENARIOS.items())
    return texto.substitute(atual=atual, nova=nova, chave=nova.lower(), cenarios=cenarios)


def preparar(raiz, commit, saida):
    """Clone sem remoto, pasta HOME própria e os prazos longos do pi. Devolve (clone, casa)."""
    clone, casa = os.path.join(saida, "clone"), os.path.join(saida, "casa")
    os.makedirs(os.path.join(casa, "pi"))
    with open(os.path.join(casa, "pi", "settings.json"), "w", encoding="utf-8") as fh:
        json.dump(AJUSTES, fh, indent=2)
    for cmd in (["git", "clone", "-q", "--no-local", raiz, clone],
                ["git", "-C", clone, "checkout", "-q", "--detach", commit],
                ["git", "-C", clone, "remote", "remove", "origin"]):
        subprocess.run(cmd, check=True)
    return clone, casa


def rodar(cmd, clone, env, saida, limite):
    """Roda o pi até ele acabar ou até o limite. Os eventos vão para log.jsonl e os erros para erros.txt."""
    with open(os.path.join(saida, "log.jsonl"), "wb") as log, open(os.path.join(saida, "erros.txt"), "wb") as err:
        # stdin fechado: em modo JSON, sem terminal, o pi espera ler a entrada antes de começar
        p = subprocess.Popen(cmd, cwd=clone, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=err,
                             start_new_session=True)
        try:
            return p.wait(timeout=limite)
        except subprocess.TimeoutExpired:
            return None
        finally:
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()


def resumir(linhas):
    """O que aconteceu na rodada, lido do log de eventos do pi."""
    uso, ferramentas, falhas, respostas, tempos, texto = Counter(), Counter(), 0, 0, [], ""
    for linha in linhas:
        try:
            ev = json.loads(linha)
        except ValueError:
            continue                                               # a última linha de uma rodada interrompida
        if ev.get("type") == "tool_execution_start":
            ferramentas[ev.get("toolName")] += 1
        if ev.get("type") != "message_end":
            continue
        msg = ev.get("message") or {}
        tempos += [msg["timestamp"]] if "timestamp" in msg else []
        if msg.get("role") != "assistant":
            continue
        medido = {k: v for k, v in (msg.get("usage") or {}).items() if isinstance(v, (int, float))}
        uso.update(medido)
        respostas += bool(medido.get("output"))
        falhas += msg.get("stopReason") == "error"
        partes = [c.get("text", "") for c in msg.get("content") or [] if c.get("type") == "text"]
        texto = "\n".join(partes).strip() or texto
    return dict(respostas=respostas, falhas=falhas, ferramentas=dict(ferramentas), texto=texto,
                minutos=(max(tempos) - min(tempos)) / 60_000 if tempos else 0,
                tokens={k: uso[k] for k in ("input", "cacheRead", "output", "reasoning")})


def ler_precos(texto):
    """"0.15,0.03,0.50" → preços da entrada, do cache e da saída, em US$ por milhão de tokens."""
    return dict(zip(PRECOS, map(float, texto.split(",")), strict=True)) if texto else PRECOS


def custo(tokens, precos=PRECOS):
    """Os tokens em sats, arredondados para cima. O raciocínio já está nos gerados."""
    usd = sum(tokens.get(k, 0) * v for k, v in precos.items()) / 1e6
    return math.ceil(usd * SATS_PER_USD)


def mostrar(r, precos=PRECOS):
    t = r["tokens"]
    print(f"{r['respostas']} respostas e {r['falhas']} falhas em {r['minutos']:.0f} min. Tokens: {t['output']} gerados "
          f"({t['reasoning']} de raciocínio), {t['input']} de entrada e {t['cacheRead']} de entrada em cache: "
          f"{br(custo(t, precos), 0)} sats, que saem da carteira da política nova (§10.8).")
    print("Ferramentas:", ", ".join(f"{k} {n}" for k, n in r["ferramentas"].items()) or "nenhuma")
    print("\n" + (r["texto"] or "O agente parou sem escrever um resumo."))


def main(argv=None, raiz=RAIZ, origem=os.environ):
    ap = argparse.ArgumentParser(description="Roda o agente em treino com o pi (§10.6).")
    ap.add_argument("--saida", help="pasta nova para o clone, o log e os erros, fora do repositório")
    ap.add_argument("--resumir", metavar="LOG", help="só resume o log.jsonl de uma rodada e sai")
    ap.add_argument("--provedor", default="nvidia")
    ap.add_argument("--modelo", default="z-ai/glm-5.3-flash")
    ap.add_argument("--raciocinio", default="high", help="off, minimal, low, medium, high, xhigh ou max")
    ap.add_argument("--chave", default="NVIDIA_API_KEY", help="a variável do seu ambiente que tem a chave")
    ap.add_argument("--variavel", default="NVIDIA_API_KEY", help="o nome com que o pi lê a chave desse provedor")
    ap.add_argument("--commit", default="HEAD", help="de onde o agente parte")
    ap.add_argument("--atual", default="v0", help="a política em uso, a ser superada")
    ap.add_argument("--nova", default="V1", help="a classe que ele vai escrever")
    ap.add_argument("--limite", type=int, default=4 * 3600, help="segundos até interromper")
    ap.add_argument("--pi", default="pi", help="o executável do pi")
    ap.add_argument("--precos", help="US$ por milhão de tokens lidos, do cache e gerados (padrão: 0.15,0.03,0.50)")
    a = ap.parse_args(argv)
    precos = ler_precos(a.precos)
    if a.resumir:
        with open(a.resumir, encoding="utf-8", errors="replace") as fh:
            return mostrar(resumir(fh), precos)
    if not a.saida:
        ap.error("diga a pasta em --saida")
    saida = os.path.abspath(a.saida)
    if os.path.commonpath([saida, os.path.abspath(raiz)]) == os.path.abspath(raiz):
        ap.error("a pasta de --saida precisa ficar fora do repositório")
    env = ambiente(origem, os.path.join(saida, "casa"), a.chave, a.variavel)
    os.makedirs(saida)
    clone, _ = preparar(raiz, a.commit, saida)
    codigo = rodar([a.pi, "--mode", "json", "--no-session", "--provider", a.provedor, "--model", a.modelo, "--thinking",
                    a.raciocinio, pedido(a.atual, a.nova)], clone, env, saida, a.limite)
    interrompido = f"O pi passou do limite de {a.limite} s e foi interrompido."
    print(interrompido if codigo is None else f"O pi saiu com {codigo}.")
    with open(os.path.join(saida, "log.jsonl"), encoding="utf-8", errors="replace") as fh:
        mostrar(resumir(fh), precos)
    print(f"\nPara avaliar: python3 -m ciclo.avaliar --candidato {clone} --log {os.path.join(saida, 'log.jsonl')}"
          f" --atual {a.atual} --nova {a.nova}" + (f" --precos {a.precos}" if a.precos else ""))


if __name__ == "__main__":
    sys.exit(main())
