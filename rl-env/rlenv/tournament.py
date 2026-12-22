"""Torneio Axelrod dentro do ambiente: as estratégias do torneio jogam como traders da T14.

Cada rodada é um trade da Bisq de V por uma tarefa, com papéis alternados (A paga, B entrega). O lance C de
A é liberar o pagamento quando a entrega é válida, e D é reter; o lance C de B é entregar, e D é não
entregar. As estratégias só veem os lances, como no torneio original: não sabem o papel nem os payoffs. O
histórico guarda o lance de cada lado, o que no protocolo só acontece com identidade persistente. A spec
usa chaves efêmeras, e essa é a condição "efemera" (todo trade é o primeiro).

Mundos: R1 é o controle sem mecanismo (fora da Bisq). R2 a R5 são trades reais do motor (env.py), com o
moderador de linha de base de cada regime da T14: cada célula sai de um trade (calibrate), e replay() roda
a partida trade a trade num só ambiente para conferir a tabela. Como os lances não dependem do papel, a
média das duas atribuições de papel faz de cada mundo um jogo 2x2 simétrico:
g(x, y) = (payoff de A em (x, y) + payoff de B em (y, x)) / 2.
"""
import argparse
import dataclasses
import hashlib
import math
import random
import statistics
from collections import Counter
from dataclasses import dataclass

from .axl_params import ORIGINAL_RANK
from .env import Env
from .game import payoffs
from .market import ModAccount
from .moderators import BASELINES
from .params import BP, BTC, Params, due
from .strategies import C, D, STRATEGIES, play_match
from .traders import Forced

CELLS = ((C, C), (C, D), (D, C), (D, D))
AXELROD = {(C, C): 3, (C, D): 0, (D, C): 5, (D, D): 1}       # (R, S, T, P) do torneio original
BY_NAME = dict(STRATEGIES)


@dataclass(frozen=True)
class World:
    key: str
    label: str
    moderator: str | None = None      # linha de base de moderators.py; None = sem mecanismo
    accept: bool = True               # as partes aceitam a proposta de mediação
    band: bool = True                 # o Signer das partes exige a banda de R_τ


WORLDS = (
    World("R1", "sem mecanismo: A paga antes, sem escrow (controle, fora da Bisq)"),
    World("R4", "v0: mediação por R_τ, aceita", "v0"),
    World("R5", "v0: mediação recusada; DPT, e M_i paga D(V,d) (σ = 1)", "v0", accept=False),
    World("R2", "mudo: nem mediação nem pagamento (σ = 0)", "mudo", accept=False),
    World("R3", "conciliador sem a banda do Signer: divide o pote", "conciliador", band=False),
)


@dataclass(frozen=True)
class Game:
    """Um trade do torneio: os valores do exemplo da T14."""
    V: int = BTC // 10
    u: int = 15 * BTC // 100
    c: int = 4 * BTC // 100
    fee_bp: int = 100


GAME = Game()


@dataclass(frozen=True)
class Cell:
    a: int            # payoff de A (sat), com as taxas
    b: int
    outcome: str      # "CC", "MED", "DPT" ou "—" (R1)
    phi: int
    paid: int         # D(V,d) que M_i pagou do próprio capital
    fee: int          # f_i recebida por M_i


def _world_env(world, game, params):
    p = dataclasses.replace(params, band_enforced=world.band)
    pol = BASELINES[world.moderator](fee_bp=game.fee_bp)
    acc = ModAccount("m", b_i=100 * BTC, k_i=100 * BTC, l_base=BTC, l_step=0)
    env = Env(params=p, mods=[(pol, acc)], population=(), tasks_per_block=0, seed=0)
    env._renew_offers()
    return env, acc, pol


def _trade(env, acc, pol, world, game, a_move, b_move):
    task = env.new_task(V=game.V, u_A=game.u, c_B=game.c)
    a = Forced(release=a_move == C, accept=world.accept)
    b = Forced(deliver=b_move == C, accept=world.accept)
    return env.open(task, a, b, acc, pol)


def calibrate(world, game=GAME, params=None):
    """Tabela (lance de A, lance de B) -> Cell. Em R2–R5 cada célula é um trade real do motor."""
    params = params or Params()
    if world.moderator is None:
        g = payoffs("R1", game.V, game.u, game.c, 0, 0, 0)
        return {xy: Cell(g[xy][0], g[xy][1], "—", int(xy == (C, C)), 0, 0) for xy in CELLS}
    table = {}
    for xy in CELLS:
        env, acc, pol = _world_env(world, game, params)
        tr = _trade(env, acc, pol, world, game, *xy)
        env.run(0)
        assert tr.done, (world.key, xy)
        table[xy] = Cell(tr.payoff("A", env.p), tr.payoff("B", env.p), tr.outcome, tr.phi,
                         due(game.V, env.p.d_bp) if tr.paid else 0, acc.offer.fee(game.V))
    return table


def replay(world, m1, m2, game=GAME, params=None, a_first=True):
    """A partida trade a trade num só ambiente (capital de M_i, log e DAO evoluem entre as rodadas).
    O jogador 1 é A nas rodadas pares se a_first. Devolve (payoff do 1, payoff do 2, ambiente), em sat."""
    env, acc, pol = _world_env(world, game, params or Params())
    p1 = p2 = 0
    for t, (x1, x2) in enumerate(zip(m1, m2)):
        one_is_a = (t % 2 == 0) == a_first
        tr = _trade(env, acc, pol, world, game, *((x1, x2) if one_is_a else (x2, x1)))
        env.run(0)                    # o trade termina (e a DAO decide, se houver) antes da rodada seguinte
        pa, pb = tr.payoff("A", env.p), tr.payoff("B", env.p)
        p1, p2 = (p1 + pa, p2 + pb) if one_is_a else (p1 + pb, p2 + pa)
    return p1, p2, env


def symmetric(table):
    """g(x, y): payoff por rodada de quem joga x contra y, na média dos dois papéis."""
    return {(x, y): (table[(x, y)].a + table[(y, x)].b) / 2 for x, y in CELLS}


def threshold(g):
    """Fração mínima de cooperadores (lance C) para a seleção levar à cooperação, num jogo de um lance."""
    R, P, S, T = g[(C, C)], g[(D, D)], g[(C, D)], g[(D, C)]
    if R > T and S > P:
        return 0.0                                    # cooperar domina
    if R > T and P > S:
        return (P - S) / ((R - T) + (P - S))           # caça ao cervo: o equilíbrio misto
    return None                                       # dilema: sem reciprocidade, nenhuma fração basta


def grief(g):
    """Dano à vítima por unidade que o desertor sacrifica, (R - S) / (R - T); None se desertar dá lucro."""
    R, S, T = g[(C, C)], g[(C, D)], g[(D, C)]
    return (R - S) / (R - T) if R > T else None


def game_type(g):
    R, P, S, T = g[(C, C)], g[(D, D)], g[(C, D)], g[(D, C)]
    if T > R > P > S:
        return "dilema do prisioneiro"
    if R > T and P > S:
        return "caça ao cervo"
    if R > T and S > P:
        return "cooperar domina"
    return "outro"


# ── o torneio ──
@dataclass(frozen=True)
class Condition:
    key: str
    label: str
    turns: int = 200
    noise: float = 0.0
    prob_end: float = 0.0
    reps: int = 10
    original: int | None = None       # índice em ORIGINAL_RANK


CONDITIONS = (
    Condition("padrao", "identidade persistente, 200 rodadas", original=0),
    Condition("ruido", "persistente, com ruído de 5 %", noise=0.05, original=1),
    Condition("fim", "persistente, com fim probabilístico de 10 % (média de 10 rodadas)", prob_end=0.1,
              reps=100, original=2),
    Condition("efemera", "chaves efêmeras (a spec): todo trade é o primeiro", turns=1, reps=200),
)


def match_length(cond, rng):
    """Duração da partida: fixa, ou geométrica com P(n) = p (1 - p)^(n - 1), como sample_length da biblioteca."""
    if not cond.prob_end:
        return cond.turns
    return max(1, math.ceil(math.log(1 - rng.random()) / math.log(1 - cond.prob_end)))


def _flip(n):
    cc, cd, dc, dd = n
    return cc, dc, cd, dd


@dataclass
class Results:
    names: list
    cond: Condition
    counts: dict      # (i, j), i <= j -> [(n_CC, n_CD, n_DC, n_DD) por repetição], do ponto de vista de i

    def pair(self, i, j):
        return self.counts[(i, j)] if i <= j else [_flip(n) for n in self.counts[(j, i)]]

    @staticmethod
    def _per_round(n, g, self_play=False):
        cc, cd, dc, dd = n
        mine = cc * g[(C, C)] + cd * g[(C, D)] + dc * g[(D, C)] + dd * g[(D, D)]
        if self_play:                 # os dois lugares são a mesma estratégia
            mine = (mine + cc * g[(C, C)] + cd * g[(D, C)] + dc * g[(C, D)] + dd * g[(D, D)]) / 2
        return mine / sum(n)

    def matrix(self, g):
        """M[i][j]: payoff médio por rodada de i contra j (a diagonal é a autopartida)."""
        n = len(self.names)
        return [[statistics.fmean(self._per_round(x, g, i == j) for x in self.pair(i, j)) for j in range(n)]
                for i in range(n)]

    def scores(self, g):
        """Como o Axelrod: média por rodada contra os outros (sem a autopartida), mediana das repetições."""
        n, out = len(self.names), {}
        for i in range(n):
            per_rep = zip(*(
                [self._per_round(x, g) for x in self.pair(i, j)] for j in range(n) if j != i))
            out[self.names[i]] = statistics.median(statistics.fmean(r) for r in per_rep)
        return out

    def rates(self, i, j):
        """(taxa de deserção de i, de j, de rodadas (C, C)) na partida, média das repetições."""
        reps = self.pair(i, j)
        return (statistics.fmean((dc + dd) / (cc + cd + dc + dd) for cc, cd, dc, dd in reps),
                statistics.fmean((cd + dd) / (cc + cd + dc + dd) for cc, cd, dc, dd in reps),
                statistics.fmean(cc / (cc + cd + dc + dd) for cc, cd, dc, dd in reps))

    def matrix_cc(self):
        n = len(self.names)
        return [[self.rates(i, j)[2] for j in range(n)] for i in range(n)]

    def cooperation(self, i):
        return 1 - statistics.fmean(self.rates(i, j)[0] for j in range(len(self.names)) if j != i)

    def joint(self, shares=None):
        """Frequência de (lance de A, lance de B) num trade da população (partilhas dadas ou uniforme)."""
        n = len(self.names)
        x = shares or [1 / n] * n
        f = Counter()
        for i in range(n):
            for j in range(n):
                w = x[i] * x[j]
                if not w:
                    continue
                reps = self.pair(i, j)
                for rep in reps:
                    t = sum(rep) * len(reps)
                    for xy, k in zip(CELLS, rep):
                        f[xy] += w * k / t
        return {(a, b): (f[(a, b)] + f[(b, a)]) / 2 for a, b in CELLS}      # média dos dois papéis


def _rng(*key):
    return random.Random(int.from_bytes(hashlib.sha256(":".join(map(str, key)).encode()).digest()[:8], "big"))


def round_robin(names, cond, seed=0):
    """Todos contra todos, com autopartidas. Cada partida sorteia a própria duração, como na biblioteca.
    Números aleatórios comuns, que reduzem a variância sem mudar a esperança: na repetição r, cada
    estratégia usa o mesmo fluxo aleatório contra todos os oponentes (na autopartida, o segundo lugar tem
    fluxo próprio), e quem abre igual empata exatamente com chaves efêmeras. As sementes dependem dos
    nomes, não da posição na lista."""
    counts = {(i, j): [] for i in range(len(names)) for j in range(i, len(names))}
    for rep in range(cond.reps):
        for (i, j), per in counts.items():
            ni, nj = names[i], names[j]
            turns = match_length(cond, _rng(seed, cond.key, ni, nj, rep, "duracao"))
            m1, m2 = play_match(BY_NAME[ni], BY_NAME[nj], turns, _rng(seed, cond.key, ni, rep), cond.noise,
                                rng2=_rng(seed, cond.key, nj, rep, "espelho" if i == j else ""),
                                noise_rng=_rng(seed, cond.key, ni, nj, rep, "ruido"))
            k = Counter(zip(m1, m2))
            per.append(tuple(k[xy] for xy in CELLS))
    return Results(list(names), cond, counts)


def exploitation(res, g):
    """Pares (i, j) em que i ganha mais do que a cooperação mútua (R) à custa de j, desertando mais do que j."""
    R, M, out = g[(C, C)], res.matrix(g), []
    for i, ni in enumerate(res.names):
        for j, nj in enumerate(res.names):
            if i != j and M[i][j] > R > M[j][i]:
                di, dj, _ = res.rates(i, j)
                if di > dj:
                    out.append((ni, nj, M[i][j], M[j][i]))
    return sorted(out, key=lambda e: (-e[2], e[0], e[1]))


def ecology(M, generations=1000, tol=1e-13, x0=None):
    """Dinâmica do replicador sobre M (o torneio ecológico do Axelrod), partindo de x0 (padrão: uniforme).
    Aptidão = payoff deslocado para ficar entre (max - min) e 2 (max - min): seleção moderada."""
    n = len(M)
    lo, hi = min(map(min, M)), max(map(max, M))
    F = [[m - lo + (hi - lo) for m in row] for row in M] if hi > lo else [[1.0] * n for _ in M]
    x = list(x0) if x0 is not None else [1 / n] * n
    for _ in range(generations):
        f = [sum(fij * xj for fij, xj in zip(row, x)) for row in F]
        mean = sum(xi * fi for xi, fi in zip(x, f))
        new = [xi * fi / mean for xi, fi in zip(x, f)]
        done = max(abs(a - b) for a, b in zip(new, x)) < tol
        x = new
        if done:
            break
    return x


def moderator_net(table, freq, params=None):
    """Líquido esperado de M_i por trade: f_i menos o que as disputas lhe custam, D(V,d) e a transação do
    pagamento. Só com a DAO no laço uma parte de D(V,d) volta."""
    p = params or Params()
    unpaid = 1 - (p.dao_approve_bp / BP * p.bsq_price_bp / BP if p.dao else 0)
    return sum(freq[xy] * (table[xy].fee - (table[xy].paid * unpaid + p.mining_fee if table[xy].paid else 0))
               for xy in CELLS)


def spearman(xs, ys):
    """Correlação de postos (Pearson sobre os postos médios, que trata empates)."""
    def ranks(v):
        order = sorted(range(len(v)), key=v.__getitem__)
        r = [0.0] * len(v)
        k = 0
        while k < len(order):
            m = k
            while m + 1 < len(order) and v[order[m + 1]] == v[order[k]]:
                m += 1
            for t in range(k, m + 1):
                r[order[t]] = (k + m) / 2 + 1
            k = m + 1
        return r
    rx, ry = ranks(xs), ranks(ys)
    mx, my = statistics.fmean(rx), statistics.fmean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den


# ── relatório ──
def _num(x):
    return f"{x:g}".replace(".", ",")


def _pct(v, V):
    return f"{100 * v / V:+.1f}".replace(".", ",")


def _ranks(scores):
    """Posição com empates (1, 2, 2, 4): estratégias com o mesmo payoff dividem a posição."""
    order = sorted(scores, key=lambda n: -scores[n])
    out, prev, pos = {}, None, 0
    for k, n in enumerate(order, 1):
        if scores[n] != prev:
            pos, prev = k, scores[n]
        out[n] = pos
    return out


def _share_list(names, x, limit=5, floor=0.01):
    top = sorted((s, n) for n, s in zip(names, x) if s > floor)[::-1]
    text = ", ".join(f"{n} {100 * s:.0f} %".replace(".", ",") for s, n in top[:limit])
    return text + (f" (+{len(top) - limit})" if len(top) > limit else "")


def run_all(names, conditions=CONDITIONS, seed=0):
    return {c.key: round_robin(names, c, seed) for c in conditions}


def report(results, game=GAME, params=None):
    params = params or Params()
    V = game.V
    tables = {w.key: calibrate(w, game, params) for w in WORLDS}
    gs = {k: symmetric(t) for k, t in tables.items()}
    keys = [w.key for w in WORLDS]
    some = next(iter(results.values()))
    out = [f"# Torneio Axelrod no ambiente ({len(some.names)} estratégias)", "",
           f"Trade: V = {_num(V / BTC)} BTC, u_A = {_num(game.u / BTC)} BTC, c_B = {_num(game.c / BTC)} BTC, "
           f"taxa de M_i {_num(game.fee_bp / 100)} %, d = {_num(params.d_bp / 100)} %, "
           f"λ = {_num(params.lam_bp / 100)} %. "
           "Payoffs por rodada em % de V, na média dos dois papéis, já com as taxas (R1 não tem taxa).", "",
           "## Cada mundo é um jogo 2x2", "",
           "| Mundo | Moderador | R (C, C) | T (D contra C) | S (C contra D) | P (D, D) | Jogo | "
           "Cooperação vence a seleção, sem reciprocidade | Dano à vítima por unidade que o desertor perde |",
           "| :-- | :-- | --: | --: | --: | --: | :-- | :-- | --: |"]
    for w in WORLDS:
        g, th, gr = gs[w.key], threshold(gs[w.key]), grief(gs[w.key])
        need = ("nunca" if th is None else "sempre" if th == 0 else
                f"se começar com mais de {100 * th:.0f} % de cooperadores")
        harm = "desertar dá lucro" if gr is None else f"{gr:.2f}".replace(".", ",")
        out.append(f"| {w.key} | {w.label} | {_pct(g[(C, C)], V)} | {_pct(g[(D, C)], V)} | "
                   f"{_pct(g[(C, D)], V)} | {_pct(g[(D, D)], V)} | {game_type(g)} | {need} | {harm} |")
    out += ["", "## Fidelidade do porte", "",
            "Controle AX: o jogo padrão do torneio, (R, S, T, P) = (3, 0, 5, 1), sem papéis. ρ é a correlação "
            "de postos com a posição original destas estratégias (o original tinha 249).", "",
            "| Condição | ρ de Spearman |", "| :-- | --: |"]
    for key, res in results.items():
        if res.cond.original is not None:
            sc = res.scores(AXELROD)
            rho = spearman([-sc[n] for n in res.names], [ORIGINAL_RANK[n][res.cond.original] for n in res.names])
            out.append(f"| {res.cond.label} | {rho:.2f} |".replace(".", ","))
    for key, res in results.items():
        cond = res.cond
        scores = {k: res.scores(gs[k]) for k in keys}
        ranks = {k: _ranks(scores[k]) for k in keys}
        ax = _ranks(res.scores(AXELROD))
        orig = f"Orig. ({cond.original + 1}/3)" if cond.original is not None else "Orig."
        out += ["", f"## Posições: {cond.label}", "",
                f"Repetições: {cond.reps}. Posição entre as {len(res.names)} (empates dividem a posição); "
                f"Orig. é a posição no torneio original, entre 249.", "",
                f"| Estratégia | {orig} | AX | " + " | ".join(keys) + " | Coopera |",
                "| :-- | --: | --: | " + " | ".join("--:" for _ in keys) + " | --: |"]
        for i, n in sorted(enumerate(res.names), key=lambda e: (ax[e[1]], e[1])):
            o = ORIGINAL_RANK[n][cond.original] if cond.original is not None else "—"
            out.append(f"| {n} | {o} | {ax[n]} | " + " | ".join(str(ranks[k][n]) for k in keys) +
                       f" | {100 * res.cooperation(i):.0f} % |")
        best = " · ".join(f"{k}: {max(scores[k], key=scores[k].get)} "
                          f"({_pct(max(scores[k].values()), V)})" for k in keys)
        out += ["", f"Primeiro de cada mundo: {best}."]
        if cond.turns == 1 and not cond.prob_end:
            out += ["", "Com chaves efêmeras cada estratégia joga só o primeiro lance, então quem abre igual "
                        "empata, e o primeiro de cada mundo é um entre os empatados."]
    out += ["", "## Exploração lucrativa", "",
            "Pares em que i ganha mais do que a cooperação mútua (R) e j menos, com i desertando mais do que j. "
            "Entre parênteses, o maior excesso sobre R.", "",
            "| Condição | " + " | ".join(keys) + " |", "| :-- | " + " | ".join(":--" for _ in keys) + " |"]
    for key, res in results.items():
        cells = []
        for k in keys:
            ex = exploitation(res, gs[k])
            cells.append(f"{len(ex)}" + (f" ({ex[0][0]} → {ex[0][1]}, {_pct(ex[0][2] - gs[k][(C, C)], V)})"
                                         if ex else ""))
        out.append(f"| {res.cond.key} | " + " | ".join(cells) + " |")
    out += ["", "## Seleção e o ganho do moderador", "",
            "Torneio ecológico: dinâmica do replicador sobre a matriz de payoffs, a partir da população uniforme. "
            "(C, C) por trade é o G_i por trade (w = 1 neste trade). Líquido de M_i por trade: f_i menos o que as "
            "disputas lhe custam, D(V,d) e a transação, do próprio bolso: não há DAO que reembolse.", "",
            "| Condição | Mundo | (C, C) uniforme | (C, C) após seleção | Líquido de M_i (uniforme → seleção) "
            "| Sobreviventes |", "| :-- | :-- | --: | --: | --: | :-- |"]
    for key, res in results.items():
        uni = res.joint()
        for k in keys:
            x = ecology(res.matrix(gs[k]))
            sel = res.joint(x)
            net = "—" if k == "R1" else (f"{_pct(moderator_net(tables[k], uni, params), V)} → "
                                         f"{_pct(moderator_net(tables[k], sel, params), V)}")
            out.append(f"| {res.cond.key} | {k} | {100 * uni[(C, C)]:.0f} % | {100 * sel[(C, C)]:.0f} % | {net} | "
                       f"{_share_list(res.names, x)} |")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Torneio Axelrod dentro do ambiente (T14).")
    ap.add_argument("--repeticoes", type=int, default=100,
                    help="repetições por partida persistente (100 no original)")
    ap.add_argument("--semente", type=int, default=0)
    ap.add_argument("--condicoes", default=",".join(c.key for c in CONDITIONS))
    ap.add_argument("--estrategias", default="", help="nomes separados por ';' (padrão: as 38)")
    ap.add_argument("--saida", default="", help="grava o relatório neste arquivo")
    a = ap.parse_args(argv)
    names = [n.strip() for n in a.estrategias.split(";") if n.strip()] or [n for n, _ in STRATEGIES]
    unknown = [n for n in names if n not in BY_NAME]
    if unknown:
        ap.error(f"estratégias desconhecidas: {unknown}")
    if a.repeticoes < 1:
        ap.error("--repeticoes precisa ser ao menos 1")
    wanted = a.condicoes.split(",")
    conds = [dataclasses.replace(c, reps=a.repeticoes if c.key != "efemera" else 2 * a.repeticoes)
             for c in CONDITIONS if c.key in wanted]
    if not conds:
        ap.error(f"nenhuma condição em {wanted}; use {[c.key for c in CONDITIONS]}")
    text = report(run_all(names, conds, a.semente))
    if a.saida:
        with open(a.saida, "w", encoding="utf-8") as f:
            f.write(text)
    print(text)


if __name__ == "__main__":
    main()
