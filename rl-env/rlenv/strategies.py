"""Estratégias do torneio Axelrod, portadas para a biblioteca padrão (sem a dependência `axelrod`).

São as 12 primeiras de cada um dos três torneios de github.com/Axelrod-Python/tournament (padrão, ruído de
5 % e fim probabilístico de 10 %) que cabem sem o código de lá, mais as clássicas. Ficaram de fora DBS e as
"Second by ..." do segundo torneio de Axelrod (regras longas, que só a biblioteca reproduz com segurança).

A lógica segue github.com/Axelrod-Python/Axelrod (commit f3036f1, licença MIT: ver axl_params.py), e os
parâmetros treinados estão em axl_params.py. Cada estratégia vê só os lances desta partida: o seu
histórico e o do oponente. Downing e GTFT calculam com o jogo padrão (R, P, S, T) = (3, 1, 0, 5), o jogo
para o qual foram escritas: elas não conhecem os payoffs do ambiente.
"""
from .axl_params import ANN as ANN_WEIGHTS, FSM as FSM_TABLES, HMM5, LOOKERUP_2_2_2, PSO_GAMBLER

C, D = "C", "D"
FLIP = {C: D, D: C}
R, P, S, T = 3, 1, 0, 5                      # jogo padrão do Axelrod, crença de Downing e GTFT


class Hist:
    """Lances de um jogador na partida, com contagens (a biblioteca usa cooperations e defections)."""
    __slots__ = ("moves", "c", "d")

    def __init__(self):
        self.moves, self.c, self.d = [], 0, 0

    def add(self, a):
        self.moves.append(a)
        if a == C:
            self.c += 1
        else:
            self.d += 1

    def __len__(self):
        return len(self.moves)


def chance(rng, p):
    """random_choice da biblioteca: C com probabilidade p, sem sorteio quando p é 0 ou 1."""
    if p == 0:
        return D
    if p == 1:
        return C
    return C if rng.random() < p else D


class Strategy:
    name = "?"

    def play(self, me, op, rng):
        raise NotImplementedError


# ── clássicas ──
class Cooperator(Strategy):
    name = "Cooperator"

    def play(self, me, op, rng):
        return C


class Defector(Strategy):
    name = "Defector"

    def play(self, me, op, rng):
        return D


class TitForTat(Strategy):
    name = "Tit For Tat"

    def play(self, me, op, rng):
        return op.moves[-1] if op.moves else C


class TitFor2Tats(Strategy):
    name = "Tit For 2 Tats"

    def play(self, me, op, rng):
        return D if op.moves[-2:] == [D, D] else C


class SuspiciousTitForTat(Strategy):
    name = "Suspicious Tit For Tat"

    def play(self, me, op, rng):
        return C if op.moves[-1:] == [C] else D


class Grudger(Strategy):
    name = "Grudger"

    def play(self, me, op, rng):
        return D if op.d else C


class WinStayLoseShift(Strategy):
    name = "Win-Stay Lose-Shift"

    def play(self, me, op, rng):
        if not me.moves:
            return C
        return C if me.moves[-1] == op.moves[-1] else D


class Alternator(Strategy):
    name = "Alternator"

    def play(self, me, op, rng):
        return FLIP[me.moves[-1]] if me.moves else C


class MemoryOne(Strategy):
    """(P(C|CC), P(C|CD), P(C|DC), P(C|DD)) sobre (meu último, último do oponente)."""

    def __init__(self, name, vec, initial=C):
        self.name, self.initial = name, initial
        self.vec = dict(zip(((C, C), (C, D), (D, C), (D, D)), vec))

    def play(self, me, op, rng):
        if not op.moves:
            return self.initial
        return chance(rng, self.vec[(me.moves[-1], op.moves[-1])])


def gtft():
    p = min(1 - (T - R) / (R - S), (R - P) / (T - P))          # 1/3 no jogo padrão
    return MemoryOne(f"GTFT: {round(p, 2)}", (1, p, 1, p))


def first_by_joss(p=0.9):
    return MemoryOne(f"First by Joss: {p}", (p, 0, p, 0))


class Random(Strategy):
    def __init__(self, p=0.5):
        self.p, self.name = p, f"Random: {p}"

    def play(self, me, op, rng):
        return chance(rng, self.p)


# ── sondagem, punição e modelos do oponente ──
class Prober(Strategy):
    """D, C, C; depois deserta sempre se o oponente cooperou nos lances 2 e 3, senão TFT."""
    name = "Prober"
    opening, probe = (D, C, C), slice(1, 3)

    def play(self, me, op, rng):
        t = len(me)
        if t < len(self.opening):
            return self.opening[t]
        if all(a == C for a in op.moves[self.probe]):
            return D
        return D if op.moves[-1] == D else C


class Prober3(Prober):
    name = "Prober 3"
    opening, probe = (D, C), slice(1, 2)


class HardProber(Prober):
    name = "Hard Prober"
    opening, probe = (D, D, C, C), slice(1, 3)


class TrickyDefector(Strategy):
    """Deserta, mas coopera quando o oponente já cooperou e desertou nas três últimas."""
    name = "Tricky Defector"

    def play(self, me, op, rng):
        return C if op.c > 0 and op.moves[-3:] == [D, D, D] else D


class LevelPunisher(Strategy):
    name = "Level Punisher"

    def play(self, me, op, rng):
        if len(op) < 10:
            return C
        return D if op.d / len(op) > 0.2 else C


class BetterAndBetter(Strategy):
    """Coopera com probabilidade rodada/1000."""
    name = "Better and Better"

    def play(self, me, op, rng):
        return chance(rng, (len(me) + 1) / 1000)


class OmegaTFT(Strategy):
    """TFT que rompe ciclos CD/DC (deadlock) e deserta contra oponentes aleatórios."""
    name = "Omega TFT: 3, 8"

    def __init__(self, deadlock_threshold=3, randomness_threshold=8):
        self.dt, self.rt = deadlock_threshold, randomness_threshold
        self.randomness, self.deadlock = 0, 0

    def play(self, me, op, rng):
        if not me.moves:
            return C
        if len(me) == 1:
            return op.moves[-1]
        if self.deadlock >= self.dt:
            move = C
            self.deadlock = self.dt + 1 if self.deadlock == self.dt else 0
            return move
        if op.moves[-2:] == [C, C]:
            self.randomness -= 1
        if op.moves[-2] != op.moves[-1]:
            self.randomness += 1
        if me.moves[-1] != op.moves[-1]:
            self.randomness += 1
        if self.randomness >= self.rt:
            return D
        if op.moves[-2] != op.moves[-1]:
            self.deadlock += 1
        else:
            self.deadlock = 0
        return op.moves[-1]


class FirstByDowning(Strategy):
    """Estima P(C do oponente | meu C) e P(C | meu D) e joga o que rende mais no jogo padrão."""
    name = "First by Downing"

    def __init__(self):
        self.after_c, self.after_d = 0, 0

    def play(self, me, op, rng):
        rnd = len(me) + 1
        if rnd == 1:
            return D
        if rnd == 2:
            if op.moves[-1] == C:
                self.after_c += 1
            return D
        if me.moves[-2] == C and op.moves[-1] == C:
            self.after_c += 1
        if me.moves[-2] == D and op.moves[-1] == C:
            self.after_d += 1
        alpha = self.after_c / (me.c + 1)
        beta = self.after_d / max(me.d, 2)
        e_c = alpha * R + (1 - alpha) * S
        e_d = beta * T + (1 - beta) * P
        if e_c > e_d:
            return C
        if e_c < e_d:
            return D
        return FLIP[me.moves[-1]]


class RevisedDowning(Strategy):
    name = "Revised Downing"

    def __init__(self):
        self.good, self.bad = 1.0, 0.0
        self.nice1 = self.nice2 = self.total_c = self.total_d = 0

    def play(self, me, op, rng):
        rnd = len(me) + 1
        if rnd == 1:
            return C
        if rnd > 2:
            if me.moves[-2] == D:
                if op.moves[-1] == C:
                    self.nice2 += 1
                self.total_d += 1
                self.bad = self.nice2 / self.total_d
            else:
                if op.moves[-1] == C:
                    self.nice1 += 1
                self.total_c += 1
                self.good = self.nice1 / self.total_c
        c = 6.0 * self.good - 8.0 * self.bad - 2
        alt = 4.0 * self.good - 5.0 * self.bad - 1
        if c >= 0 and c >= alt:
            return C
        if (0 <= c < alt) or (alt >= 0):
            return FLIP[me.moves[-1]]
        return D


# ── estratégias treinadas ──
class FSM(Strategy):
    """Máquina de estados que muda com o último lance do oponente."""

    def __init__(self, name):
        self.name = name
        self.state, self.first, table = FSM_TABLES[name]
        self.table = {(s, a): (n, out) for s, a, n, out in table}

    def play(self, me, op, rng):
        if not me.moves:
            return self.first
        self.state, move = self.table[(self.state, op.moves[-1])]
        return move


class Lookup(Strategy):
    """LookerUp (valores C/D) e Gambler (valores P(C)): chave = (meus s últimos, o últimos do oponente,
    k primeiros do oponente), índice binário na ordem de itertools.product, com C = 0 e D = 1."""

    def __init__(self, name, depths, values):
        self.name, (self.s, self.o, self.k), self.values = name, depths, values
        self.initial = (C,) * max(depths)

    def play(self, me, op, rng):
        t = len(op)
        if t < len(self.initial):
            return self.initial[t]
        key = (me.moves[-self.s:] if self.s else []) + (op.moves[-self.o:] if self.o else []) + op.moves[:self.k]
        idx = 0
        for a in key:
            idx = 2 * idx + (a == D)
        v = self.values[idx]
        return v if isinstance(v, str) else chance(rng, v)


class HMM(Strategy):
    """Máquina de estados estocástica: transição pelo lance do oponente, emissão de C com P por estado."""
    name = "Evolved HMM 5"

    def __init__(self):
        self.state, self.first = HMM5["initial_state"], HMM5["initial_action"]
        self.t = {C: HMM5["t_C"], D: HMM5["t_D"]}
        self.emit = HMM5["emissions"]

    def play(self, me, op, rng):
        if not me.moves:
            return self.first
        row = self.t[op.moves[-1]][self.state]
        if 1 in row:
            self.state = row.index(1)
        else:
            r, acc, nxt = rng.random(), 0.0, None
            for i, p in enumerate(row):
                if p > 0:
                    acc, nxt = acc + p, i
                    if r < acc:
                        break
            self.state = nxt
        return chance(rng, self.emit[self.state])


class ANN(Strategy):
    """Rede de uma camada oculta (ReLU) sobre 17 atributos do histórico; C se a saída for positiva."""

    def __init__(self, name):
        self.name = name
        nf, nh, w = ANN_WEIGHTS[name]
        self.i2h = [w[i * nf:(i + 1) * nf] for i in range(nh)]
        self.h2o = w[nf * nh:nf * nh + nh]
        self.bias = w[nf * nh + nh:]

    def play(self, me, op, rng):
        om, mm, n = op.moves, me.moves, len(op)

        def one_hot(moves, i):
            return (1, 0) if moves[i] == C else (0, 1)

        x = []
        x += one_hot(om, 0) if n >= 1 else (0, 0)
        x += one_hot(om, 1) if n >= 2 else (0, 0)
        x += one_hot(mm, -1) if n >= 1 else (0, 0)
        x += one_hot(mm, -2) if n >= 2 else (0, 0)
        x += one_hot(om, -1) if n >= 1 else (0, 0)
        x += one_hot(om, -2) if n >= 2 else (0, 0)
        x += (op.c, op.d, me.c, me.d, len(me))
        out = 0.0
        for row, b, wo in zip(self.i2h, self.bias, self.h2o):
            h = b + sum(wi * xi for wi, xi in zip(row, x))
            if h > 0:
                out += h * wo
        return C if out > 0 else D


class Mock(Strategy):
    """Para testes: repete a sequência dada em ciclo (o MockPlayer da biblioteca)."""
    name = "Mock"

    def __init__(self, actions):
        self.actions = list(actions)

    def play(self, me, op, rng):
        return self.actions[len(me) % len(self.actions)]


def _fsm(name):
    return lambda: FSM(name)


def _lookup(name, depths, values):
    return lambda: Lookup(name, depths, values)


def _gambler(name):
    depths, values = PSO_GAMBLER[name]
    return _lookup(name, depths, values)


STRATEGIES = [(f().name, f) for f in (
    Cooperator, Defector, TitForTat, TitFor2Tats, SuspiciousTitForTat, Grudger, WinStayLoseShift, gtft,
    first_by_joss, lambda: Random(0.5), lambda: Random(0.1), Alternator, OmegaTFT, FirstByDowning,
    RevisedDowning, LevelPunisher, BetterAndBetter, TrickyDefector, Prober, Prober3, HardProber,
    _fsm("Fortress3"), _fsm("Fortress4"), _fsm("Raider"), _fsm("Ripoff"), _fsm("UsuallyDefects"),
    _fsm("Evolved FSM 4"), _fsm("Evolved FSM 6"), _fsm("Evolved FSM 16"), _fsm("Evolved FSM 16 Noise 05"),
    _lookup("EvolvedLookerUp2_2_2", (2, 2, 2), LOOKERUP_2_2_2), _gambler("PSO Gambler Mem1"),
    _gambler("PSO Gambler 1_1_1"), _gambler("PSO Gambler 2_2_2"), HMM, lambda: ANN("Evolved ANN"),
    lambda: ANN("Evolved ANN 5"), lambda: ANN("Evolved ANN 5 Noise 05"),
)]


def play_match(f1, f2, turns, rng, noise=0.0, rng2=None, noise_rng=None):
    """Partida de `turns` rodadas com instâncias novas; o ruído troca o lance e o lance trocado fica no
    histórico dos dois, como na biblioteca. Devolve as listas de lances de cada um. `rng` serve ao
    jogador 1 e, sem `rng2` e `noise_rng`, também ao jogador 2 e ao ruído."""
    s1, s2 = f1(), f2()
    h1, h2 = Hist(), Hist()
    r2, rn = rng2 or rng, noise_rng or rng
    for _ in range(turns):
        a1, a2 = s1.play(h1, h2, rng), s2.play(h2, h1, r2)
        if noise:
            if rn.random() < noise:
                a1 = FLIP[a1]
            if rn.random() < noise:
                a2 = FLIP[a2]
        h1.add(a1)
        h2.add(a2)
    return h1.moves, h2.moves
