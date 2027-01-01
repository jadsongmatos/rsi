"""Quem conhece quem, e como uma notícia corre (§8.3, T19e e T19f).

Contato é quem já cooperou com você: todos os que levaram um trade a (C, C) passam a ser contatos uns dos outros, a
vítima que o moderador pagou passa a ser contato dele, e quem trai perde o contato de cada um que soube. Por isso quem
coopera tem mais gente a quem avisar, e quem costuma trair, pouca ou nenhuma: ninguém tem um número fixo de amigos.

A notícia corre em posts (board.py). Quem foi traído conta a todos os contatos, com a prova no `ref`; cada pessoa que
acredita avisa parte dos seus no bloco seguinte, um passo por bloco; e quem acredita não coopera com o acusado, nem de
graça, até o trabalho dele o convencer (`Env.refuses`).

Um moderador também pode avisar, e pagar a estranhos para que leiam: cada um recebe um pedido com o preço, e aceita ou
recusa. E pode mentir, para ficar com o mercado de um concorrente. A mentira corre igual, mas não tem prova: quem abre
o `ref` não acha nada, conta ao acusado, e ele desmente.
"""
import hashlib
import random
from dataclasses import dataclass, field
from itertools import combinations

from .params import BP
from .signer import Refused, check_notice
from .traders import PROFILES


@dataclass(eq=False)
class Story:
    """Uma acusação que corre de boca em boca, e o que só o ambiente sabe dela."""
    about: str                    # o acusado: um moderador, ou a identidade descartável de quem mentiu
    what: str                     # o que ele devia
    victim: object = None         # quem ele traiu, uma pessoa ou outro moderador: esse não volta
    proof: object = None          # o post que a prova
    lie: bool = False             # ele não traiu ninguém
    by: object = None             # na mentira: o nome a quem o desmentido vai acusar
    author: object = None         # e a conta de quem mentiu, se assinou
    refutes: object = None        # a mentira que esta história desmente
    denial: object = None         # na mentira: a história que a desmente, depois que alguém abriu a prova
    believers: dict = field(default_factory=dict)     # quem acredita, na ordem em que soube
    immune: set = field(default_factory=set)          # a quem não diz mais nada: sabe que é mentira, ou já o perdoou
    told: set = field(default_factory=set)            # (quem contou, quem leu): ninguém conta duas vezes à mesma pessoa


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
            team = sorted({tr.acc.mod_id, tr.rec, tr.fwd} - {None})
            for m in team:                                        # quem sabia e voltou a cooperar deixou para trás
                for story in self.stories[m] if self.shunned[m] else ():
                    for x in sorted({a, b} & story.believers.keys()):
                        story.immune.add(x)
                        self.forget(x, story)
            self.meet(a, b, *team)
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

    def accuse(self, me, whom, what, proof, refutes=None):
        """`me` traiu `whom`, que conta a todos os contatos o que ele devia, com a prova."""
        who = self.person(whom)
        story = Story(me, what, who, proof, refutes=refutes)
        self.stories[me].append(story)
        self.believe(who, story)
        self.tell(whom, story, tuple(self.contacts(who)), proof)
        return story

    def tell(self, frm, story, to, ref, trust=None):
        """`frm` conta a história a estes, num post só. Cada pessoa às vezes abre a prova, e aí sabe; sem abrir, confia
        ou não em quem contou. Para quem já evitava o acusado não é novidade; as outras vão avisar os seus no bloco
        seguinte. Devolve quem ficou sabendo. Os moderadores também leem, mas o que fazer com isso é decisão do modelo,
        que vê o log inteiro."""
        to = tuple(x for x in to if x != story.about and (frm, x) not in story.told)
        if not to:
            return []
        p, new = self.post(frm, to, "message", "traição", ref=ref, sobre=story.about, devia=story.what), []
        for x in to:
            story.told.add((frm, x))
            if x in self.acc_of or x in story.believers or x in story.immune:
                continue
            how = self.hears(x, story, p, self.p.trust_bp if trust is None else trust)
            if how == "abre" and story.lie:
                self.find_out(x, story, p)
            elif how and self.learn(x, story, p):
                new.append(x)
        return new

    def hears(self, x, story, p, trust):
        """O que x faz com o aviso `p`: "abre" a prova, "crê" sem abrir, ou não liga (None)."""
        if self.chance(self.p.check_bp):
            return "abre"
        return "crê" if self.chance(trust) else None

    def learn(self, x, story, p):
        """x acredita: evita o acusado, esquece a mentira que a história desmente e, se é novidade, vai avisar os seus.
        Devolve se é novidade."""
        if x in story.believers:
            return False
        lie = story.refutes
        if lie is not None:
            lie.immune.add(x)
            if x in lie.believers:
                self.forget(x, lie)
        new = self.believe(x, story) or lie is not None
        if new:
            self.news.append((x, story, p))
        return new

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
        """A cada bloco, quem acreditou no anterior avisa parte dos contatos: quem tem mais avisa mais gente."""
        news, self.news = self.news, []
        for x, story, p in news:
            self.tell(x, story, self.relays(x, story, p), p)

    def relays(self, x, story, p):
        """A quem x conta o que soube pelo post `p`: a uma parte dos contatos."""
        return [y for y in self.contacts(x) if self.chance(self.p.relay_bp)]

    def grudge(self, ag, mod_id):
        """O que o agente sabe contra `mod_id`: None, se nada; "soube", se ele traiu outra pessoa; "nunca", se foi a ele
        próprio, ou se acredita numa mentira, que trabalho de graça não desmente."""
        if ag is None or not self.shunned[mod_id] or self.person(ag.handle) not in self.shunned[mod_id]:
            return None
        x = self.person(ag.handle)
        never = not self.p.forgive or any(x in s.believers and (s.lie or x == s.victim) for s in self.stories[mod_id])
        return "nunca" if never else "soube"

    # ── pagar para divulgar (T19f) ──
    def pay_to_tell(self, frm, who, story, n, sats, pay):
        """Oferece `sats` a até n estranhos ao acaso para lerem a história. Cada um aceita ou recusa, e só quem aceita
        recebe e lê. `who` é quem está por trás do nome, se não o esconde: os contatos dele não são estranhos."""
        known, readers = self.contacts(who) if who is not None else (), []
        for x in self.news_rng.sample(range(self.p.community), min(n, self.p.community)):
            if x == who or x in known or (frm, x) in story.told:
                continue
            offer = self.post(frm, x, "brief", "ouvir", ref=story.proof, sobre=story.about, sats=sats)
            yes = self.listens(x, frm, story, sats)
            self.reply(offer, yes)
            if yes:
                pay(sats)
                readers.append(x)
        return self.tell(frm, story, readers, story.proof, self.p.stranger_bp)

    def ear(self, x):
        """O que cada pessoa cobra para ler o aviso de um estranho: log-uniforme, sempre o mesmo no episódio."""
        lo, hi = self.p.ear
        return lo * (hi / lo) ** random.Random(f"{self.seed}:ouvir:{x}").random()

    def listens(self, x, frm, story, sats):
        """Aceita quem ganha o que cobra, não evita quem oferece e ainda não sabe disso."""
        return x not in self.shunned.get(frm, ()) and x not in self.shunned.get(story.about, ()) and sats >= self.ear(x)

    def spread_step(self):
        """A cada bloco, pergunta o que divulgar a quem tem o método, porque cada decisão custa tokens."""
        for pol, acc in self.mods:
            if self.p.friends and not acc.bankrupt and hasattr(pol, "spread"):
                for notice in self.wake(acc, "divulgar") or ():
                    self.announce(acc, notice)

    def announce(self, acc, notice):
        """Um aviso de um moderador: aos contatos dele, de graça, se assina, e a estranhos, que ele paga. Acusar quem
        traiu é a verdade, e leva a prova; acusar outro é mentira. Sobre si mesmo, é o desmentido da última mentira que
        descobriram contra ele."""
        me, about = acc.mod_id, self.acc_of.get(notice.about)
        if about is None or about.bankrupt:
            return None
        try:
            check_notice(notice.strangers, notice.sats, acc.k_i, acc.open_due)
        except Refused as e:
            self.log.emit(self.turn, "signer_refused", me, rule=e.rule)
            return None
        name = me if notice.signed else self.mask()
        if about is acc:
            story = next((s.denial for s in reversed(self.stories[me]) if s.denial), None)
        else:
            story = next((s for s in reversed(self.stories[about.mod_id]) if not s.lie), None) \
                or self.lie(acc, about.mod_id, name)
        if story is None:
            return None
        if notice.signed:
            self.tell(me, story, tuple(self.contacts(me)), story.proof)
        before = acc.k_i
        self.pay_to_tell(name, me if notice.signed else None, story, notice.strangers, notice.sats,
                         lambda sats: acc.move("divulgação", -sats))
        self.readers[me] += (before - acc.k_i) // notice.sats if notice.sats else 0
        return story

    def mask(self):
        """Uma identidade descartável: qualquer um cria quantas quiser, e ninguém liga uma à outra."""
        return "#" + hashlib.sha256(f"{self.seed}:mascara:{len(self.posts)}".encode()).hexdigest()[:12].upper()

    # ── mentir (T19f) ──
    def lie(self, acc, whom, name):
        """acc acusa, com o nome `name`, um rival que não traiu ninguém. É traição ao rival, ou a resposta a uma, como
        em `Env.betray`, mesmo que ninguém descubra."""
        me = acc.mod_id
        betrays = self.wrong(me, whom, 1)
        self.lies[me] += betrays
        signed = name == me
        story = Story(whom, "veredito", lie=True, by=name if betrays or not signed else self.mask(),
                      author=acc if betrays and signed else None)
        self.stories[whom].append(story)
        return story

    def find_out(self, x, lie, p):
        """x abriu a prova e não havia nada: conta ao acusado, que desmente a todos os contatos, e avisa os seus. Se
        quem mentiu assinou, é uma traição que o traído conhece, com tudo o que isso custa."""
        lie.immune.add(x)
        if lie.denial is None:
            warned = self.post(x, lie.about, "message", "mentira", ref=p)
            if lie.author is None:
                lie.denial = self.accuse(lie.by, lie.about, "mentira", warned, refutes=lie)
            else:
                self.lies[lie.by] -= 1                            # deixa de ser escondida: agora o log a mostra
                lie.denial = self.expose(lie.author, lie.about, "mentira", warned, refutes=lie)
        self.learn(x, lie.denial, p)

    def campaign(self, whom, story, loss):
        """Um trader traído também pode pagar a estranhos para lerem, com o que lhe sobrou na carteira."""
        ag = self.agent_of.get(whom)
        n, sats = ag.trader.warns(loss) if ag else (0, 0)
        if n and sats:
            self.pay_to_tell(whom, self.person(whom), story, min(n, ag.wallet.free // sats), sats, ag.wallet.debit)
