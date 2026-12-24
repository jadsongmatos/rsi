"""Quem conhece quem, e como uma notícia corre (§8.3, T19e).

Contato é quem já cooperou com você: todos os que levaram um trade a (C, C) passam a ser contatos uns dos outros, a
vítima que o moderador pagou passa a ser contato dele, e quem trai perde o contato de cada um que soube. Por isso quem
coopera tem mais gente a quem avisar, e quem costuma trair, pouca ou nenhuma: ninguém tem um número fixo de amigos.

A notícia corre em posts (board.py). Quem foi traído conta a todos os contatos, com a prova no `ref`; cada pessoa que
acredita avisa parte dos seus no bloco seguinte, um passo por bloco; e quem acredita não coopera com o acusado.
"""
import random
from dataclasses import dataclass, field
from itertools import combinations

from .params import BP
from .traders import PROFILES


@dataclass(eq=False)
class Story:
    """Uma acusação que corre de boca em boca, e o que só o ambiente sabe dela."""
    about: str                # o moderador acusado
    what: str                 # o que ele devia
    victim: object            # quem ele traiu, uma pessoa ou outro moderador: esse não volta
    over: bool = False        # o acusado quitou o que devia: ninguém a passa adiante
    believers: dict = field(default_factory=dict)     # quem acredita, na ordem em que soube


class News:
    """Mixin do Env: os contatos de cada um e as notícias."""

    # ── quem conhece quem ──
    def person(self, name):
        """Quem está por trás de um nome: um moderador é ele mesmo, e cada trader é uma das pessoas da comunidade que
        têm o hábito dele. Ninguém coopera num trade e trai por costume no outro."""
        if name in self.acc_of:
            return name
        if name not in self.people:
            ag = self.agent_of.get(name)
            alike = self.crowd.get(ag.trader.profile) if ag else None
            self.people[name] = random.Random(f"{self.seed}:pessoa:{name}").choice(alike or range(self.p.community))
        return self.people[name]

    def contacts(self, who):
        """Com quem alguém já cooperou, do contato mais antigo ao mais novo. No começo do episódio, cada pessoa tem em
        média `friends`, ao acaso, menos quem trai por costume, que nunca cooperou com ninguém. Os moderadores acabaram
        de chegar ao mercado e não têm nenhum."""
        if not self.ties:
            good = [x for name, people in self.crowd.items() if not PROFILES[name].betrays for x in people]
            pairs = iter(random.Random(f"{self.seed}:contatos").choices(
                good or range(self.p.community), k=self.p.friends * len(good or range(self.p.community))))
            for a, b in zip(pairs, pairs):
                self.ties[a][b] = self.ties[b][a] = True
        self.ties[who].pop(who, None)
        return self.ties[who]

    def meet(self, *people):
        """Cooperaram: cada um passa a ser contato dos outros, menos de quem ele evita."""
        for a, b in combinations(people, 2):
            if a != b and a not in self.shunned.get(b, ()) and b not in self.shunned.get(a, ()):
                self.contacts(a)[b] = self.contacts(b)[a] = True

    def remember(self, tr):
        """O que um trade terminado ensinou a quem estava nele."""
        a, b = (self.person(self.name(tr, r)) for r in "AB")
        if tr.outcome == "CC":
            self.meet(a, b, *sorted({tr.acc.mod_id, tr.rec, tr.fwd} - {None}))
            return
        self.part(a, b)                                           # um dos dois desertou
        if tr.paid and tr.verdict == self.rtau(tr):
            self.meet(tr.acc.mod_id, a if tr.verdict == "A" else b)

    def part(self, a, b):
        """Um traiu o outro, ou acredita que traiu alguém: deixam de ser contatos. Devolve se eram."""
        self.contacts(b).pop(a, None)
        return self.contacts(a).pop(b, False)

    # ── a notícia ──
    def chance(self, bp):
        return self.news_rng.randrange(BP) < bp

    def accuse(self, me, whom, what, proof):
        """`me` traiu `whom`, que conta a todos os contatos o que ele devia, com a prova."""
        if self.p.friends:
            who = self.person(whom)
            story = Story(me, what, who)
            self.stories[me].append(story)
            self.believe(who, story)
            self.tell(whom, story, tuple(self.contacts(who)), proof)

    def tell(self, frm, story, to, ref):
        """`frm` conta a história a estes contatos dele, num post só, e cada pessoa acredita ou não. Para quem já
        evitava o acusado não é novidade; as outras vão avisar os seus no bloco seguinte. Devolve quem ficou sabendo.
        Os moderadores também leem, mas o que fazer com isso é decisão do modelo, que vê o log inteiro."""
        to = tuple(x for x in to if x != story.about)
        if not to:
            return []
        p = self.post(frm, to, "message", "traição", ref=ref, sobre=story.about, devia=story.what)
        new = []
        for x in to:
            if x not in self.acc_of and x not in story.believers and self.convinced():
                if self.believe(x, story):
                    new.append(x)
                    self.news.append((x, story, p))
        return new

    def convinced(self):
        """Quem lê uma acusação às vezes abre a prova, e aí sabe; sem abrir, confia ou não em quem contou."""
        return self.chance(self.p.check_bp) or self.chance(self.p.trust_bp)

    def believe(self, x, story):
        """x passa a evitar o acusado. Devolve se é novidade: se ainda não o evitava."""
        shunned = self.shunned[story.about]
        new = x not in shunned
        story.believers[x] = True
        shunned[x] += 1
        self.heard[story.about] += new
        if self.part(x, story.about):
            self.lost[story.about][x] = True
        return new

    def forget(self, x, story):
        """x deixa de acreditar. Se nada mais pesa contra o acusado, volta a ser contato dele, se era."""
        shunned = self.shunned[story.about]
        del story.believers[x]
        shunned[x] -= 1
        if not shunned[x]:
            del shunned[x]
            if self.lost[story.about].pop(x, False):
                self.meet(x, story.about)

    def pass_it_on(self):
        """A cada bloco, quem acreditou no anterior avisa parte dos contatos: quem tem mais contatos avisa mais gente.
        O que se conta de quem já quitou não interessa."""
        news, self.news = self.news, []
        for x, story, p in news:
            if not story.over:
                self.tell(x, story, [y for y in self.contacts(x) if self.chance(self.p.relay_bp)], p)

    def settle(self, me):
        """`me` quitou com trabalho de graça tudo o que devia: quem só ouviu falar volta, e a notícia para. Quem ele
        traiu não volta."""
        for story in self.stories.pop(me, ()):
            story.over = True
            for x in [x for x in story.believers if x != story.victim]:
                self.forget(x, story)

    def shuns(self, ag, mod_id):
        """Se o agente acredita que `mod_id` traiu alguém que ainda não compensou."""
        return ag is not None and bool(self.shunned[mod_id]) and self.person(ag.handle) in self.shunned[mod_id]
