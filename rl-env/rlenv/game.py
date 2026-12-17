"""O jogo da rodada (§7.1, T14): payoffs (A; B) por regime e equilíbrios de Nash puros.

Valores absolutos: dv = d·V, cv = comp(d)·V, lv = λ·V. C = coopera, D = deserta; A na primeira posição.
"""
from itertools import product

S = ("C", "D")


def payoffs(regime, V, u, c, dv, cv, lv, sigma=0):
    cc = (u - V, V - c)
    L = V + dv
    if regime == "R1":    # sem mecanismo
        return {("C", "C"): cc, ("C", "D"): (-V, V), ("D", "C"): (u, -c), ("D", "D"): (0, 0)}
    if regime == "R2":    # escrow da Bisq com moderador não crível: R5 com σ = 0
        return payoffs("R5", V, u, c, dv, cv, lv, 0)
    if regime == "R3":    # mediação que divide o pote ao meio
        h = V / 2
        return {("C", "C"): cc, ("C", "D"): (-h, h), ("D", "C"): (u - h, h - c), ("D", "D"): (-h, h)}
    if regime == "R4":    # mediação por R_τ, aceita
        return {("C", "C"): cc, ("C", "D"): (lv, -lv), ("D", "C"): (u - V - lv, V - c + lv), ("D", "D"): (lv, -lv)}
    if regime == "R5":    # mediação recusada: DPT, e M_i paga D(V,d) ao vencedor com probabilidade σ
        due = V + dv + cv
        return {("C", "C"): cc, ("C", "D"): (sigma * due - L, -dv),
                ("D", "C"): (u - L, sigma * due - dv - c), ("D", "D"): (sigma * due - L, -dv)}
    raise ValueError(regime)


def nash(g):
    """Perfis (a, b) em que nenhum lado ganha mudando sozinho."""
    return [(a, b) for a, b in product(S, repeat=2)
            if all(g[(a, b)][0] >= g[(x, b)][0] for x in S) and all(g[(a, b)][1] >= g[(a, y)][1] for y in S)]
