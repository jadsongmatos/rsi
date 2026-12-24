"""Livro P2P direto de tarefas não fungíveis (§3, §9.1, §10.1): sem corretora que pareie as partes.

Cada tarefa é um token único, com contexto (a instância), prazo e resultado próprios: uma não substitui
outra ("corrigir o bug #42 até sexta" não vale por "revisar o contrato do cliente X"). Por isso não há
quantidade, execução parcial nem preço por unidade. O dono da tarefa (A) lista o token ao preço que
escolhe, uma taxa sobre o valor de referência público S da tarefa, dentro de ±spread_max. Cada B tem um
custo próprio em cada token e lança sobre um token específico: toma pelo preço da listagem (o TakeOffer
da Bisq sobre uma oferta indivisível, com min_amount = amount) ou manda uma contraproposta, que A aceita
ou recusa no bloco seguinte. B não lista "capacidade": isso suporia tarefas intercambiáveis.

Cada dono conhece alguns moderadores, ou todos. Se nenhum dos que conhece pode moderar a tarefa e outro do
mercado pode, eles podem encaminhá-la (T18); o dono olha os termos, e quem foi indicado entra na listagem.

Listar e contrapropor travam o depósito na carteira; cancelar, recusar ou vencer o prazo o destravam.
Cada agente é uma identidade efêmera, sem cadastro, com carteira própria e um único trade.
"""
import hashlib
import random
from collections import defaultdict
from dataclasses import dataclass, field, replace

from .market import eligible
from .params import BP, frac
from .signer import Refused
from .view import AskView


@dataclass
class Wallet:
    balance: int
    locked: int = 0

    @property
    def free(self):
        return self.balance - self.locked

    def lock(self, amount):
        if amount > self.free:
            raise Refused("saldo", f"travar {amount} com {self.free} livres")
        self.locked += amount

    def unlock(self, amount):
        self.locked -= amount

    def debit(self, amount):
        if amount > self.free:
            raise Refused("saldo", f"pagar {amount} com {self.free} livres")
        self.balance -= amount

    def credit(self, amount):
        self.balance += amount


@dataclass(eq=False)
class Agent:
    aid: int
    role: str             # "A" lista a própria tarefa e paga V; "B" a entrega
    trader: object        # a política de traders.py
    task: object          # A: o token que lista; B: a tarefa da própria chegada, se houver
    spread_bp: int        # A: quanto o preço pedido fica abaixo de S, a seu favor
    wallet: Wallet
    expires: int          # último bloco no livro: A, o prazo da tarefa; B, a paciência
    handle: str           # pseudônimo público, como "#4C91"
    budget: int           # o que trouxe na carteira
    pair: object = None   # o par da chegada, se algum lado dela não estava pronto
    listing: object = None
    proposal: object = None
    costs: dict = field(default_factory=dict)   # B: custo em cada token já avaliado (task_id → sats)
    tried: set = field(default_factory=set)     # B: listagens já recusadas ou sem preço que sirva
    known: frozenset = frozenset()              # os moderadores que conhece
    via: dict = field(default_factory=dict)     # A: moderador que lhe indicaram → quem indicou
    declined: set = field(default_factory=set)  # A: indicados cujos termos recusou
    done: bool = False


@dataclass(eq=False)
class Listing:
    """A oferta da Bisq para um token: indivisível, com os M_i que A aceita nomeados nela (§9.2)."""
    oid: int
    maker: Agent
    task: object
    rate_bp: int          # preço do token: V = rate·S
    mods: frozenset
    lock: int
    height: int
    proposals: list = field(default_factory=list)
    open: bool = True


@dataclass(eq=False)
class Proposal:
    pid: int
    listing: Listing
    taker: Agent
    rate_bp: int
    mod: str
    lock: int
    open: bool = True


class P2P:
    """Mixin do Env com o livro: agentes, carteiras, listagens, contrapropostas e fechamento."""

    # ── agentes ──
    def new_agent(self, role, trader, task=None, spread_bp=None, budget=None):
        aid = len(self.agents)
        if spread_bp is None:
            spread_bp = 0
            if role == "A":                       # gerador próprio: não mexe nas tarefas sorteadas
                steps = self.p.spread_max_bp // self.p.price_step_bp
                spread_bp = -random.Random(f"{self.seed}:spread:{aid}").randint(0, steps) * self.p.price_step_bp
        expires = self.last_height(task) if role == "A" else self.height + self.p.patience_blocks
        code, n = hashlib.sha256(f"{self.seed}:{aid}".encode()).hexdigest().upper(), 4
        while "#" + code[:n] in self.agent_of:               # o nome é o endereço dos posts: não se repete
            n += 1
        handle = "#" + code[:n]
        if budget is None:
            budget = self.p.trader_budget
            if self.p.wallet_x and task is not None:      # carteira desigual, de um gerador próprio
                lo, hi = self.p.wallet_x
                budget = int(task.S * lo * (hi / lo) ** random.Random(f"{self.seed}:carteira:{aid}").random())
        known = sorted(self.acc_of)
        if 0 < self.p.known_mods < len(known):
            known = random.Random(f"{self.seed}:conhece:{aid}").sample(known, self.p.known_mods)
        ag = Agent(aid, role, trader, task, spread_bp, Wallet(budget), expires, handle, budget, known=frozenset(known))
        self.agents.append(ag)
        self.agent_of[handle] = ag
        return ag

    def join(self, ag):
        self.active.append(ag)

    def spawn(self, task, a, b, ready_a, ready_b):
        """Uma chegada: A com a tarefa e um B. Os prontos entram no livro; com algum lado não pronto, a
        chegada também vira um par, que só um recrutador realiza. Devolve {"A": agente, "B": agente}."""
        ags = {"A": self.new_agent("A", a, task), "B": self.new_agent("B", b, task)}
        for role, ready in (("A", ready_a), ("B", ready_b)):
            if ready:
                self.join(ags[role])
        if not (ready_a and ready_b):
            pair = self.add_pair(task, a, b, ready_a, ready_b)
            pair.agents = ags
            for ag in ags.values():
                ag.pair = pair
        return ags

    # ── preços e custos ──
    def cost(self, b, task):
        """Custo privado de B neste token. Na tarefa da própria chegada é c_B; nas outras, um sorteio do
        par (B, token), da mesma distribuição de c_B e igual para qualquer política."""
        c = b.costs.get(task.task_id)
        if c is None:
            if b.task is not None and b.task.task_id == task.task_id:
                c = b.task.c_B
            else:
                r = random.Random(f"{self.seed}:custo:{b.aid}:{task.task_id}")
                c = int(task.S * r.uniform(*self.c_range))
            b.costs[task.task_id] = c
        return c

    def deal_task(self, a, b, rate):
        """O token de A ao preço combinado, com o custo que este B tem nele (verdade-base)."""
        return replace(a.task, V=frac(a.task.S, rate), c_B=self.cost(b, a.task))

    @staticmethod
    def quote(a, rate):
        """Como A avalia o próprio preço: só o seu valor u_A conta."""
        return replace(a.task, V=frac(a.task.S, rate))

    def band(self):
        return BP - self.p.spread_max_bp, BP + self.p.spread_max_bp

    def deposit(self, role, task):
        dv = frac(task.V, self.p.d_bp)
        return task.V + dv if role == "A" else dv

    def need(self, role, task, share):
        """O que o lado paga ao abrir o trade: depósito, a sua parte de f_i (share) e do custo on-chain."""
        return self.deposit(role, task) + share + self.p.onchain(role, task.V)

    def options(self, ag, task, only=None, wallet=True):
        """[(ganho, M_i)] que ag aceita nesta tarefa e que a carteira cobre, na ordem de preferência dele: o
        ganho mais o gosto por M_i."""
        out = []
        for acc in eligible(self.p, [acc for _, acc in self.mods], task.tau, task.V, self.height):
            if only is not None and acc.mod_id not in only or self.shuns(ag, acc.mod_id):
                continue
            if wallet and ag.wallet.balance < self.need(ag.role, task, acc.offer.fee_share(ag.role, task.V)):
                continue
            v = self.tview(ag.role, task, acc, who=ag.aid)
            s = ag.trader.score(v)
            if s > 0:
                out.append((s + v.taste, s, acc.mod_id))
        out.sort(key=lambda x: (-x[0], x[2]))
        return [(s, m) for _, s, m in out]

    # ── a rodada do livro, uma por bloco ──
    @staticmethod
    def _idle(ag):
        return not ag.done and ag.listing is None and ag.proposal is None

    def book_step(self):
        """Vencem os prazos; A responde às contrapropostas do bloco anterior; quem não achou moderador pode ser
        encaminhado; os ociosos agem. Os prazos vêm antes: uma contraproposta feita no último bloco útil não abre
        trade no bloco seguinte."""
        for ag in self.active:
            if not ag.done and self.height > ag.expires:
                self._leave(ag, "expired")
        for ag in self.active:
            lst = ag.listing
            if not ag.done and lst is not None and lst.open and any(p.open for p in lst.proposals):
                self.answer(ag)
        self.forward_step()
        idle = [ag for ag in self.active if self._idle(ag)]
        self.book_rng.shuffle(idle)
        for ag in idle:
            if self._idle(ag):
                if ag.role == "A":
                    self.publish(ag)
                else:
                    self.bid(ag)
        self.active = [ag for ag in self.active if not ag.done]
        self.book = [lst for lst in self.book if lst.open]

    # ── encaminhamento (§8.6, T18) ──
    def forward_step(self):
        """Cada dono cujos conhecidos não podem moderar a tarefa agora pergunta a eles; cada um vê os pedidos que
        recebeu de uma vez e diz a quem passa cada um, ou não passa. Só pergunta se alguém no mercado pode."""
        accs, asks = [acc for _, acc in self.mods], defaultdict(list)
        for a in self.active if self.p.forwarding else ():
            if a.done or a.role != "A" or len(a.known) == len(accs):     # quem vê o mercado inteiro não precisa
                continue
            task = self.quote(a, a.listing.rate_bp if a.listing else BP + a.spread_bp)
            can = {acc.mod_id for acc in eligible(self.p, accs, task.tau, task.V, self.height)
                   if not self.shuns(a, acc.mod_id)}
            able = sorted(can - a.known - a.declined)
            if can & (a.known | a.via.keys()) or not able:
                continue
            random.Random(f"{self.seed}:encaminha:{self.height}:{a.aid}").shuffle(able)
            ask = AskView(task.token, task.tau, task.S, task.V, task.deadline, tuple(able))
            for m in a.known:
                if not self.shuns(a, m):
                    asks[m].append((a, ask))
        order = sorted(asks)
        random.Random(f"{self.seed}:encaminha:{self.height}").shuffle(order)     # quem indica primeiro leva
        for m in order:
            acc, mine = self.acc_of[m], [(a, ask) for a, ask in asks[m] if not a.via.keys() & set(ask.able)]
            if not mine or not acc.active(self.height):
                continue
            answer = self.ask(acc, "forward", tuple(ask for _, ask in mine)) or {}
            for a, ask in mine:
                to = answer.get(ask.token)
                if to is None:
                    continue
                if to not in ask.able:
                    self.log.emit(self.turn, "signer_refused", m, token=ask.token, rule="encaminhar")
                else:
                    self.introduce(a, to, m)

    def introduce(self, a, to, by):
        """`by` indicou `to` ao dono: ele só entra se os termos da oferta dele derem ganho a A."""
        lst = a.listing
        ok = self.options(a, self.quote(a, lst.rate_bp), {to}) if lst else self.asking(a, {to})
        self.log.emit(self.turn, "forwarded" if ok else "forward_declined", by, token=a.task.token, to=to)
        if not ok:
            return a.declined.add(to)
        a.via[to] = by
        if lst:
            lst.mods |= {to}
            for ag in self.active:                 # a listagem mudou: quem a tinha descartado olha de novo
                ag.tried.discard(lst.oid)

    def asking(self, a, only):
        """(preço, opções): o preço de A; se ele não lhe der ganho com ninguém de `only`, baixa-o na grade, dentro da
        banda. None se nenhum serve."""
        lo, _ = self.band()
        rate = BP + a.spread_bp
        while rate >= lo:
            opts = self.options(a, self.quote(a, rate), only, wallet=False)
            if opts:
                return rate, opts
            rate -= self.p.price_step_bp
        return None

    def publish(self, a):
        """A lista o token, com os moderadores que lhe dão ganho entre os que conhece e os que lhe indicaram."""
        found = self.asking(a, a.known | a.via.keys())
        if found is None:
            return None                            # nenhum preço da banda lhe dá ganho: tenta no bloco seguinte
        rate, opts = found
        task, mods = self.quote(a, rate), frozenset(m for _, m in opts)
        fee = max(self.acc_of[m].offer.fee_share("A", task.V) for m in mods)
        lock = self.deposit("A", task)
        try:
            if a.wallet.balance < self.need("A", task, fee):
                raise Refused("saldo", f"o trade custa {self.need('A', task, fee)}")
            a.wallet.lock(lock)
        except Refused as e:
            self.log.emit(self.turn, "book_refused", None, agent=a.handle, rule=e.rule)
            return self._leave(a, "saldo")
        a.listing = Listing(self.n_listings, a, a.task, rate, mods, lock, self.height)
        self.n_listings += 1
        self.book.append(a.listing)
        self.log.emit(self.turn, "listed", None, token=a.task.token, maker=a.handle, rate=rate, S=a.task.S,
                      deadline=a.task.deadline)

    def bid(self, b):
        """B ocioso: toma a listagem que lhe dá mais ganho; senão contrapropõe na que fica mais perto do
        preço listado; senão espera um token novo."""
        while True:
            seen = [lst for lst in self.book if lst.open and lst.oid not in b.tried]
            best = None
            for lst in seen:
                opts = self.options(b, self.deal_task(lst.maker, b, lst.rate_bp), lst.mods)
                if opts and (best is None or (opts[0][0], -lst.oid) > (best[0], -best[1].oid)):
                    best = (opts[0][0], lst, opts[0][1])
            if best is None:
                break
            _, lst, mod = best
            if self._deal(lst, b, lst.rate_bp, mod):
                self.log.emit(self.turn, "taken", None, token=lst.task.token, maker=lst.maker.handle,
                              taker=b.handle, rate=lst.rate_bp)
                return
            b.tried.add(lst.oid)
        counters = []
        for lst in seen:
            found = self.counter_rate(b, lst)
            if found is None:
                b.tried.add(lst.oid)               # nenhum preço da banda serve: não volta a olhá-la
            else:
                counters.append((found[0] - lst.rate_bp, lst.oid, lst, *found))
        if counters:
            _, _, lst, rate, mod = min(counters, key=lambda x: x[:2])
            self.counter(b, lst, rate, mod)

    def counter_rate(self, b, lst):
        """O preço da grade mais próximo do listado, acima dele, que ainda dá ganho a B; ou None."""
        _, hi = self.band()
        rate = lst.rate_bp + self.p.price_step_bp
        while rate <= hi:
            opts = self.options(b, self.deal_task(lst.maker, b, rate), lst.mods)
            if opts:
                return rate, opts[0][1]
            rate += self.p.price_step_bp
        return None

    def counter(self, b, lst, rate, mod):
        lock = self.deposit("B", self.deal_task(lst.maker, b, rate))
        b.wallet.lock(lock)                        # options() já conferiu o saldo, e o ocioso não trava nada
        prop = Proposal(self.n_props, lst, b, rate, mod, lock)
        self.n_props += 1
        lst.proposals.append(prop)
        b.proposal = prop
        self.log.emit(self.turn, "counter_proposed", None, token=lst.task.token, taker=b.handle, rate=rate)

    def answer(self, a):
        """A aceita a contraproposta que lhe dá mais ganho, se alguma der, e recusa as outras."""
        lst = a.listing
        props = [p for p in lst.proposals if p.open]
        best = None
        for p in props:
            gains = {m: s for s, m in self.options(a, self.deal_task(a, p.taker, p.rate_bp), lst.mods)}
            if p.mod in gains and (best is None or gains[p.mod] > best[0]):
                best = (gains[p.mod], p)
        for p in props:
            if best is None or p is not best[1]:
                self.refuse_counter(p)
        if best is None:
            return
        p = best[1]
        self._close_proposal(p)
        if self._deal(lst, p.taker, p.rate_bp, p.mod):
            self.log.emit(self.turn, "counter_accepted", None, token=lst.task.token, taker=p.taker.handle,
                          rate=p.rate_bp)
        else:
            p.taker.tried.add(lst.oid)

    def refuse_counter(self, p):
        self._close_proposal(p)
        p.taker.tried.add(p.listing.oid)
        self.log.emit(self.turn, "counter_refused", None, token=p.listing.task.token, taker=p.taker.handle,
                      rate=p.rate_bp)

    def _close_proposal(self, p):
        if p.open:
            p.open = False
            p.taker.wallet.unlock(p.lock)
            if p.taker.proposal is p:
                p.taker.proposal = None

    def _deal(self, lst, b, rate, mod):
        """Fecha o trade no preço combinado; M_i sai da listagem, com o escolhido por B primeiro."""
        a = lst.maker
        tr = self.match(self.deal_task(a, b, rate), a.trader, b.trader, suggestion=mod, only=lst.mods,
                        agents={"A": a, "B": b})
        return tr is not None

    # ── saídas ──
    def _withdraw(self, ag):
        """Cancela a listagem (recusando as contrapropostas pendentes) e a contraproposta de ag."""
        lst = ag.listing
        if lst is not None and lst.open:
            lst.open = False
            ag.wallet.unlock(lst.lock)
            for p in lst.proposals:
                if p.open:
                    self.refuse_counter(p)
        if ag.proposal is not None:
            self._close_proposal(ag.proposal)

    def _leave(self, ag, reason):
        """ag sai do livro ("traded", "expired" ou "saldo"); o par da chegada, se houver, se desfaz."""
        if ag.done:
            return
        if reason == "expired" and ag.listing is not None and ag.listing.open:
            self.log.emit(self.turn, "listing_expired", None, token=ag.task.token, maker=ag.handle)
        self._withdraw(ag)
        ag.done = True
        pair = ag.pair
        if pair is None or pair.done:
            return
        pair.done = True
        self.log.emit(self.turn, "expired" if reason == "expired" else "dissolved", None, pid=pair.pid)
        it = pair.intake
        if it and it.accepted and not it.settled:   # quem aceitou o pedido não pareou: F_intake volta
            self.refund(pair)

    def book_report(self):
        c = self.log.count
        rates = [t.task.V / t.task.S for t in self.trades if t.agents]
        return dict(agents=len(self.agents), listed=c("listed"), taken=c("taken"),
                    counters=c("counter_proposed"), counters_accepted=c("counter_accepted"),
                    counters_refused=c("counter_refused"), listings_expired=c("listing_expired"),
                    refused=c("book_refused"), dissolved=c("dissolved"),
                    rate=sum(rates) / len(rates) if rates else None)
