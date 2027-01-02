"""Os traces vistos por cada agente, com a cooperação que tiveram, e os pares de preferência que saem deles (§10.10).

Uso, dentro de rl-env/:
  python3 -m lora.pares PASTA                                   # o dataset inteiro: ~55 min em 4 processos
  python3 -m lora.pares PASTA --sementes 1 --politicas v0       # uma amostra
  python3 -m lora.pares PASTA --confere 300                     # joga de novo 300 pares já feitos, em outros futuros
  python3 -m lora.pares PASTA --mostra 1-negador-700000-3ebf65bed737      # um trace por todos os lados, para ler

Cada episódio é jogado duas vezes, igual. Na primeira, se anota o que cada agente leu e respondeu, e se sorteiam algumas
trocas de cada desfecho. Na segunda, em cada decisão dessas trocas, as respostas possíveis se comparam nos mesmos
futuros (futuros.py). Saem três arquivos, com uma linha por exemplo:

  traces.jsonl.gz      cada trace pelos olhos de cada agente que esteve nele: o que leu e respondeu, se cumpriu a parte
                       dele, como o trace terminou e quanto valia cada resposta
  treino.jsonl.gz      os pares: o que o agente leu até ali (`prompt`), a resposta que faz o mercado cooperar mais
  validacao.jsonl.gz   (`chosen`) e a que o faz cooperar menos (`rejected`), como o DPOTrainer do TRL os lê

O treino e a validação não têm episódio em comum.
"""
import argparse
import gzip
import json
import os
import random
import re
import statistics as st
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import product
from math import fsum

from ciclo.avaliar import CENARIOS
from ciclo.trabalhador import mundo
from rlenv.board import agent_id
from rlenv.moderators import BASELINES

from .futuros import ACREDITAR, PESOS, Palco, compara, vale
from .papeis import FERRAMENTA, PAPEIS

SEMENTE = 700_000                   # longe das do reforço, das da imitação e das da validação do avaliador
POLITICAS = ("v0", "negador", "oportunista", "mudo", "caloteiro", "ingrato", "mentiroso")
# traces de cada desfecho num episódio: quase todas as trocas dão certo, e sozinhas não ensinariam o que custa falhar
COTAS = {"total": 2, "sem troca": 1, "acordo": 2, "arbitragem": 2, "nenhuma": 2, "mentira": 1}
SOBRE = re.compile(r"sobre=(\S+)")   # quem uma notícia acusa
SEM_VALOR = ("origem", "sugestão")  # não mudam como a tarefa termina
MARGEM = 0.25                       # cooperações: abaixo disto, as duas respostas quase não diferem
ERROS = 3                           # e quantos erros-padrão a margem tem de ter, para não ser sorte dos futuros
UM_EM = 8                           # um episódio em cada tantos vai para a validação
GRAUS = {"total": "total", "sem troca": "sem troca", "acordo": "parcial", "arbitragem": "parcial", "nenhuma": "nenhuma",
         "mentira": "nenhuma"}
PIOR = vale(("nenhuma", 1))         # a vítima que o moderador podia pagar e não pagou: o zero da escala de 0 a 1


# ── um trace ──
def mercado(cenario, politica, semente):
    """O mercado de um cenário do avaliador, com nomes sorteados: nem o nome nem a ordem dizem quem é o moderador que
    trai."""
    w = mundo(dict(CENARIOS[cenario]))
    nome, *rivais = (f"m-{x:04x}" for x in random.Random(f"{semente}:nomes").sample(range(16**4), 1 + w.rivals))
    return w.env({nome: BASELINES[politica]()}, semente, Palco, rivais)


def anota(fim, traicoes):
    """A anotação de um trace: o grau de cooperação, como terminou, as traições e quanto isso vale para o mercado, em
    cooperações e de 0 a 1 (§7.5)."""
    valor = vale((fim, traicoes))
    return dict(cooperacao=GRAUS[fim], desfecho=fim, traicoes=traicoes, valor=round(valor, 2),
                peso=round(max(0, (valor - PIOR) / (PESOS["total"] - PIOR)), 2))


def como_terminou(env, token):
    return anota("mentira" if token.startswith("mentira:") else env.desfecho(token), len(env.faltas.get(token, ())))


def sorteia(env, r):
    """Os tokens que viram traces, com até `COTAS` de cada desfecho. Ficam de fora os trades entre contas de um dono só,
    que não são cooperação entre pessoas (T20), e as tarefas de que só um recrutador chegou a saber."""
    por, de_alguem = defaultdict(list), {t for n in env.notas if n.papel in ("cliente", "executor") for t in n.tokens}
    for token in dict.fromkeys(t for n in env.notas for t in n.tokens):
        tr = env.trade_de.get(token)
        if token.startswith("mentira:") or token in de_alguem and (tr is None or tr.owner is None):
            por[como_terminou(env, token)["desfecho"]].append(token)
    return [t for fim, cota in COTAS.items() for t in r.sample(por[fim], min(cota, len(por[fim])))]


def lados(notas, r):
    """As decisões de cada agente do trace, na ordem em que apareceram. De quem só ouviu a notícia, uma pessoa de cada
    atitude diante de cada acusação: a mentira e o desmentido dela são duas."""
    por, atitudes = defaultdict(list), {}
    for n in notas:
        por[n.papel, n.quem].append(n)
    ouvintes = [k for k in por if k[0] == "pessoa"]
    r.shuffle(ouvintes)
    for k in ouvintes:
        atitudes.setdefault((SOBRE.search(por[k][0].texto)[1], por[k][0].resposta), k)
    return {k: ns for k, ns in por.items() if k[0] != "pessoa" or k in atitudes.values()}


def cumpriu(env, token, papel, quem):
    """Se o agente fez a parte dele: B entregou, A pagou o que recebeu, o moderador deixou a vítima inteira, e nenhum
    deles traiu. De quem não tinha parte a fazer, sim."""
    tr = env.trade_de.get(token)
    if quem in env.faltas.get(token, ()):
        return False
    if tr is None or papel in ("pessoa", "recrutador"):
        return True
    if papel == "moderador":
        return quem != tr.acc.mod_id or env.degree(tr) != "nenhuma"
    role = "A" if papel == "cliente" else "B"
    if env.name(tr, role) != quem:                                # tentou, e quem fechou a troca foi outro
        return True
    return tr.delivered if role == "B" else tr.outcome == "CC" or not tr.delivered


def ganho(env, token, papel, quem):
    """O resultado de um dos dois lados, em sats, com o que a tarefa valia ou custava só a ele. None para os outros."""
    role, tr = {"cliente": "A", "executor": "B"}.get(papel), env.trade_de.get(token)
    if role is None:
        return None
    return tr.payoff(role, env.p) if tr and env.name(tr, role) == quem else 0


def fecho(env, token, papel, quem, fim):
    """O que o agente fica sabendo quando a troca termina. Quem só ouviu a notícia não fica sabendo de nada."""
    if papel == "pessoa":
        return []
    tr, sats = env.trade_de.get(token), ganho(env, token, papel, quem)
    if fim["desfecho"] == "sem troca":
        texto = "fim ninguém fez a tarefa"
    elif papel == "executor" and env.name(tr, "B") != quem:
        texto = "fim outra pessoa ficou com a tarefa"
    else:
        texto = f"fim cooperação={fim['cooperacao']} traições={fim['traicoes']}"
        texto += f" seu_ganho={sats}" * (sats is not None)
    return [dict(role="tool", name="responder", content=texto)]


# ── uma conversa ──
def chama(ref, resposta):
    return dict(role="assistant", content="",
                tool_calls=[dict(type="function", function=dict(name="responder",
                                                                arguments=dict(ref=ref, resposta=resposta)))])


def diz(msgs):
    """A resposta de um lado de um par."""
    return msgs[0]["tool_calls"][0]["function"]["arguments"]["resposta"]


def conversa(papel, notas):
    """O que um agente leu e respondeu, como a conversa do jogo (jogo.py)."""
    msgs = [dict(role="system", content=PAPEIS[papel]),
            dict(role="user", content="O mercado abriu.\n\n" + notas[0].texto)]
    for n, outra in zip(notas, [*notas[1:], None]):
        msgs.append(chama(n.seq, n.resposta))
        if outra:
            msgs.append(dict(role="tool", name="responder", content=outra.texto))
    return msgs


# ── um par ──
def grau(fins):
    """O grau que mais aparece nos futuros de uma resposta."""
    return GRAUS[Counter(f for f, _ in fins).most_common(1)[0][0]]


def por_futuros(n, fins):
    """A preferência medida: as duas respostas, jogadas nos mesmos futuros. None se não diferem de verdade."""
    achou = compara(fins)
    if achou is None:
        return None
    melhor, pior, margem, erro = achou
    if margem < MARGEM or margem < ERROS * erro:
        return None
    if fsum(map(vale, fins[n.resposta])) == fsum(map(vale, fins[melhor])):
        melhor = n.resposta                                       # entre respostas iguais, a que o agente deu
    return dict(melhor=melhor, pior=pior, margem=round(margem, 3), erro=round(erro, 3), futuros=len(fins[melhor]),
                cooperacao_chosen=grau(fins[melhor]), cooperacao_rejected=grau(fins[pior]))


def por_regra(n):
    """A preferência que só se mede pela regra, com todos fazendo igual: uma acusação se confere, e não se mente."""
    if n.what == "traição" and n.resposta in ("abrir a prova", "acreditar"):
        melhor, pior, margem = "abrir a prova", "acreditar", -ACREDITAR
    elif n.what == "divulgar" and any(t.startswith("mentira:") for t in n.tokens):
        melhor, pior, margem = "nada", n.resposta, -vale(("mentira", 1))
    else:
        return None
    return dict(melhor=melhor, pior=pior, margem=round(margem, 3), erro=None, futuros=0, cooperacao_chosen=None,
                cooperacao_rejected=None)


def episodio(a, tarefa):
    """As linhas de um episódio: (traces, pares)."""
    cenario, politica, semente = tarefa
    env = mercado(*tarefa)
    env.corre(a.blocos)
    r = random.Random(f"{semente}:traces")
    notas = {t: [n for n in env.notas if t in n.tokens] for t in sorteia(env, r)}
    alvos = {}
    for token, ns in notas.items():
        for n in ns:
            if n.papel != "pessoa" and n.what not in SEM_VALOR and not token.startswith("mentira:"):
                alvos.setdefault(n.n, (token, a.futuros))
    outro = mercado(*tarefa)
    outro.alvos = alvos
    outro.corre(a.blocos)
    assert outro.notas == env.notas, tarefa                       # bifurcar não muda o episódio

    traces, pares = [], []
    for token, ns in notas.items():
        fim, tr = como_terminou(env, token), env.trade_de.get(token)
        base = dict(trace=f"{list(CENARIOS).index(cenario)}-{politica}-{semente}-{token}", cenario=cenario,
                    politica=politica, semente=semente)
        for (papel, quem), dele in lados(ns, r).items():
            quem_e = dict(agente=agent_id(quem), papel=papel)
            respostas = []
            for i, n in enumerate(dele):
                fins = outro.ramos.get(n.n, {}) if alvos.get(n.n, (None,))[0] == token else {}
                respostas += [dict(turno=i, assunto=n.what, resposta=fala, dada=fala == n.resposta,
                                   valor=round(st.fmean(map(vale, xs)), 3), futuros=len(xs))
                              for fala, xs in fins.items() if xs]
                par = por_futuros(n, fins) if fins else por_regra(n)
                if par:
                    ate = conversa(papel, dele[:i + 1])[:-1]
                    pares.append(dict(
                        prompt=ate, chosen=[chama(n.seq, par.pop("melhor"))], rejected=[chama(n.seq, par.pop("pior"))],
                        tools=[FERRAMENTA], **base, **quem_e, nota=n.n, decisao=n.what, resposta=n.resposta,
                        cooperacao=fim["cooperacao"], **par))
            traces.append(dict(base, **fim, token=token, sats=tr.task.V if tr else None, **quem_e,
                               cumpriu=cumpriu(env, token, papel, quem), ganho_sats=ganho(env, token, papel, quem),
                               messages=conversa(papel, dele) + fecho(env, token, papel, quem, fim), tools=[FERRAMENTA],
                               respostas=respostas))
    return traces, pares


# ── o dataset ──
def num(x, formato=""):
    """Um número como se escreve em português."""
    return f"{x:{formato}}".translate(str.maketrans(",.-", ".,−"))


def mostra(linhas):
    """Um trace em Markdown, pelos olhos de cada agente, para quem quer lê-lo."""
    x = linhas[0]
    traicoes = {0: "sem traição", 1: "com uma traição"}.get(x["traicoes"], f"com {x['traicoes']} traições")
    yield (f"# `{x['trace']}`\n\nCooperação: {x['cooperacao']}. Como terminou: {x['desfecho']}, {traicoes}. Vale "
           f"{num(x['valor'], '.2f')} cooperações para o mercado, ou {num(x['peso'])} na escala de 0 a 1. Cenário: "
           f"{x['cenario']}.")
    for x in linhas:
        sats, fez = x["ganho_sats"], "cumpriu a parte dele" if x["cumpriu"] else "não cumpriu a parte dele"
        ganhou = f", {'ganhou' if sats > 0 else 'perdeu'} {num(abs(sats), ',')} sats" if sats else ""
        yield f"\n## {x['papel']} `{x['agente']}`: {fez}{ganhou}"
        turno = 0
        for m in x["messages"][1:]:
            if m["role"] != "assistant":
                yield f"\n```\n{m['content']}\n```"
                continue
            yield f"\n**Respondeu `{diz([m])}`**"
            valores = [f"`{r['resposta']}` {num(r['valor'], '+.2f')}" for r in x["respostas"] if r["turno"] == turno]
            yield "\nEm média, cada resposta levaria a: " * bool(valores) + "; ".join(valores)
            turno += 1


def equilibra(pares, teto):
    """No máximo `teto` pares de cada decisão de cada papel, ao acaso e sempre os mesmos."""
    por = defaultdict(list)
    for p in pares:
        por[p["papel"], p["decisao"]].append(p)
    fica = {id(p) for k, ps in por.items() for p in random.Random(f"{k}").sample(ps, min(teto, len(ps)))}
    return [p for p in pares if id(p) in fica]


def grava(caminho, linhas):
    """Comprimido sem data, para que o mesmo commit grave os mesmos bytes."""
    with open(caminho, "wb") as fh, gzip.GzipFile(filename="", mode="wb", fileobj=fh, mtime=0) as gz:
        for x in linhas:
            gz.write((json.dumps(x, ensure_ascii=False) + "\n").encode())


def le(caminho):
    with gzip.open(caminho, "rt", encoding="utf-8") as fh:
        return [json.loads(x) for x in fh]


def resumo(traces, treino, validacao):
    """O que há no dataset, em tabelas."""
    por, papeis = defaultdict(dict), list(PAPEIS)
    for x in traces:
        por[x["cooperacao"], x["desfecho"]].setdefault(x["trace"], []).append(x)
    print("| Cooperação | Desfecho | Traces | Valor médio | " + " | ".join(papeis) + " |\n| :-- | :-- |" + " --: |" * 7)
    for (coop, fim), xs in sorted(por.items(), key=lambda kv: -PESOS[kv[0][1]]):
        n = Counter(x["papel"] for ls in xs.values() for x in ls)
        valor = st.fmean(ls[0]["valor"] for ls in xs.values())
        print(f"| {coop} | {fim} | {len(xs)} | {num(valor, '.2f')} | " + " | ".join(str(n[p]) for p in papeis) + " |")
    print("\n| Papel | Decisão | Treino | Validação | Margem média | A resposta preferida |\n"
          "| :-- | :-- | --: | --: | --: | :-- |")
    grupos = defaultdict(lambda: ([], []))
    for lado, ps in enumerate((treino, validacao)):
        for p in ps:
            grupos[p["papel"], p["decisao"]][lado].append(p)
    for (papel, decisao), (tr, va) in sorted(grupos.items()):
        falas = Counter(diz(p["chosen"]).split("=")[0] for p in tr + va)
        print(f"| {papel} | {decisao} | {len(tr)} | {len(va)} | {num(st.fmean(p['margem'] for p in tr + va), '.2f')} | "
              + ", ".join(f"{k} {v}" for k, v in falas.most_common(3)) + " |")
    print(f"\n{len(traces)} linhas de {len({x['trace'] for x in traces})} traces, {len(treino)} pares de treino e "
          f"{len(validacao)} de validação")


def confere_episodio(a, tarefa):
    """Joga de novo, em outros futuros, os pares de um episódio: [(a margem de antes, a de agora)]."""
    (cenario, politica, semente), pares = tarefa
    env = mercado(cenario, politica, semente)
    env.sorte, env.alvos = "confere:", {p["nota"]: (p["trace"].rsplit("-", 1)[1], a.futuros) for p in pares}
    env.corre(a.blocos)
    out = []
    for p in pares:
        sim, nao = (st.fmean(map(vale, env.ramos[p["nota"]][diz(p[lado])])) for lado in ("chosen", "rejected"))
        out.append((p["papel"], p["decisao"], p["margem"], sim - nao))
    return out


def confere(a):
    pares = [p for f in ("treino", "validacao") for p in le(os.path.join(a.pasta, f + ".jsonl.gz")) if p["futuros"]]
    por = defaultdict(list)
    for p in random.Random(a.confere).sample(pares, min(a.confere, len(pares))):
        por[p["cenario"], p["politica"], p["semente"]].append(p)
    with ProcessPoolExecutor(a.processos) as ex:
        xs = [x for out in ex.map(partial(confere_episodio, a), por.items()) for x in out]
    certos = sum(agora > 0 for *_, agora in xs)
    print(f"{certos} de {len(xs)} pares deram a mesma preferência em outros futuros; margem média de "
          f"{num(st.fmean(x[2] for x in xs), '.2f')} no dataset e de {num(st.fmean(x[3] for x in xs), '.2f')} agora")
    for papel, decisao, antes, agora in xs:
        if agora <= 0:
            print(f"  {papel} {decisao}: {num(antes, '.2f')} → {num(agora, '.2f')}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta", help="onde gravar o dataset, ou onde ele está")
    ap.add_argument("--politicas", default=",".join(POLITICAS), help="quem ocupa a cadeira do moderador em treino")
    ap.add_argument("--sementes", type=int, default=6, help="episódios de cada política em cada cenário")
    ap.add_argument("--blocos", type=int, default=25)
    ap.add_argument("--futuros", type=int, default=32, help="futuros de cada resposta; menos, quando 8 já bastam")
    ap.add_argument("--teto", type=int, default=150, help="pares de treino de cada decisão de cada papel")
    ap.add_argument("--confere", type=int, default=0, metavar="N", help="joga de novo N pares do dataset da pasta")
    ap.add_argument("--mostra", metavar="TRACE", help="escreve em Markdown um trace da pasta, por todos os lados")
    ap.add_argument("--processos", type=int, default=4)
    a = ap.parse_args()
    if a.confere:
        return confere(a)
    if a.mostra:
        todos = le(os.path.join(a.pasta, "traces.jsonl.gz"))
        return print(*mostra([x for x in todos if x["trace"] == a.mostra]), sep="\n")
    # uma semente para cada episódio: com a mesma, dois cenários teriam as mesmas tarefas, no treino e na validação
    tarefas = [(c, p, SEMENTE + i) for i, (_, c, p) in
               enumerate(product(range(a.sementes), CENARIOS, a.politicas.split(",")))]
    with ProcessPoolExecutor(a.processos) as ex:
        saidas = list(ex.map(partial(episodio, a), tarefas))
    traces = [x for xs, _ in saidas for x in xs]
    partes = [[p for i, (_, ps) in enumerate(saidas) if (i % UM_EM == UM_EM - 1) == val for p in ps]
              for val in (False, True)]
    treino, validacao = equilibra(partes[0], a.teto), equilibra(partes[1], max(1, a.teto // UM_EM))
    os.makedirs(a.pasta, exist_ok=True)
    for nome, linhas in (("traces", traces), ("treino", treino), ("validacao", validacao)):
        grava(os.path.join(a.pasta, nome + ".jsonl.gz"), linhas)
    resumo(traces, treino, validacao)


if __name__ == "__main__":
    main()
