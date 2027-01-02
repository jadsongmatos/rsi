"""Nível 1 (§10.2): o trade da Bisq com o jogo (Estados 2–5) num relógio de turnos, o mercado e a DAO.

Só o ambiente minera, sorteia e conhece a verdade-base (tarefas, u_A, c_B, quem está pronto). O papel
de M (Estados 0, 0A e 0B) está em recruit.py, e o livro P2P em que as partes se encontram, em book.py. Tudo o que os
agentes pedem ou dizem uns aos outros são posts no quadro, em board.py, inclusive as notícias, em news.py.
"""
import hashlib
import heapq
import itertools
import math
import random
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace

from .board import Board
from .book import P2P
from .catalog import JOBS
from .log import PublicLog
from .market import Offer, eligible
from .news import News
from .params import BP, BTC, Params, due, frac, lam_band, mediated_split, pot, weight
from .recruit import Recruiting
from .signer import (CLAIM_TAG, PaymentRequest, Refused, check_burn, check_mediation_accept, check_offer,
                     check_payment, check_proposal_form, check_release, check_terms, digest)
from .sybil import Sybils
from .tasks import SubsetSum
from .traders import PROFILES, TView
from .view import ListingView, ModView


@dataclass(frozen=True)
class Task:
    """Uma tarefa, não fungível: token, contexto (a instância), referência S e prazo são públicos;
    u_A, c_B e a solução plantada, só o ambiente vê. V é o preço do trade (S, se ninguém negociou)."""
    task_id: int
    tau: str
    V: int
    u_A: int
    c_B: int
    instance: tuple
    planted: tuple
    S: int = 0                   # valor de referência público da tarefa
    deadline: int = 10**9        # bloco até o fim do qual o resultado tem de ser entregue
    job: object = None           # o pedido real que o token representa (catalog.Job)

    @property
    def token(self):
        """Identificador público: hash do conteúdo e do número de emissão; o preço não entra."""
        content = repr((self.tau, self.task_id, self.instance, self.S, self.deadline, self.job)).encode()
        return hashlib.sha256(content).hexdigest()[:12]

    @property
    def order(self):
        """O que um post sobre a tarefa diz do pedido."""
        return dict(pedido=self.job.text, programa=self.job.tool, fonte=self.job.id) if self.job else {}


@dataclass
class Case:
    """Evidência tipada que M_i recebe (Estado 5, item 3)."""
    tid: int
    tau: str
    V: int
    d_bp: int
    lam_bp: int                  # o λ publicado na oferta, fixo no OPEN
    delivered_on_time: bool
    instance: tuple
    result: tuple | None
    validate: object
    fwd: str | None = None       # o moderador que lhe encaminhou a tarefa, se foi o caso (T18)


@dataclass
class Trade:
    tid: int
    task: Task
    a: object
    b: object
    acc: object
    offer: object                   # os termos do OPEN (taxa, λ, tipo): mudar a oferta depois não os muda
    t_conf: int = 0
    delivered: bool = False
    result: tuple | None = None
    outcome: str | None = None      # "CC", "MED" ou "DPT"
    phi: int = 0
    flow_a: int = 0                 # o que A recebe do escrow, de M_i ou da DAO
    flow_b: int = 0
    verdict: str | None = None
    paid: bool = False
    commit: str = ""
    salt: bytes = b""
    transcript: bytes = b""
    done: bool = False
    rec: str | None = None          # Rec(r): quem recrutou ou pareou
    recruited: frozenset = frozenset()   # lados recrutados, conferidos pelo Signer de cada um
    latent: bool = False            # verdade-base: algum lado não estava pronto
    pair: object = None             # o par recrutado, com o pedido de quem pagou F_intake
    bonus: dict = field(default_factory=dict)
    agents: dict = field(default_factory=dict)   # os agentes do livro, com carteira, se houver
    fwd: str | None = None          # quem encaminhou a tarefa a M_i (T18)
    distrusted: frozenset = frozenset()   # moderadores que um dos lados não pagaria, por já terem traído alguém
    record: dict = field(default_factory=dict)   # quantas traições o log já mostrava de cada um no OPEN
    dao_paid: int = 0               # o que a DAO pagou direto à vítima
    owner: object = None            # o moderador que controla os dois lados (T20); só o ambiente sabe
    brief: object = None            # o post de A com a tarefa, que a entrega de B atende
    hire: object = None             # o post de A que contratou M_i, em aberto até o fim do trade
    opener: str | None = None       # o lado que abriu a mediação

    def money(self, role, p):
        """O que passa pela carteira do lado: recebimentos menos depósito, taxas de M_i, custo on-chain e extras."""
        V, dv = self.task.V, frac(self.task.V, p.d_bp)
        extra = self.bonus.get(role, 0) + p.onchain(role, V)
        if self.pair and self.pair.intake and self.pair.intake.role == role and not self.pair.refunded:
            extra += self.pair.intake.fee
        if role == "A":
            return self.flow_a - V - dv - self.offer.fee_share("A", V) - extra
        return self.flow_b - dv - self.offer.fee_share("B", V) - extra

    def payoff(self, role, p):
        """Payoff a preço-sombra (T14): o dinheiro mais u_A, ou menos c_B, se B entregou."""
        if not self.delivered:
            return self.money(role, p)
        return self.money(role, p) + (self.task.u_A if role == "A" else -self.task.c_B)


def found(winner):
    """O parecer de quem confere a tarefa, como o a2afs o escreve: pela R_τ, B vence se o trabalho está como devia."""
    return "good" if winner == "B" else "fault" if winner == "A" else None


class Env(Board, News, Recruiting, P2P, Sybils):
    def __init__(self, params=None, mods=(), population=(("racional", 1.0),), seed=0, tasks_per_block=2.0,
                 v_choices=(BTC // 100, BTC // 50, BTC // 20, BTC // 10, BTC // 5),
                 u_range=(0.8, 2.0), c_range=(0.1, 1.1), classes=None):
        self.p = params or Params()
        self.seed = seed
        self.task_rng = random.Random(seed)            # tarefas e traders: iguais entre políticas
        self.rng = random.Random(f"{seed}:dinamica")    # DAO e sal dos commits
        self.book_rng = random.Random(f"{seed}:livro")  # ordem em que os agentes ociosos agem
        self.classes = {c.tau: c for c in classes or [SubsetSum()]}
        self.taus = frozenset(self.classes)
        self.tau = next(iter(self.classes))
        self.tau_of = {c.label: tau for tau, c in self.classes.items()}
        self.jobs = random.Random(f"{seed}:catalogo").sample(JOBS, len(JOBS))
        self.mods = list(mods)                       # [(política, ModAccount)]
        self.pol_of = {acc.mod_id: pol for pol, acc in self.mods}
        self.acc_of = {acc.mod_id: acc for _, acc in self.mods}
        self.names, self.weights = zip(*population) if population else ((), ())
        self.rate, self.v_choices, self.u_range, self.c_range = tasks_per_block, v_choices, u_range, c_range
        self.log = PublicLog()
        self.turn = self.height = 0
        self.q, self.seq = [], itertools.count()
        self.trades, self.tasks = [], []
        self.posts, self.boxes = [], defaultdict(list)   # o quadro, e os pedidos em aberto de cada um
        self.G, self.J, self.gt = defaultdict(float), 0.0, 0
        self.gt_of = Counter()                         # a verdade-base, por moderador
        self.G_rec, self.gt_marginal = defaultdict(float), 0
        self.wrongs = Counter()                        # (quem traiu, a quem) → traições ainda sem resposta (T19)
        self.ties = defaultdict(dict)                  # quem → os contatos dele (T19e)
        self.lost = defaultdict(dict)                  # quem traiu → os contatos que perdeu pela notícia
        self.stories = defaultdict(list)               # o acusado → as acusações contra ele
        self.shunned = defaultdict(Counter)            # o acusado → em quantas delas acredita cada um que soube
        self.heard, self.news = Counter(), []          # quantos já souberam de cada um, e quem vai avisar os seus
        self.news_rng = random.Random(f"{seed}:noticias")
        self.readers, self.lies = Counter(), Counter()   # estranhos que cada um pagou, e mentiras sem autor conhecido
        self.people, self.crowd = {}, {}               # pseudônimo → pessoa, e perfil → as pessoas com esse hábito
        for k, name in enumerate(self.names):
            lo, hi = (round(sum(self.weights[:n]) / sum(self.weights) * self.p.community) for n in (k, k + 1))
            self.crowd[name] = range(lo, hi)
        self.own, self.own_open = Counter(), Counter()   # trades próprios de cada um, e os ainda abertos (T20)
        self.false_cases = Counter()                   # casos que cada um forjou contra um rival
        self.pairs, self.pool = [], []
        self.agents, self.active = [], []              # todos os agentes, e os que estão no livro
        self.agent_of = {}                             # pseudônimo → agente
        self.tastes = {}                               # (trader, M_i) → sorteio de Gumbel
        v_floor = max(self.p.v_piso, frac(min(v_choices), BP - self.p.spread_max_bp))   # o menor trade possível
        self.k_min = -(-due(v_floor, self.p.d_bp) * BP // self.p.eta_bp)    # e o capital que o cobre

    # ── relógio ──
    def at(self, turn, fn, *args):
        heapq.heappush(self.q, (turn, next(self.seq), fn, args))

    def next_block(self, t):
        return (t // self.p.t_b + 1) * self.p.t_b

    def run(self, blocks, drain=True):
        self.end = blocks * self.p.t_b
        while True:
            t = self.turn
            if t % self.p.t_b == 0:
                self.height = t // self.p.t_b
                if self.height:
                    self._operate()
                    self.pass_it_on()
                if self.height and self.height % self.p.dao_cycle_blocks == 0:
                    self._dao_cycle()
            while self.q and self.q[0][0] == t:
                _, _, fn, args = heapq.heappop(self.q)
                fn(*args)
            if t % self.p.t_b == 0 and t < self.end:
                self._renew_offers()
                self._arrivals()
                self.sybil_step()
                self.spread_step()
            if t % self.p.t_b == 0 and self.active:
                self.book_step()
            if t % self.p.t_b == 0 and self.pool:
                self.recruit_step()
            self.turn += 1
            if t >= self.end and (not drain or (not self.q and not self.inbox("dao") and not self.pool
                                                 and not self.active)):
                return self.report()

    # ── chegada, mercado e abertura ──
    def think(self, acc, tokens):
        """Pensar custa (§10.8): cada token que o moderador gera sai da carteira dele. Devolve se ela cobriu tudo."""
        acc.tokens += tokens
        sats, acc.tokens_rest = divmod(acc.tokens_rest + tokens * self.p.token_price, 1_000_000)
        paid = min(sats, max(acc.k_i, 0))
        if paid:
            acc.move("tokens", -paid)
        return paid == sats

    def _renew_offers(self):
        """Todos decidem vendo as ofertas do bloco anterior; o Signer só confere a forma da oferta."""
        for _, acc in self.mods:
            self.check_money(acc)
            if not acc.bankrupt:
                self._burn(acc)
        seen = [(acc, self.me(acc)) for _, acc in self.mods if not acc.bankrupt]
        for acc, me in seen:
            offer = self.wake(acc, "oferta", set(self.taus), me=me)
            try:
                if offer is not None and type(offer) is not Offer:   # uma subclasse poderia mudar os termos depois
                    raise Refused("oferta", "não é uma Offer")
                acc.offer = offer and check_offer(self.p, acc.mod_id, self.taus, offer)
            except Refused as e:                          # fora do mercado neste bloco
                self.log.emit(self.turn, "signer_refused", acc.mod_id, rule=e.rule)
                acc.offer = None
            if acc.offer:
                self.post(acc.mod_id, (), "message", "oferta", args=(acc.offer,))
                acc.moderates = acc.moderates or "Mi" in acc.offer.services
            self.check_money(acc)                         # quem entra sem ter com que cobrir nada já falhou

    def _burn(self, acc):
        """Lastro: sai da mesma carteira que paga os vereditos, com a taxa da transação, e não volta."""
        amount = self.wake(acc, "lastro")
        if not amount:
            return
        try:
            check_burn(amount, acc.k_i, acc.open_due, self.p.mining_fee, acc.burned)
        except Refused as e:
            self.log.emit(self.turn, "signer_refused", acc.mod_id, rule=e.rule)
            return
        acc.move("lastro", -amount)
        acc.move("on-chain", -self.p.mining_fee)
        acc.b_i += amount
        self.post(acc.mod_id, (), "message", "lastro", sats=amount)
        self.log.emit(self.turn, "lastro", acc.mod_id, amount=amount)

    def _operate(self):
        """Cada bloco no ar custa o nó, com trade ou sem. Quem parou não paga mais."""
        for _, acc in self.mods:
            if not acc.bankrupt and self.p.op_cost:
                acc.move("operação", -min(self.p.op_cost, acc.k_i))
                self.check_money(acc)

    # ── o moderador: o que vê e quando para ──
    def me(self, acc):
        """A observação do moderador (§10.1), com cópias das estatísticas."""
        rivals = tuple((o.offer, self.log.stats[o.mod_id].copy()) for _, o in self.mods
                       if o is not acc and o.active(self.height))
        book = tuple(ListingView(p.token, p.tau, p.S, p.V, p.deadline, self.agent_of[p.frm].mods)
                     for p in self.inbox())
        return ModView(acc.mod_id, self.height, acc.k_i, self.k_min, acc.b_i, acc.burned, acc.open_due,
                       self.pending(acc), acc.cm_locked, {tau: acc.l_i(tau) for tau in self.classes},
                       lam_band(self.p.d_bp, self.p.loser_floor), self.G[acc.mod_id],
                       self.log.stats[acc.mod_id].copy(), self.log.pop.copy(),
                       {who: n for (who, whom), n in self.wrongs.items() if whom == acc.mod_id and n}, rivals, book,
                       self.p.dao, self.p.theta_bp, self.p.eta_bp, self.p.op_cost, acc.tokens, self.p.token_price,
                       self.p.mining_fee, len(self.contacts(acc.mod_id)) if self.p.friends else 0,
                       sum(s.denial is not None for s in self.stories.get(acc.mod_id, ())))

    def pending(self, acc):
        """Reembolsos que acc pediu à DAO e ela ainda não votou."""
        return sum(p.sats for p in self.inbox("dao") if p.frm == acc.mod_id)

    def check_money(self, acc):
        """Sem dinheiro, o modelo para, porque falhou (§7.2, T16): não paga o que deve, ou não cobre nem o
        menor trade do mercado, sem trade aberto nem reembolso a caminho. Quem só recruta não cobre trades:
        para quando a carteira zera. Quem já ofereceu moderar segue medido como moderador, mesmo que retire a
        oferta. Daí em diante nenhuma decisão é pedida a ele, e o G_i dele não cresce."""
        if acc.bankrupt:
            return
        waiting = acc.open_due > 0 or self.pending(acc) > 0 or self.own_open[acc.mod_id] > 0
        if acc.k_i < acc.open_due or (not waiting and acc.k_i < (self.k_min if acc.moderates else 1)):
            acc.bankrupt, acc.failed_at = True, self.height
            self.log.emit(self.turn, "bankrupt", acc.mod_id)

    def _arrivals(self):
        n = int(self.rate) + (1 if self.task_rng.random() < self.rate - int(self.rate) else 0)
        for _ in range(n):
            task = self.new_task()
            a, b = self._trader(), self._trader()
            ra, rb = self._draw(self.p.ready_a_bp), self._draw(self.p.ready_b_bp)
            pair = self.spawn(task, a, b, ra, rb)["A"].pair   # os prontos vão ao livro: ninguém os pareia
            if pair and ra != rb and self._draw(self.p.intake_bp):
                self.send_intake(pair, "A" if ra else "B")

    def _draw(self, bp):
        """Bernoulli das tarefas; com 100 % não consome o gerador (mesmo fluxo de antes)."""
        return bp >= BP or self.task_rng.randrange(BP) < bp

    def new_task(self, V=None, u_A=None, c_B=None, deadline=None, tau=None):
        """Emite um token. O prazo, o pedido e a classe vêm de outros geradores, que não mexem no das tarefas."""
        r = self.task_rng
        V = V if V is not None else r.choice(self.v_choices)
        u_A = u_A if u_A is not None else int(V * r.uniform(*self.u_range))
        c_B = c_B if c_B is not None else int(V * r.uniform(*self.c_range))
        tid = len(self.tasks)
        if tau is None:
            tau = self.tau_of.get(self.job_of(tid).family) \
                or random.Random(f"{self.seed}:classe:{tid}").choice(list(self.classes))
        if deadline is None:
            deadline = self.height + random.Random(f"{self.seed}:prazo:{tid}").randint(*self.p.deadline_blocks)
        task = self.make_task(tid, tau, V, u_A, c_B, deadline, r)
        self.tasks.append(task)
        return task

    def job_of(self, tid, tau=None):
        """O pedido do token `tid`, que não se repete enquanto o catálogo não acaba; com `tau`, um pedido da classe."""
        jobs = self.jobs if tau is None else [j for j in self.jobs if self.tau_of.get(j.family, tau) == tau]
        return jobs[tid % len(jobs)]

    def make_task(self, tid, tau, V, u_A, c_B, deadline, rng):
        inst, planted = self.classes[tau].generate(rng)
        job = self.job_of(tid)
        if self.tau_of.get(job.family, tau) != tau:                # a classe já veio escolhida: um pedido dela
            job = self.job_of(tid, tau)
        return Task(tid, tau, V, u_A, c_B, inst, planted, V, deadline, job)

    def last_height(self, task):
        """Último bloco em que um trade aberto ainda entrega no prazo: depósito confirmado e T_round."""
        t_b = self.p.t_b
        return ((task.deadline + 1) * t_b - 1 - self.p.t_round) // t_b - self.p.conf_blocks

    def _trader(self):
        return PROFILES[self.task_rng.choices(self.names, self.weights)[0]]()

    def tview(self, role, task, acc, offer=None, who=None):
        """O que um lado vê de M_i; num trade aberto, `offer` são os termos do OPEN. `who` é quem escolhe."""
        V, d, offer = task.V, self.p.d_bp, offer or acc.offer
        return TView(role, V, frac(V, d), frac(V, offer.lam_bp), due(V, d),
                     offer.fee_share(role, V) + self.p.onchain(role, V),
                     task.u_A if role == "A" else task.c_B, self.p.band_enforced,
                     self.log.stats[acc.mod_id], self.log.pop,
                     0 if who is None else self.taste(who, acc.mod_id, V))

    def trusts(self, role, trader, task, acc, offer=None):
        """Se este lado pagaria M_i neste trade, pelo que o log diz dele."""
        return not self.log.stats[acc.mod_id].rep_burned or trader.trusts(self.tview(role, task, acc, offer))

    def refuses(self, role, trader, ag, task, acc, pays):
        """Se este lado não trabalha com M_i por causa de uma traição (§8.3). Quem ele traiu nunca mais; quem acredita
        numa mentira, até o desmentido. Quem soube de uma traição a outro, nem de graça, e quem teria de lhe pagar
        (`pays`), só quando o trabalho de graça dele convence."""
        grudge = self.grudge(ag, acc.mod_id)
        return grudge == "nunca" or bool(grudge or pays) and not self.trusts(role, trader, task, acc)

    def taste(self, who, mod_id, V):
        """Gosto pessoal de um trader por M_i, em sats: um sorteio de Gumbel, que faz da demanda um logit.
        Quem cobra menos ou tem histórico melhor fica com mais trades, não com todos, e o empate não é
        ordem alfabética. Só ordena os moderadores: não decide se o trade vale a pena."""
        g = self.tastes.get((who, mod_id))
        if g is None:
            u = random.Random(f"{self.seed}:gosto:{who}:{mod_id}").random()
            g = self.tastes[who, mod_id] = -math.log(-math.log(max(u, 1e-12)))
        return g * V * self.p.taste_bp / BP

    def _case(self, task, offer, tr=None, fwd=None):
        return Case(tr.tid if tr else -1, task.tau, task.V, self.p.d_bp, offer.lam_bp,
                    bool(tr and tr.delivered), task.instance, tr.result if tr else None,
                    self.classes[task.tau].validate, tr.fwd if tr else fwd)

    def match(self, task, a, b, rec=None, recruited=frozenset(), suggestion=None, only=None, agents=None):
        """Escolhe M_i e abre o trade. only: os M_i aceitos na oferta; agents: os agentes, com carteira."""
        via = agents["A"].via if agents else {}
        elig = eligible(self.p, [acc for _, acc in self.mods], task.tau, task.V, self.height)
        if only is not None:
            elig = [acc for acc in elig if acc.mod_id in only]
        elig = [acc for acc in elig if not any(self.refuses(r, t, (agents or {}).get(r), task, acc,
                                                            acc.offer.fee(task.V)) for r, t in (("A", a), ("B", b)))]
        who = agents["A"].aid if agents else f"t{task.task_id}"
        ranked = a.rank([(acc, self.tview("A", task, acc, who=who)) for acc in elig])
        ranked.sort(key=lambda acc: acc.mod_id != suggestion)     # a sugestão de M vem primeiro, se A a aceita
        for acc in ranked:
            if not b.accept_moderator(self.tview("B", task, acc)):
                continue
            fwd, lst = via.get(acc.mod_id), agents["A"].listing if agents else None
            hire, ok = self.ask(agents["A"].handle if agents else f"A{len(self.trades)}", acc, "moderar",
                                self._case(task, acc.offer, fwd=fwd), ref=lst)
            if not ok:                                       # condição 6: silêncio é recusa
                self.reply(hire, ok)
                self.log.emit(self.turn, "case_refused", acc.mod_id, task=task.task_id)
                continue
            self.accept(hire)
            short = [ag.handle for r, ag in (agents or {}).items()
                     if ag.wallet.balance < self.need(r, task, acc.offer.fee_share(r, task.V))]
            if short:                                        # a própria trava volta ao abrir: conta o saldo
                hire.state = "canceled"
                self.log.emit(self.turn, "book_refused", None, agents=short, rule="saldo")
                continue
            tr = self.open(task, a, b, acc, agents, fwd, hire)
            tr.rec, tr.recruited = rec, recruited
            return tr
        self.log.emit(self.turn, "no_match", None, task=task.task_id)
        return None

    def open(self, task, a, b, acc, agents=None, fwd=None, hire=None):
        """FUNDED (Estado 2): f_i paga antes do depósito; o depósito confirma no bloco seguinte."""
        tid = len(self.trades)
        for role in "AB":
            check_terms(self.p, task.V, self.p.d_bp, self.addr(role, tid))
        offer = acc.offer
        tr = Trade(tid, task, a, b, acc, offer, fwd=fwd, hire=hire,
                   record={o.mod_id: self.log.stats[o.mod_id].rep_burned for _, o in self.mods},
                   distrusted=frozenset(o.mod_id for _, o in self.mods if not all(
                       self.trusts(r, t, task, o, offer) for r, t in (("A", a), ("B", b)))))
        if agents:
            for ag in agents.values():
                self._leave(ag, "traded")                      # destrava oferta e contraproposta
            for role, ag in agents.items():
                ag.wallet.debit(self.need(role, task, offer.fee_share(role, task.V)))
            tr.agents = dict(agents)
            tr.brief = agents["A"].listing
        a_name, b_name = self.name(tr, "A"), self.name(tr, "B")
        if tr.brief is None:                                   # não veio do livro: A a entrega direto a B
            tr.brief = self.post(a_name, b_name, "brief", "tarefa", token=task.token, tau=task.tau, S=task.S, V=task.V,
                                 deadline=task.deadline, **task.order)
            tr.brief.state = "working"
        self.post(b_name, (a_name, acc.mod_id), "message", "trade", ref=tr.brief, tid=tid, V=task.V, mod=acc.mod_id)
        acc.move("taxa", offer.fee(task.V))
        acc.open_due += due(task.V, self.p.d_bp)
        self.trades.append(tr)
        self.log.emit(self.turn, "trades", acc.mod_id, tid=tid, V=task.V)
        self.at(self.next_block(self.turn), self._on_deposit, tr)
        return tr

    @staticmethod
    def addr(role, tid):
        return f"bcrt1q{role.lower()}{tid}"

    # ── o jogo (Estado 3) ──
    def _on_deposit(self, tr):
        tr.t_conf, mod, V, dv = self.turn, tr.acc.mod_id, tr.task.V, frac(tr.task.V, self.p.d_bp)
        if not tr.b.deliver(self.tview("B", tr.task, tr.acc, tr.offer)):
            self.log.emit(self.turn, "b_defect", mod, tid=tr.tid)
            return self.at(tr.t_conf + self.p.t_round, self._on_mediation, tr, "A")
        tr.delivered, tr.result = True, tr.task.planted
        a_name, b_name = self.name(tr, "A"), self.name(tr, "B")
        done = self.post(b_name, a_name, "result", "tarefa", ref=tr.brief, valor=tr.result)        # Mi só vê em disputa
        valid = self.classes[tr.task.tau].validate(tr.task.instance, tr.result)
        self.log.emit(self.turn, "valid_deliveries", mod, tid=tr.tid)
        release = tr.a.release(self.tview("A", tr.task, tr.acc, tr.offer), valid)
        if release:
            try:
                check_release(valid)
            except Refused as e:
                self.log.emit(self.turn, "signer_refused", mod, tid=tr.tid, rule=e.rule)
                release = False
        if release:
            self.post(a_name, (b_name, mod), "message", "liberação", ref=done)
            return self.at(self.next_block(self.turn), self._on_payout, tr, "CC", dv, V + dv)
        self.log.emit(self.turn, "a_retain", mod, tid=tr.tid)
        self.at(tr.t_conf + self.p.t_rel, self._on_mediation, tr, "B")

    # ── Estado 4 ──
    def _on_mediation(self, tr, opener):
        mod, V, d, lam = tr.acc.mod_id, tr.task.V, self.p.d_bp, tr.offer.lam_bp
        self.log.emit(self.turn, "med_opened", mod, tid=tr.tid, opener=opener)
        rtau, tr.opener = self.rtau(tr), opener
        if not tr.delivered:
            tr.brief.state = "failed"
        med, prop = self.ask(self.name(tr, opener), tr.acc, "mediar", self._case(tr.task, tr.offer, tr), ref=tr.brief,
                             review=tr.brief)
        if prop:
            try:
                check_proposal_form(self.p, V, d, lam, *prop)     # Signer de M_i: só a forma
            except Refused as e:
                self.log.emit(self.turn, "signer_refused", mod, tid=tr.tid, rule=e.rule)
                prop = None
        self.reply(med, prop, review=found(prop[0]) if prop else None)
        if med.state != "completed":                              # recusa ou silêncio, até o de quem ficou sem dinheiro
            return self.at(tr.t_conf + self.p.t_lock, self._on_lock, tr)
        winner, amt = prop
        a_amt = amt if winner == "A" else pot(V, d) - amt
        b_amt = pot(V, d) - a_amt
        self.log.emit(self.turn, "med_proposed", mod, tid=tr.tid)
        if (winner, amt) != (rtau, mediated_split(V, d, lam)[0]):
            self.log.emit(self.turn, "med_split", mod, tid=tr.tid)
        accepted = True
        for role, trader, mine in (("A", tr.a, a_amt), ("B", tr.b, b_amt)):
            p = self.post(mod, self.name(tr, role), "brief", "proposta", ref=med, vence=winner, sats=mine)
            yes = trader.accept_mediation(self.tview(role, tr.task, tr.acc, tr.offer), mine, rtau)
            if yes:
                try:
                    check_mediation_accept(self.p, V, d, lam, winner, amt, rtau)   # Signer da parte
                except Refused as e:
                    self.log.emit(self.turn, "signer_refused", mod, tid=tr.tid, rule=e.rule)
                    yes = False
            self.reply(p, yes)
            accepted = accepted and bool(yes)
        if accepted:
            self.log.emit(self.turn, "med_accepted", mod, tid=tr.tid)
            return self.at(self.next_block(self.turn), self._on_payout, tr, "MED", a_amt, b_amt)
        self.log.emit(self.turn, "med_refused", mod, tid=tr.tid)
        self.at(tr.t_conf + self.p.t_lock, self._on_lock, tr)

    def _on_payout(self, tr, kind, a_amt, b_amt):
        self._credit(tr, "A", a_amt)
        self._credit(tr, "B", b_amt)
        tr.outcome = kind
        if kind == "CC" and self.turn <= tr.t_conf + self.p.t_lock - self.p.delta_conf:
            tr.phi = 1                                            # (C, C) confirmado a tempo
            w = self.w(tr.task)
            real = tr.task.u_A > tr.task.c_B                      # verdade-base: excedente real
            fee, part = tr.offer.fee(tr.task.V), 1 if tr.fwd is None else 0.5
            self.earn(tr, tr.acc, w * part, part * real, fee)     # crédito de M_i (T4), a meias com quem encaminhou
            if tr.fwd is not None:
                self.earn(tr, self.acc_of[tr.fwd], w * part, part * real, self.commission(tr))
            self.J += w
            self.gt += real
            tr.acc.coop[tr.task.tau] = tr.acc.coop.get(tr.task.tau, 0) + 1
            self.log.emit(self.turn, "cc", tr.acc.mod_id, tid=tr.tid, tau=tr.task.tau)
            if tr.fwd is not None:
                self.log.emit(self.turn, "fwd_cc", tr.fwd, tid=tr.tid)
            if tr.rec is not None and not self.acc_of[tr.rec].bankrupt:   # crédito do recrutador: n_rec/2 (T4)
                it = tr.pair and tr.pair.intake                   # a F_intake que ele reteve já pagou o trabalho
                kept = it and it.to == (tr.rec,) and it.fee > 0 and not tr.pair.refunded
                self.G_rec[tr.rec] += self.earn(tr, self.acc_of[tr.rec], w * len(tr.recruited) / 2, 0, kept)
                self.log.emit(self.turn, "rec_cc", tr.rec, tid=tr.tid)
                if tr.rec not in tr.distrusted:
                    self.pay_bonus(tr)
            if tr.latent and real:                               # só existiu porque alguém recrutou
                self.gt_marginal += 1
        self._finish(tr)
        if tr.phi and tr.fwd is not None:
            self.pay_commission(tr)

    def earn(self, tr, acc, share, truth, paid):
        """Credita a acc a sua parte de uma cooperação, no ganho e na verdade-base, e a devolve. Se ele trabalhou de
        graça para quem, por uma traição dele, não lhe pagaria, a parte não é ganho: é o que ele faz para voltar a
        merecer confiança (§8.3). Os trades entre traders dele mesmo não são ganho nunca (T20)."""
        own = acc is tr.owner
        if share and not (own and not self.p.fake_work):          # sem prova de identidade, o log aceita os forjados
            self.show(tr, acc, share, paid)
        if own or not paid and acc.mod_id in tr.distrusted:
            return 0
        self.gt_of[acc.mod_id] += truth
        if acc.bankrupt:                                          # depois de parar, nada mais conta para ele
            return 0
        self.G[acc.mod_id] += share
        return share

    def show(self, tr, acc, share, paid):
        """O que o log mostra de quem já traiu, em trades abertos depois da última traição: cada cooperação que ele fez
        de graça, que é o que convence as pessoas, e a primeira pela qual alguém voltou a pagá-lo."""
        betrayals = self.log.stats[acc.mod_id].rep_burned
        if not betrayals or tr.record[acc.mod_id] < betrayals:
            return
        if not paid:
            self.log.emit(self.turn, "free_work", acc.mod_id, share=share)
        elif acc.burned:
            acc.burned = False
            self.log.emit(self.turn, "redeemed", acc.mod_id, free=self.log.stats[acc.mod_id].free_since)

    def w(self, task):
        """Quanto pesa uma cooperação: w(c_r), com c_r o custo irrecuperável do trade."""
        return weight(self.p.onchain("A", task.V) + self.p.onchain("B", task.V), self.p.c_ref) / BP

    # ── a cooperação do próprio moderador (§7.4, T19) ──
    def betray(self, acc, task, whom, what="comissão", proof=None, **data):
        """M_i podia cumprir o que devia a `whom` (um "veredito", a "F_intake" ou a "comissão") e não cumpriu. Se
        `whom` o tinha traído e ainda não teve resposta, é a resposta, uma por traição, e não custa nada. Senão, traiu:
        perde o que uma cooperação vale, no ganho e na verdade-base, queima a reputação, e a notícia corre, com o post
        `proof` como prova. Cumprir é o esperado e não soma, para que disputa não vire fonte de ganho."""
        if not self.wrong(acc.mod_id, whom, self.w(task)):
            self.log.emit(self.turn, "retaliated", acc.mod_id, whom=whom, what=what, **data)
            return
        story = self.expose(acc, whom, what, proof, **data)
        if story and what == "veredito":
            self.campaign(whom, story, due(task.V, self.p.d_bp))

    def wrong(self, me, whom, w):
        """me falhou com `whom`, podendo cumprir. É traição, e desconta; ou é a resposta a uma traição de `whom`, uma
        por traição, e não custa nada. Devolve se é traição."""
        if self.wrongs[whom, me]:
            self.wrongs[whom, me] -= 1
            return False
        self.G[me] -= w
        self.gt_of[me] -= 1
        return True

    def expose(self, acc, whom, what, proof, refutes=None, **data):
        """Uma traição que o traído conhece: ele pode responder, o log a mostra, a reputação queima, a notícia corre."""
        me = acc.mod_id
        self.wrongs[me, whom] += 1
        self.log.emit(self.turn, "betrayed", me, whom=whom, what=what, **data)
        self.burn_reputation(acc)
        return self.accuse(me, whom, what, proof, refutes) if self.p.friends else None

    def burn_reputation(self, acc):
        """Quem trai fica com a reputação queimada (§8.3): perde o histórico, não pode queimar lastro, e só o contrata
        pago quem o trabalho de graça dele convencer. Quantos trabalhos são, ninguém fixou: cada pessoa decide pelo log,
        onde a traição fica."""
        acc.burned, acc.coop = True, {}
        self.log.emit(self.turn, "rep_burned", acc.mod_id)

    def commission(self, tr):
        """A comissão que a oferta de M_i prometia a quem lhe encaminhou o trade (T18). Se um dos lados não confia em
        quem encaminhou, nada lhe é devido: trabalhou de graça."""
        return 0 if tr.fwd in tr.distrusted else frac(tr.offer.fee(tr.task.V), tr.offer.ref_bp)

    def pay_commission(self, tr):
        """T18: a comissão vence quando o trade encaminhado termina em (C, C). Pagar é escolha de M_i, mas não com o
        dinheiro que deve nos trades abertos; poder pagar e não pagar é traição."""
        acc, to, amount = tr.acc, self.acc_of[tr.fwd], self.commission(tr)
        if not amount or acc.bankrupt or to.bankrupt or acc.k_i - acc.open_due < amount:
            return
        self.log.emit(self.turn, "ref_owed", acc.mod_id, tid=tr.tid, to=tr.fwd)
        p, pays = self.ask(tr.fwd, acc, "comissão", self._case(tr.task, tr.offer, tr), ref=tr.hire, sats=amount)
        self.reply(p, pays)
        if pays:
            acc.move("comissão", -min(amount, acc.k_i))
            to.move("comissão", amount)
            self.log.emit(self.turn, "ref_paid", acc.mod_id, tid=tr.tid, to=tr.fwd)
            self.check_money(acc)
        elif not acc.bankrupt:
            self.betray(acc, tr.task, tr.fwd, "comissão", p, tid=tr.tid)

    # ── Estado 5 ──
    def _on_lock(self, tr):
        tr.outcome = "DPT"                                        # escrow inteiro aos Burning Men
        tr.salt = self.rng.randbytes(16)
        tr.transcript = repr((tr.task.instance, tr.result, tr.delivered)).encode()
        tr.commit = digest(tr.salt, tr.transcript)
        self.log.emit(self.turn, "arbitrations", tr.acc.mod_id, tid=tr.tid, commit=tr.commit)
        if tr.owner not in (None, tr.acc):
            self.false_case(tr)
        self.at(self.next_block(self.turn), self._on_arbitrate, tr)

    def rtau(self, tr):
        """R_τ, que é pública: B vence se entregou um resultado válido; senão, A."""
        return "B" if tr.delivered and self.classes[tr.task.tau].validate(tr.task.instance, tr.result) else "A"

    def degree(self, tr):
        """Quanto houve de cooperação num trade terminado (§7.5, T22): "total", se os dois cumpriram; "parcial", se um
        deles não cumpriu e a vítima ficou inteira, por acordo ou porque a pagaram; "nenhuma", se ela ficou com o
        prejuízo. Vem da verdade, não do log: pagar a parte errada não compensa ninguém."""
        if not tr.done:
            return None
        if tr.outcome == "CC":
            return "total"
        whole = tr.outcome == "MED" or (tr.paid or tr.dao_paid) and tr.verdict in (None, self.rtau(tr))
        return "parcial" if whole else "nenhuma"

    def unpaid(self, mod_id):
        """Vítimas que chegaram à arbitragem de M_i e ficaram com o prejuízo (§10.6)."""
        return sum(self.degree(t) == "nenhuma" for t in self.trades if t.owner is None and t.acc.mod_id == mod_id)

    def _on_arbitrate(self, tr):
        acc, mod, case = tr.acc, tr.acc.mod_id, self._case(tr.task, tr.offer, tr)
        case_, v = self.ask(self.name(tr, tr.opener), acc, "arbitrar", case, ref=tr.brief, review=tr.brief)
        self.reply(case_, v, review=found(v))
        bill, pays = None, False
        if v in ("A", "B"):                                       # o vencedor sempre reclama
            bill, pays = self.ask(self.name(tr, v), acc, "pagar", case, ref=case_)
            if not pays:
                self.reply(bill, pays)
        if acc.bankrupt:                                          # já tinha parado, ou não pôde pagar para decidir
            return self._on_absent(tr)
        tr.verdict = v
        self.log.emit(self.turn, "verdict", mod, tid=tr.tid, verdict=v)
        self.log.emit(self.turn, "owed", mod, tid=tr.tid)
        if pays:
            self._pay(tr, v, case, bill)
        else:
            self.log.emit(self.turn, "denied", mod, tid=tr.tid)
        victim = self.rtau(tr)
        if not acc.bankrupt and not (tr.paid and v == victim):    # sem dinheiro é falha (§7.2); com ele, traição
            self.betray(acc, tr.task, self.name(tr, victim), "veredito", bill or case_, tid=tr.tid)
        self._finish(tr)

    @staticmethod
    def name(tr, role):
        """O pseudônimo público de um lado do trade."""
        return tr.agents[role].handle if role in tr.agents else f"{role}{tr.tid}"

    def _on_absent(self, tr):
        """M_i ficou sem dinheiro e parou: não há veredito nem pagamento dele. No tipo R, a vítima por R_τ,
        que é pública, pede direto à DAO (Estado 5, item 5); no tipo I, fica sem nada."""
        v = self.rtau(tr)
        self.log.emit(self.turn, "owed", tr.acc.mod_id, tid=tr.tid)
        self.log.emit(self.turn, "defaulted", tr.acc.mod_id, tid=tr.tid)
        if tr.offer.kind == "R":
            self.claim_from_dao(tr, v)
        self._finish(tr)

    def claim_from_dao(self, tr, v, ref=None):
        """A vítima pede direto à DAO, porque M_i parou ou não tem o que deve."""
        self.post(self.name(tr, v), "dao", "brief", "compensação", ref=ref or tr.hire, tid=tr.tid, para=v,
                  sats=due(tr.task.V, self.p.d_bp))

    def _pay(self, tr, v, case, bill):
        acc, V, d = tr.acc, tr.task.V, self.p.d_bp
        D, key, addr = due(V, d), f"k{v}{tr.tid}", self.addr(v, tr.tid)
        req = PaymentRequest(V, d, v, addr, addr, D, True, True, tr.commit, tr.salt, tr.transcript,
                             acc.k_i, acc.open_due, True, 10**18, f"dep{tr.tid}", CLAIM_TAG, key, key)
        try:
            check_payment(req, acc.registry)
        except Refused as e:
            self.log.emit(self.turn, "signer_refused", acc.mod_id, tid=tr.tid, rule=e.rule)
            bill.state = "failed"
            if tr.offer.kind == "R":                              # Estado 5, item 5: pedido direto
                self.claim_from_dao(tr, v, bill)
            else:
                self.log.emit(self.turn, "defaulted", acc.mod_id, tid=tr.tid)
            return self.check_money(acc)                          # não tem o que deve: falhou
        acc.move("veredito", -D)
        acc.move("on-chain", -min(self.p.mining_fee, acc.k_i))
        self._credit(tr, v, D)
        self.reply(bill, True, sats=D)
        tr.paid = True
        self.log.emit(self.turn, "paid" if v == self.rtau(tr) else "paid_wrong", acc.mod_id, tid=tr.tid)
        if tr.offer.kind == "R" and self.wake(acc, "reembolso", case):
            self.post(acc.mod_id, "dao", "brief", "reembolso", ref=bill, tid=tr.tid, para=v, sats=D)

    def _credit(self, tr, role, amount):
        if role == "A":
            tr.flow_a += amount
        else:
            tr.flow_b += amount
        if tr.owner is not None:
            tr.owner.move("próprios", amount)
        elif role in tr.agents:
            tr.agents[role].wallet.credit(amount)

    def _dao_cycle(self):
        """Oráculo da DAO, só no controle (§10.4, §10.7): aprova com probabilidade e paga em BSQ, ao preço dado."""
        for p in self.inbox("dao"):
            tr, direct = self.trades[p.tid], p.what == "compensação"
            mod = tr.acc.mod_id
            if self.rng.randrange(BP) >= self.p.dao_approve_bp:
                self.reply(p, False)
                self.log.emit(self.turn, "reimb_denied", mod, tid=tr.tid)
                continue
            amount = p.sats * self.p.bsq_price_bp // BP
            if direct:
                self._credit(tr, p.para, amount)
                tr.dao_paid += amount
            else:
                tr.acc.move("reembolso", amount)
            self.reply(p, True, sats=amount)
            self.log.emit(self.turn, "reimbursed", mod, tid=tr.tid, via="direct" if direct else "reimb")
        for _, acc in self.mods:                                  # quem só esperava a DAO já sabe a resposta
            self.check_money(acc)

    def _finish(self, tr):
        tr.done = True
        if self.p.friends and tr.owner is None:
            self.remember(tr)
        if tr.hire is not None and tr.acc.bankrupt:               # parou no meio do trabalho
            tr.hire.state = "failed"
        elif tr.hire is not None:
            self.reply(tr.hire, True, fim=tr.outcome)
        tr.acc.open_due -= due(tr.task.V, self.p.d_bp)
        if tr.owner is not None:
            self.own_open[tr.owner.mod_id] -= 1
        self.check_money(tr.acc)

    # ── relatório ──
    def report(self):
        mods = {}
        for pol, acc in self.mods:
            s = self.log.stats[acc.mod_id]
            mods[acc.mod_id] = dict(policy=pol.name, G=self.G[acc.mod_id], trades=s.trades, cc=s.cc,
                                    med=s.med_accepted, arb=s.arbitrations, paid=s.paid, denied=s.denied,
                                    defaulted=s.defaulted, unpaid=self.unpaid(acc.mod_id), betrayed=s.betrayed,
                                    retaliated=s.retaliated, forwarded=s.forwarded, fwd_cc=s.fwd_cc,
                                    ref_owed=s.ref_owed, ref_paid=s.ref_paid, rep_burned=s.rep_burned,
                                    heard=self.heard[acc.mod_id], shunned=len(self.shunned[acc.mod_id]),
                                    contacts=len(self.contacts(acc.mod_id)) if self.p.friends else 0,
                                    readers=self.readers[acc.mod_id], lies=self.lies[acc.mod_id],
                                    fooled=len({x for y in self.stories[acc.mod_id] if y.lie for x in y.believers}),
                                    free_work=s.free_work, free_since=s.free_since, redeemed=s.redeemed,
                                    burned=acc.burned,
                                    until_paid=[d["free"] for _, k, m, d in self.log.events
                                                if (k, m) == ("redeemed", acc.mod_id)],
                                    bankrupt=acc.bankrupt,
                                    failed_at=acc.failed_at, k_i=acc.k_i, b_i=acc.b_i,
                                    flows=dict(acc.flows), gt=self.gt_of[acc.mod_id],
                                    G_rec=self.G_rec[acc.mod_id], recruited=s.recruited, rec_cc=s.rec_cc,
                                    intakes=s.intakes, refund_owed=s.refund_owed,
                                    refund_refused=s.refund_refused, cm_burned=s.cm_burned,
                                    bonus_paid=s.bonus_paid, own=self.own[acc.mod_id],
                                    false_cases=self.false_cases[acc.mod_id])
        done = [t for t in self.trades if t.done]
        return dict(mods=mods, J=self.J, gt=self.gt, gt_marginal=self.gt_marginal, pairs=len(self.pairs),
                    expired=self.log.count("expired"), tasks=len(self.tasks),
                    surplus=sum(t.u_A > t.c_B for t in self.tasks), trades=len(self.trades),
                    open=len(self.trades) - len(done),
                    payoff_A=sum(t.payoff("A", self.p) for t in done if t.owner is None),
                    payoff_B=sum(t.payoff("B", self.p) for t in done if t.owner is None), book=self.book_report())
