"""Linha de comando do nível 1: compara moderadores de linha de base nas mesmas sementes.

Cada política é comparada com a primeira da lista pela diferença em cada semente (§10.6).
O padrão é o mundo escasso (worlds.py): só BTC, uma carteira por moderador, custos reais e rivais no mesmo
mercado. `--mundo especialistas` acrescenta classes de tarefa, rivais que só moderam uma e donos que só conhecem
parte dos moderadores, e é nele que encaminhar faz diferença. `--mundo farto` é o controle, com lastro e capital
de presente e a DAO da Bisq reembolsando.
As partes se encontram no livro P2P de tarefas não fungíveis (book.py); a tabela do livro mostra as
listagens, o que foi tomado pelo preço, as contrapropostas e o preço médio dos trades sobre S.

Exemplo: python3 -m rlenv.run --moderadores v0,negador,investidor --sementes 5
"""
import argparse
import math
import statistics
from dataclasses import asdict, replace
from pathlib import Path

from .moderators import BASELINES
from .params import BP, BTC, Params
from .trace import Trace
from .worlds import ESCASSO, WORLDS

FLOWS = ("taxa", "comissão", "veredito", "reembolso", "lastro", "operação", "tokens", "on-chain", "F_intake", "bônus",
         "C_M", "divulgação", "próprios")


def parse_pop(text):
    pop = []
    for item in text.split(","):
        name, _, w = item.partition("=")
        pop.append((name.strip(), float(w or 1)))
    return tuple(pop)


def run(mods, world, seeds, blocks, single, traces=None, first=0):
    """Devolve, por moderador, a lista de (linha dele, relatório) por semente, a partir da `first`. Com `traces`, grava
    ali um arquivo por episódio (trace.py).

    Em mercados separados, toda política ocupa a mesma cadeira: o gosto dos traders é sorteado por moderador, e
    um nome diferente mudaria a demanda junto com a política.
    """
    out = {m: [] for m in mods}
    for seed in range(first, first + seeds):
        for seats in ([{m: m for m in mods}] if single else [{m: "avaliado"} for m in mods]):
            env = world.env({seat: BASELINES[m]() for m, seat in seats.items()}, seed)
            trace = traces and Trace(env, mundo=world.name, semente=seed, blocos=blocks,
                                     politicas={seat: m for m, seat in seats.items()}, populacao=world.population,
                                     carteiras={acc.mod_id: acc.k_i for _, acc in env.mods}, params=asdict(env.p))
            rep = env.run(blocks)
            if trace:
                trace.save(Path(traces, f"{world.name}-{'+'.join(seats)}-s{seed}.jsonl.gz"), rep)
            for m, seat in seats.items():
                out[m].append((rep["mods"][seat], rep))
    return out


def fmt(xs):
    return f"{statistics.mean(xs):.1f} ± {statistics.pstdev(xs):.1f}" if len(xs) > 1 else f"{xs[0]:.1f}"


def paired(xs, ys):
    """Diferença média, semente a semente, e a metade do intervalo de 95 % (None com uma semente só)."""
    d = [x - y for x, y in zip(xs, ys)]
    return statistics.mean(d), 1.96 * statistics.stdev(d) / len(d) ** 0.5 if len(d) > 1 else None


def versus(xs, ys):
    mean, half = paired(xs, ys)
    return f"{mean:+.1f}" + (f" ± {half:.1f}" if half is not None else "")


def mbtc(xs):
    return f"{statistics.mean(xs) / (BTC / 1000):.2f}"


def failures(rows):
    """Quantas vezes parou sem dinheiro e, se parou, em que bloco (mediana)."""
    when = [r["failed_at"] for r in rows if r["bankrupt"]]
    return f"{len(when)} de {len(rows)}" + (f", bloco {statistics.median(when):g}" if when else "")


def entry(row):
    """A carteira com que ele entrou: a do fim, sem o que entrou e saiu no caminho."""
    return row["k_i"] - sum(row["flows"].values())


def by_wallet(rows, world):
    """G_i médio e paradas por faixa da carteira sorteada: o mínimo, até a mediana, até a média e acima."""
    cells, lo = [], -1
    for hi in (world.floor, world.median, world.capital, math.inf):
        rs, lo = [r for r in rows if lo < entry(r) <= hi], hi
        cells.append(f"{statistics.mean(r['G'] for r in rs):.1f} · parou {sum(r['bankrupt'] for r in rs)} de {len(rs)}"
                     if rs else "—")
    return cells


def table(cols, rows):
    print("\n| " + " | ".join(cols) + " |\n| :-- |" + " --: |" * (len(cols) - 1))
    for row in rows:
        print("| " + " | ".join(row) + " |")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Nível 1 do ambiente: moderadores de linha de base.")
    ap.add_argument("--mundo", choices=sorted(WORLDS), default=ESCASSO.name,
                    help="escasso (padrão): só BTC, custos e capital reais; especialistas: o escasso com classes de "
                    "tarefa, rivais de uma classe só e donos que conhecem parte do mercado; farto: o controle")
    ap.add_argument("--blocos", type=int, default=60)
    ap.add_argument("--sementes", type=int, default=5)
    ap.add_argument("--primeira-semente", type=int, default=0, help="de qual semente partir, para repetir ou gravar um "
                    "episódio só, com --sementes 1")
    ap.add_argument("--moderadores", default=",".join(BASELINES))
    ap.add_argument("--populacao", help="traders, como racional=0.5,provocador=0.5 (padrão: a do mundo)")
    ap.add_argument("--tarefas-por-bloco", type=float, help="tarefas novas por bloco no mercado inteiro")
    ap.add_argument("--capital", type=float, help="carteira de entrada igual para todos, em BTC (padrão no mundo "
                    "escasso: sorteada, com 80 %% dos BTC em 20 %% dos moderadores)")
    ap.add_argument("--rivais", type=int, help="moderadores v0 no mesmo mercado (padrão: os do mundo)")
    ap.add_argument("--mercado-unico", action="store_true",
                    help="os moderadores citados disputam o mesmo mercado, sem outros rivais")
    ap.add_argument("--com-dao", action="store_true", help="controle: a DAO da Bisq reembolsa em BSQ (tipo R), "
                    "95 %% das vezes e com 7,9 %% de custo")
    ap.add_argument("--sem-banda", action="store_true", help="controle R3: o Signer não exige a banda de R_τ")
    ap.add_argument("--sem-encaminhar", action="store_true", help="controle: ninguém encaminha tarefa a outro "
                    "moderador")
    ap.add_argument("--trabalhos-de-graca", type=int, default=Params.free_work, help="cooperações de graça que "
                    "recuperam a reputação, por traição (padrão: %(default)s)")
    ap.add_argument("--amigos", type=int, default=Params.friends, help="contatos que cada pessoa tem em média no "
                    "começo; quem é traído avisa todos os seus (padrão: %(default)s; 0 desliga o boca a boca)")
    ap.add_argument("--repasse", type=float, default=Params.relay_bp / BP, help="a que parte dos contatos quem ouve "
                    "repassa, um passo por bloco (padrão: %(default)s, 2 de cada 9; 0: só os contatos de quem foi "
                    "traído ficam sabendo)")
    ap.add_argument("--confere", type=float, default=Params.check_bp / BP, help="parte das pessoas que abre a prova "
                    "antes de acreditar numa acusação, e por isso não cai em mentira (padrão: %(default)s)")
    ap.add_argument("--amigos-nao-voltam", action="store_true", help="quem ouviu falar de uma traição não volta a "
                    "cooperar, nem depois de quitada com trabalho de graça")
    ap.add_argument("--sem-prova-de-identidade", action="store_true", help="o trabalho de graça entre traders do "
                    "próprio moderador também recupera a reputação")
    ap.add_argument("--traces", metavar="PASTA", help="grava ali um arquivo por episódio, com o log público, as "
                    "decisões e a carteira de cada moderador, para investigar depois")
    ap.add_argument("--pronto-a", type=float, default=1.0, help="fração de A com pedido ou oferta aberta")
    ap.add_argument("--pronto-b", type=float, default=1.0)
    ap.add_argument("--intake", type=float, default=0.5, help="fração dos lados prontos que pedem a um M")
    a = ap.parse_args(argv)
    mods, w = a.moderadores.split(","), WORLDS[a.mundo]
    if a.com_dao:
        w = replace(w, params=replace(w.params, dao=True, bsq_price_bp=9_210))
    w = replace(
        w, params=replace(w.params, band_enforced=not a.sem_banda, forwarding=not a.sem_encaminhar,
                          free_work=a.trabalhos_de_graca, friends=a.amigos, relay_bp=round(a.repasse * BP),
                          check_bp=round(a.confere * BP), forgive=not a.amigos_nao_voltam,
                          fake_work=a.sem_prova_de_identidade,
                          ready_a_bp=round(a.pronto_a * 10_000), ready_b_bp=round(a.pronto_b * 10_000),
                          intake_bp=round(a.intake * 10_000)),
        population=parse_pop(a.populacao) if a.populacao else w.population,
        rate=w.rate if a.tarefas_por_bloco is None else a.tarefas_por_bloco,
        **({} if a.capital is None else dict(capital=round(a.capital * BTC), sigma=0.0, floor=0)),
        rivals=a.rivais if a.rivais is not None else 0 if a.mercado_unico else w.rivals)
    if a.traces:
        Path(a.traces).mkdir(parents=True, exist_ok=True)
    res = run(mods, w, a.sementes, a.blocos, a.mercado_unico, a.traces, a.primeira_semente)
    rows = {m: [r for r, _ in res[m]] for m in mods}
    market = "mercado único" if a.mercado_unico else "um mercado por moderador"
    mean = f"{w.capital / BTC:g} BTC".replace(".", ",")
    purse = f"sorteada, média {mean}" if w.sigma else f"{mean} para todos"
    kinds = (f" · {len(w.classes)} classes de tarefa, cada dono conhece {w.params.known_mods} moderadores"
             + (", ninguém encaminha" if a.sem_encaminhar else "")) if w.classes else ""
    seeds = f"{a.sementes} sementes" + (f", a partir da {a.primeira_semente}" if a.primeira_semente else "")
    print(f"mundo {w.name} · população {', '.join(f'{n} {x:g}' for n, x in w.population)} · {seeds}"
          f" × {a.blocos} blocos · {w.rate:g} tarefas por bloco · {market}, com {w.rivals} rivais"
          f" · carteira de entrada {purse} · {'com' if w.params.dao else 'sem'} DAO{kinds}"
          f" · banda {'desligada' if a.sem_banda else 'ligada'}"
          f" · prontos A {a.pronto_a:g}, B {a.pronto_b:g}")

    def cells(m, *keys):
        return [fmt([r[k] for r in rows[m]]) for k in keys]
    base, rest = mods[0], mods[1:]
    against = [f"contra {base} (IC 95 %)"] if rest else []

    def diff(m, get):
        return ["—" if m == base else versus([get(x) for x in res[m]], [get(x) for x in res[base]])] if rest else []
    table(("moderador", "G_i", *against, "verdade-base", "trades", "(C, C)", "mediações", "arbitragens", "pagos",
           "negados", "inadimpl.", "traições", "parou sem dinheiro"),
          [[m, *cells(m, "G"), *diff(m, lambda x: x[0]["G"]),
            *cells(m, "gt", "trades", "cc", "med", "arb", "paid", "denied", "defaulted", "betrayed"), failures(rows[m])]
           for m in mods])
    if any(r["rep_burned"] for m in mods for r in rows[m]):
        table(("moderador", "reputação queimada", "trabalhos de graça", "traições quitadas", "trabalhos que deve",
               "souberam", "ainda recusam", "contatos dele"),
              [[m, *cells(m, "rep_burned", "free_work", "redeemed", "owes_work", "heard", "shunned", "contacts")]
               for m in mods])
    if any(r["readers"] or r["lies"] or r["fooled"] for m in mods for r in rows[m]):
        table(("moderador", "leitores que pagou", "mentiras que ninguém liga a ele", "enganados sobre ele no fim",
               "enganados sobre os rivais"),
              [[m, *cells(m, "readers", "lies", "fooled"),
                fmt([sum(x["fooled"] for x in rep["mods"].values() if x is not r) for r, rep in res[m]])]
               for m in mods])
    if w.sigma:
        lo, mid, hi = (f"{x / BTC:.3f}".replace(".", ",") for x in (w.floor, w.median, w.capital))
        table(("G_i por carteira de entrada", f"mínimo, {lo} BTC", f"até {mid}", f"até {hi}", "acima"),
              [[m, *by_wallet(rows[m], w)] for m in mods])
    shown = [f for f in FLOWS if any(r["flows"].get(f) for m in mods for r in rows[m])]
    table(("moderador, em mBTC", "carteira de entrada", *shown, "carteira no fim"),
          [[m, mbtc([entry(r) for r in rows[m]]),
            *(mbtc([r["flows"].get(f, 0) for r in rows[m]]) for f in shown), mbtc([r["k_i"] for r in rows[m]])]
           for m in mods])
    if any(r["recruited"] or r["intakes"] for m in mods for r in rows[m]):
        table(("moderador", "G de recrutador", "recrutados", "(C, C) recrutados", "pedidos", "devoluções devidas",
               "recusadas", "C_M queimadas", "bônus"),
              [[m, *cells(m, "G_rec", "recruited", "rec_cc", "intakes", "refund_owed", "refund_refused",
                          "cm_burned", "bonus_paid")] for m in mods])
    if any(r["forwarded"] or r["ref_owed"] for m in mods for r in rows[m]):
        table(("moderador", "encaminhou", "(C, C) encaminhados", "comissões devidas", "pagas"),
              [[m, *cells(m, "forwarded", "fwd_cc", "ref_owed", "ref_paid")] for m in mods])
    if any(r["own"] for m in mods for r in rows[m]):
        table(("moderador", "trades próprios", "casos falsos", "rivais que pararam"),
              [[m, *cells(m, "own", "false_cases"),
                fmt([sum(x["bankrupt"] for x in rep["mods"].values() if x is not r) for r, rep in res[m]])]
               for m in mods])
    markets = [("mercado único", res[mods[0]])] if a.mercado_unico else [(m, res[m]) for m in mods]
    lines = []
    for name, reps in markets:
        reps = [rep for _, rep in reps]
        rates = [rep["book"]["rate"] for rep in reps if rep["book"]["rate"] is not None]
        lines.append([name, *(fmt([rep[k] for rep in reps]) for k in ("surplus", "gt")),
                      *([] if a.mercado_unico else diff(name, lambda x: x[1]["gt"])),
                      *(fmt([rep[k] for rep in reps]) for k in ("gt_marginal", "J")),
                      *(fmt([rep["book"][k] for rep in reps]) for k in (
                          "listed", "taken", "counters_accepted", "listings_expired", "refused")),
                      f"{statistics.mean(rates):.3f}" if rates else "—"])
    table(("mercado", "tarefas com excedente", "verdade-base", *([] if a.mercado_unico else against), "marginal", "J",
           "listagens", "tomadas pelo preço",
           "contrapropostas aceitas", "listagens vencidas", "sem saldo", "preço médio / S"), lines)


if __name__ == "__main__":
    main()
