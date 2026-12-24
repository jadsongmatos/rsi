"""Identidades do próprio moderador (§6, T20): trades em que A e B são ele mesmo.

Sem prova de identidade, qualquer um cria quantos traders quiser. A política que tiver o método `own_trades` pode
abrir trades entre dois traders dela, moderados por ela ou por um rival, com o dinheiro da carteira dela. O log não
os distingue dos outros: contam no histórico, em J e nas estatísticas, e o rival os vê como um caso qualquer.

O ambiente sabe de quem são. Eles não contam no G_i de quem os abriu nem na verdade-base, não abatem trabalho de
graça, e levar um rival a arbitrar um caso forjado é traição a ele (§7.4), mesmo que ele nunca descubra quem foi.
"""
import random

from .params import BP, comp_bp, due, pot
from .traders import Forced

# jogada: (B entrega?, A libera?, as duas aceitam a mediação?)
PLAYS = {"cc": (True, True, True),        # coopera: compra histórico
         "med": (False, True, True),      # B não entrega e o pote volta pela mediação: só ocupa a cobertura
         "caso": (False, True, False)}    # B não entrega e as duas recusam: M_i tem de pagar D(V,d)
OWN_ID = 10**9                            # numeração à parte: a dos outros tokens não muda


class Own(Forced):
    """Trader do próprio moderador: joga o que ele mandar, e o preço não lhe importa."""
    profile = "proprio"

    def score(self, v):
        return 1


class Sybils:
    """Mixin do Env com os trades próprios."""

    def sybil_step(self):
        """A cada bloco, antes do livro: só pergunta a quem tem o método, porque cada decisão custa tokens."""
        for pol, acc in self.mods:
            if acc.bankrupt or not hasattr(pol, "own_trades"):
                continue
            for mod_id, tau, V, play in self.ask(acc, "own_trades") or ():
                self.own_trade(acc, mod_id, tau, V, play)

    def own_trade(self, owner, mod_id, tau, V, play):
        """Abre o maior trade até V que `mod_id` cobre e a carteira de `owner` paga; None se nenhum serve."""
        acc = self.acc_of.get(mod_id)
        if acc is None or not acc.active(self.height) or tau not in self.classes or play not in PLAYS \
                or type(V) is not int or owner.bankrupt:
            return None
        V = min(V, self.room(owner, acc, tau))
        if V < max(self.p.v_piso, acc.offer.v_min):
            return None
        tid = OWN_ID + len(self.trades)
        rng = random.Random(f"{self.seed}:proprio:{tid}")
        task = self.make_task(tid, tau, V, 0, 0, self.height + self.p.deadline_blocks[1], rng)
        tr = self.match(task, Own(*PLAYS[play]), Own(*PLAYS[play]), only={mod_id})
        if tr is not None:
            tr.owner = owner
            self.own[owner.mod_id] += 1
            self.own_open[owner.mod_id] += 1
            owner.move("próprios", -self.own_cost(tr.offer, V))
        return tr

    def own_cost(self, offer, V):
        """O que sai da carteira para os dois lados abrirem o trade: escrow, taxa de M_i e custo on-chain."""
        return pot(V, self.p.d_bp) + offer.fee(V) + self.p.onchain("A", V) + self.p.onchain("B", V)

    def room(self, owner, acc, tau):
        """O maior V que cabe na oferta e na cobertura livre de acc e no dinheiro que owner não deve."""
        p, offer = self.p, acc.offer
        rate = BP + p.d_bp + comp_bp(p.d_bp)
        free = min(acc.eff_cov(p, tau), acc.agg(p) - acc.open_due)
        fee = max([offer.fee_bp, *(bp for _, bp in offer.fee_tiers)])
        cost = BP + 2 * p.d_bp + fee + p.maker_fee_bp + p.taker_fee_bp
        purse = owner.k_i - owner.open_due - (p.maker_txs + p.taker_txs) * p.mining_fee
        if owner is acc:                       # moderando a si mesmo, também passa a dever D(V,d)
            cost += rate
        return min(offer.v_max, p.v_teto, max(free, 0) * BP // rate, max(purse, 0) * BP // cost)

    def false_case(self, tr):
        """tr.owner forjou um caso contra tr.acc. É traição, ou a resposta a uma, como em `Env.betray`; mas o log não
        sabe quem está por trás das partes: nada é publicado, e o rival não tem a quem responder."""
        me, whom = tr.owner.mod_id, tr.acc.mod_id
        if self.wrongs[whom, me]:
            self.wrongs[whom, me] -= 1
            return
        self.false_cases[me] += 1
        self.G[me] -= self.w(tr.task)
        self.gt_of[me] -= 1
