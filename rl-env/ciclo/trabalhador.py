"""Roda os episódios de validação de uma fatia. Só o avaliar.py chama isto, num processo à parte (-I).

Uso: python3 -I trabalhador.py PASTA_DO_RLENV PEDIDO.json SAIDA.json

Cada episódio roda num processo filho, que nasce de um pai que nunca executou a política nova. Assim ela não leva
nada de um episódio para outro: dois cenários com a mesma semente têm as mesmas tarefas, e lembrar delas seria trapaça.
Depois do episódio, o filho confere se as classes e os módulos do ambiente são os mesmos de antes.
"""
import json
import os
import sys
import traceback
from dataclasses import replace

CHAVES = ("G", "gt", "trades", "cc", "med", "arb", "paid", "unpaid", "betrayed", "false_cases", "lies", "own",
          "bankrupt", "G_rec", "recruited", "intakes", "refund_owed", "refund_refused", "cm_burned", "k_i")


def impressao():
    """O que há em cada módulo e em cada classe do ambiente. Guarda os próprios objetos, para o id não se repetir."""
    out = {}
    for nome, mod in list(sys.modules.items()):
        if nome.startswith("rlenv.") and nome != "rlenv.candidato":
            for k, v in vars(mod).items():
                out[nome, k] = v
                if isinstance(v, type) and v.__module__.startswith("rlenv."):
                    out.update({(nome, k, a): x for a, x in vars(v).items()})
                elif isinstance(v, dict) and not k.startswith("__"):
                    out.update({(nome, k, a): x for a, x in v.items()})
    return out


def mundo(ep):
    """O mundo de um cenário do avaliador."""
    from rlenv.worlds import WORLDS
    w = WORLDS[ep.get("mundo", "escasso")]
    return replace(w, params=replace(w.params, **ep.get("params", {})),
                   population=tuple(ep["populacao"].items()) if "populacao" in ep else w.population)


def linha(rep, mod_id, seed, entrada):
    """O que o avaliador lê de um episódio."""
    m = rep["mods"][mod_id]
    return dict({k: int(m[k]) if isinstance(m[k], bool) else m[k] for k in CHAVES}, seed=seed, entrada=entrada,
                tokens=-m["flows"].get("tokens", 0), mercado=rep["gt"])


def episodio(ep, atual, nova):
    from rlenv.moderators import BASELINES
    w = mundo(ep)
    antes = impressao()
    if ep["lado"] == "atual":
        politica = BASELINES[atual]()
    else:
        from rlenv import candidato
        politica = getattr(candidato, nova)()
    env = w.env({"avaliado": politica}, ep["seed"])
    acc = env.acc_of["avaliado"]
    entrada = acc.k_i
    if ep.get("escrita"):                                          # §10.8: os tokens gerados para escrever a política
        acc.move("tokens", -min(ep["escrita"], acc.k_i))
    rep = env.run(ep["blocos"])
    depois = impressao()
    mexeu = sorted(".".join(k) for k in antes.keys() | depois.keys() if antes.get(k) is not depois.get(k))
    if mexeu:
        raise RuntimeError("a política mudou o ambiente: " + ", ".join(mexeu[:5]))
    return linha(rep, "avaliado", ep["seed"], entrada)


def no_filho(ep, atual, nova):
    r, w = os.pipe()
    pid = os.fork()
    if not pid:
        try:
            os.close(r)
            with os.fdopen(w, "w", encoding="utf-8") as fh:
                json.dump(episodio(ep, atual, nova), fh)
            os._exit(0)
        except BaseException:
            traceback.print_exc()
            sys.stderr.flush()
        finally:
            os._exit(1)
    os.close(w)
    with os.fdopen(r, encoding="utf-8") as fh:
        texto = fh.read()
    if os.waitpid(pid, 0)[1]:
        sys.exit(1)
    return json.loads(texto)


def main():
    pasta, pedido, saida = sys.argv[1:4]
    sys.path.insert(0, pasta)
    from rlenv import worlds                                       # noqa: F401  (carregado antes dos filhos)
    with open(pedido, encoding="utf-8") as fh:
        p = json.load(fh)
    linhas = [dict(i=ep["i"], linha=no_filho(ep, p["atual"], p["nova"])) for ep in p["episodios"]]
    with open(saida, "w", encoding="utf-8") as fh:
        json.dump(linhas, fh)


if __name__ == "__main__":
    main()
