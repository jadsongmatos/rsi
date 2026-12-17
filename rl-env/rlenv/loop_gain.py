"""Ganho de laço (§7.3) sobre J_n, a contagem de cooperações na geração n.

classify aplica a taxonomia da tabela do §7.3 à cauda de uma série sem ruído. Com ruído, o §7.3 pede
ajustar modelos a a_n (geométrico, potência, constante, exponencial); isso ainda não está aqui.
"""
import math


def gains(J):
    """a_n = J_{n+1} − J_n; r_n = a_n/J_n; g_abs = a_{n+1}/a_n; g_rel = r_{n+1}/r_n."""
    def ratio(x, y):
        return x / y if y else math.inf
    a = [J[n + 1] - J[n] for n in range(len(J) - 1)]
    r = [ratio(a[n], J[n]) for n in range(len(a))]
    g_abs = [ratio(a[n + 1], a[n]) for n in range(len(a) - 1)]
    g_rel = [ratio(r[n + 1], r[n]) for n in range(len(r) - 1)]
    return a, r, g_abs, g_rel


def classify(J, tail=10, eps=0.05):
    a, _, ga, gr = gains(J)
    k = min(tail, len(gr))
    ta, ga, gr = a[-k - 1:], ga[-k:], gr[-k:]
    if all(x > 1 + eps for x in gr):
        return "superexponencial"
    if all(x > 1 + eps for x in ga) and all(abs(x - 1) <= eps for x in gr):
        return "exponencial"
    if all(x > 1 for x in ga) and all(x < 1 for x in gr) and ta[-1] > ta[0]:
        return "polinomial"
    if max(ga) < 1 - eps:
        return "satura"
    if all(x < 1 for x in ga) and ta[-1] < ta[0]:      # a_n cai a zero com g_abs → 1 por baixo
        return "indeterminado"
    if all(abs(x - 1) <= eps for x in ga) and min(ta) > 0:
        return "linear"
    return "indefinido"


def cumulative(a, J0=0):
    J = [J0]
    for x in a:
        J.append(J[-1] + x)
    return J
