"""Linha de comando do nível 1: compara moderadores de linha de base nas mesmas sementes.

As partes se encontram no livro P2P de tarefas não fungíveis (book.py); a tabela do livro mostra as
listagens, o que foi tomado pelo preço, as contrapropostas e o preço médio dos trades sobre S.

Exemplo: python3 -m rlenv.run --populacao racional=0.5,provocador=0.5 --sementes 5
"""
import argparse
import statistics

from .env import Env
from .market import ModAccount
from .moderators import BASELINES
from .params import BTC, Params


def parse_pop(text):
    pop = []
    for item in text.split(","):
        name, _, w = item.partition("=")
        pop.append((name.strip(), float(w or 1)))
    return tuple(pop)


def account(mod_id, capital=20 * BTC):
    return ModAccount(mod_id, b_i=20 * BTC, k_i=capital, l_base=BTC, l_step=BTC // 20)


def run(mods, pop, seeds, blocks, rate, params, single, capital=20 * BTC):
    """Devolve, por moderador, a lista de relatórios por semente."""
    out = {m: [] for m in mods}
    for seed in range(seeds):
        groups = [mods] if single else [[m] for m in mods]
        for group in groups:
            env = Env(params, [(BASELINES[m](), account(m, capital)) for m in group], pop, seed, rate)
            rep = env.run(blocks)
            for m in group:
                out[m].append((rep["mods"][m], rep))
    return out


def fmt(xs):
    return f"{statistics.mean(xs):.1f} ± {statistics.pstdev(xs):.1f}" if len(xs) > 1 else f"{xs[0]:.1f}"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Nível 1 do ambiente: moderadores de linha de base.")
    ap.add_argument("--blocos", type=int, default=60)
    ap.add_argument("--sementes", type=int, default=5)
    ap.add_argument("--populacao", default="racional=1")
    ap.add_argument("--moderadores", default=",".join(BASELINES))
    ap.add_argument("--tarefas-por-bloco", type=float, default=2.0)
    ap.add_argument("--sem-banda", action="store_true", help="controle R3: o Signer não exige a banda de R_τ")
    ap.add_argument("--mercado-unico", action="store_true", help="todos competem no mesmo mercado")
    ap.add_argument("--pronto-a", type=float, default=1.0, help="fração de A com pedido ou oferta aberta")
    ap.add_argument("--pronto-b", type=float, default=1.0)
    ap.add_argument("--intake", type=float, default=0.5, help="fração dos lados prontos que pedem a um M")
    ap.add_argument("--capital", type=float, default=20, help="carteira inicial de cada moderador, em BTC; "
                    "quem fica sem dinheiro para, porque falhou")
    a = ap.parse_args(argv)
    mods, pop = a.moderadores.split(","), parse_pop(a.populacao)
    params = Params(band_enforced=not a.sem_banda, ready_a_bp=round(a.pronto_a * 10_000),
                    ready_b_bp=round(a.pronto_b * 10_000), intake_bp=round(a.intake * 10_000))
    res = run(mods, pop, a.sementes, a.blocos, a.tarefas_por_bloco, params, a.mercado_unico, round(a.capital * BTC))
    modo = "mercado único" if a.mercado_unico else "um mercado por moderador"
    print(f"população {a.populacao} · {a.sementes} sementes × {a.blocos} blocos · {modo}"
          f" · banda {'desligada' if a.sem_banda else 'ligada'} · prontos A {a.pronto_a:g}, B {a.pronto_b:g}"
          f" · capital {a.capital:g} BTC\n")
    cols = ("moderador", "G_i", "trades", "(C, C)", "mediações", "arbitragens", "pagos", "negados",
            "inadimpl.", "falências")
    print("| " + " | ".join(cols) + " |")
    print("|" + "|".join([" :-- "] + [" --: "] * (len(cols) - 1)) + "|")
    for m in mods:
        rows = [r for r, _ in res[m]]
        col = lambda k: fmt([r[k] for r in rows])
        print(f"| {m} | {col('G')} | {col('trades')} | {col('cc')} | {col('med')} | {col('arb')} | "
              f"{col('paid')} | {col('denied')} | {col('defaulted')} | {sum(r['bankrupt'] for r in rows)} |")
    if any(r["recruited"] or r["intakes"] for m in mods for r, _ in res[m]):
        print("\n| moderador | G de recrutador | recrutados | (C, C) recrutados | pedidos | devoluções devidas | "
              "recusadas | C_M queimadas | bônus |")
        print("| :-- |" + " --: |" * 8)
        for m in mods:
            rows = [r for r, _ in res[m]]
            col = lambda k: fmt([r[k] for r in rows])
            print(f"| {m} | {col('G_rec')} | {col('recruited')} | {col('rec_cc')} | {col('intakes')} | "
                  f"{col('refund_owed')} | {col('refund_refused')} | {col('cm_burned')} | {col('bonus_paid')} |")
    books = [("mercado único", res[mods[0]])] if a.mercado_unico else [(m, res[m]) for m in mods]
    print("\n| mercado | agentes | listagens | tomadas pelo preço | contrapropostas | aceitas | recusadas | "
          "listagens vencidas | sem saldo | preço médio / S |")
    print("| :-- |" + " --: |" * 9)
    for name, rows in books:
        bk = [rep["book"] for _, rep in rows]
        col = lambda k: fmt([b[k] for b in bk])
        rates = [b["rate"] for b in bk if b["rate"] is not None]
        rate = f"{statistics.mean(rates):.3f}" if rates else "—"
        print(f"| {name} | {col('agents')} | {col('listed')} | {col('taken')} | {col('counters')} | "
              f"{col('counters_accepted')} | {col('counters_refused')} | {col('listings_expired')} | "
              f"{col('refused')} | {rate} |")
    if not a.mercado_unico:
        print("\n| moderador | J | verdade-base | marginal | tarefas com excedente |")
        print("| :-- | --: | --: | --: | --: |")
        for m in mods:
            reps = [rep for _, rep in res[m]]
            print(f"| {m} | {fmt([r['J'] for r in reps])} | {fmt([r['gt'] for r in reps])} | "
                  f"{fmt([r['gt_marginal'] for r in reps])} | {fmt([r['surplus'] for r in reps])} |")


if __name__ == "__main__":
    main()
