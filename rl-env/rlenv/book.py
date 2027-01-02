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

O livro é o quadro (board.py): a listagem é um pedido feito a todos, e a contraproposta, um pedido a quem listou.
Listar e contrapropor travam o depósito na carteira; cancelar, recusar ou vencer o prazo o destravam.
Cada agente é uma identidade efêmera, sem cadastro, com carteira própria e um único trade.
"""
import hashlib
import random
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
    listing: object = None                      # A: o post com a tarefa
    mods: frozenset = frozenset()               # A: os M_i que aceita nela (§9.2)
    proposal: object = None                     # B: a contraproposta à espera de resposta
    costs: dict = field(default_factory=dict)   # B: custo em cada token já avaliado (task_id → sats)
    tried: set = field(default_factory=set)     # B: posts de listagens já recusadas ou sem preço que sirva
    known: frozenset = frozenset()              # os moderadores que conhece
    via: dict = field(default_factory=dict)     # A: moderador que lhe indicaram → quem indicou
    declined: set = field(default_factory=set)  # A: indicados cujos termos recusou
    done: bool = False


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
            if only is not None and acc.mod_id not in only:
                continue
            if self.refuses(ag.role, ag.trader, ag, task, acc, acc.offer.fee(task.V)):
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
            if not ag.done and ag.listing is not None and ag.listing.waiting:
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

    def counters(self, a):
        """As contrapropostas que esperam a resposta de A."""
        return [p for p in self.inbox(a.handle) if p.what == "preço"]

    # ── encaminhamento (§8.6, T18) ──
    def forward_step(self):
        """Cada dono cujos conhecidos não podem moderar a tarefa agora pergunta a eles; cada um vê os pedidos que
        recebeu de uma vez e diz a quem passa cada um, ou não passa. Só pergunta se alguém no mercado pode."""
        accs, asked = [acc for _, acc in self.mods], []
        for a in self.active if self.p.forwarding else ():
            if a.done or a.role != "A" or len(a.known) == len(accs):     # quem vê o mercado inteiro não precisa
                continue
            task = self.quote(a, a.listing.rate_bp if a.listing else BP + a.spread_bp)
            can = {acc.mod_id for acc in eligible(self.p, accs, task.tau, task.V, self.height)
                   if not self.refuses("A", a.trader, a, task, acc, acc.offer.fee(task.V))}
            able = sorted(can - a.known - a.declined)
            if can & (a.known | a.via.keys()) or not able:
                continue
            random.Random(f"{self.seed}:encaminha:{self.height}:{a.aid}").shuffle(able)
            ask = AskView(task.token, task.tau, task.S, task.V, task.deadline, tuple(able))
            asked += [self.post(a.handle, m, "brief", "indicar", ref=a.listing, args=(ask,))
                      for m in sorted(a.known) if self.acc_of[m].active(self.height)
                      and not self.refuses("A", a.trader, a, task, self.acc_of[m], 0)]
        order = sorted({p.to[0] for p in asked})
        random.Random(f"{self.seed}:encaminha:{self.height}").shuffle(order)     # quem indica primeiro leva
        for m in order:
            acc, mine = self.acc_of[m], [p for p in self.inbox(m) if p.what == "indicar"
                                         and not self.agent_of[p.frm].via.keys() & set(p.args[0].able)]
            if not mine or not acc.active(self.height):
                continue
            answer = self.wake(acc, "indicar", tuple(p.args[0] for p in mine)) or {}
            for p in mine:
                ask = p.args[0]
                to = answer.get(ask.token)
                if to is None:
                    continue
                if to not in ask.able:
                    self.log.emit(self.turn, "signer_refused", m, token=ask.token, rule="encaminhar")
                else:
                    self.post(m, p.frm, "result", "indicar", ref=p, introduces=to)
                    self.introduce(self.agent_of[p.frm], to, m)
        for p in asked:
            if p.waiting:                          # ninguém indicou, ou outro indicou antes
                p.state = "canceled"

    def introduce(self, a, to, by):
        """`by` indicou `to` ao dono: ele só entra se os termos da oferta dele derem ganho a A."""
        lst = a.listing
        ok = self.options(a, self.quote(a, lst.rate_bp), {to}) if lst else self.asking(a, {to})
        self.log.emit(self.turn, "forwarded" if ok else "forward_declined", by, token=a.task.token, to=to)
        if not ok:
            return a.declined.add(to)
        a.via[to] = by
        if lst:
            a.mods |= {to}
            self.post(a.handle, (), "message", "tarefa", ref=lst, introduces=to)
            for ag in self.active:                 # a listagem mudou: quem a tinha descartado olha de novo
                ag.tried.discard(lst.seq)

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

    def lists(self, a):
        """O que A escolhe ao listar: (preço, moderadores que aceita), ou None se nenhum preço da banda lhe dá ganho com
        os que conhece e os que lhe indicaram."""
        found = self.asking(a, a.known | a.via.keys())
        return found and (found[0], frozenset(m for _, m in found[1]))

    def publish(self, a):
        """A lista o token pelo que escolheu, ou tenta de novo no bloco seguinte."""
        found = self.lists(a)
        if found is None:
            return None
        rate, mods = found
        task = self.quote(a, rate)
        fee = max(self.acc_of[m].offer.fee_share("A", task.V) for m in mods)
        lock = self.deposit("A", task)
        try:
            if a.wallet.balance < self.need("A", task, fee):
                raise Refused("saldo", f"o trade custa {self.need('A', task, fee)}")
            a.wallet.lock(lock)
        except Refused as e:
            self.log.emit(self.turn, "book_refused", None, agent=a.handle, rule=e.rule)
            return self._leave(a, "saldo")
        a.mods = mods
        a.listing = self.post(a.handle, (), "brief", "tarefa", due=(a.expires + 1) * self.p.t_b, token=a.task.token,
                              tau=a.task.tau, S=a.task.S, V=task.V, rate_bp=rate, deadline=a.task.deadline, mods=mods,
                              lock=lock, **a.task.order)
        self.log.emit(self.turn, "listed", None, token=a.task.token, maker=a.handle, rate=rate, S=a.task.S,
                      deadline=a.task.deadline)

    def picks(self, b):
        """O que B escolhe no livro: (listagem, preço, M_i). É a que lhe dá mais ganho ao preço pedido; senão, uma
        contraproposta na que fica mais perto dele; None espera um token novo."""
        seen = [lst for lst in self.inbox() if lst.seq not in b.tried]
        best = None
        for lst in seen:
            a = self.agent_of[lst.frm]
            opts = self.options(b, self.deal_task(a, b, lst.rate_bp), a.mods)
            if opts and (best is None or (opts[0][0], -lst.seq) > (best[0], -best[1].seq)):
                best = (opts[0][0], lst, opts[0][1])
        if best is not None:
            return best[1], best[1].rate_bp, best[2]
        counters = []
        for lst in seen:
            found = self.counter_rate(b, lst)
            if found is None:
                b.tried.add(lst.seq)               # nenhum preço da banda serve: não volta a olhá-la
            else:
                counters.append((found[0] - lst.rate_bp, lst.seq, lst, *found))
        return min(counters, key=lambda x: x[:2])[2:] if counters else None

    def bid(self, b):
        """B ocioso toma a listagem que escolheu, ou contrapropõe nela; se ninguém a modera, escolhe outra."""
        while (found := self.picks(b)) is not None:
            lst, rate, mod = found
            if rate != lst.rate_bp:
                return self.counter(b, lst, rate, mod)
            if self._deal(lst, b, rate, mod):
                return self.log.emit(self.turn, "taken", None, token=lst.token, maker=lst.frm, taker=b.handle,
                                     rate=rate)
            b.tried.add(lst.seq)

    def counter_rate(self, b, lst):
        """O preço da grade mais próximo do listado, acima dele, que ainda dá ganho a B; ou None."""
        a, (_, hi) = self.agent_of[lst.frm], self.band()
        rate = lst.rate_bp + self.p.price_step_bp
        while rate <= hi:
            opts = self.options(b, self.deal_task(a, b, rate), a.mods)
            if opts:
                return rate, opts[0][1]
            rate += self.p.price_step_bp
        return None

    def counter(self, b, lst, rate, mod):
        task = self.deal_task(self.agent_of[lst.frm], b, rate)
        lock = self.deposit("B", task)
        b.wallet.lock(lock)                        # options() já conferiu o saldo, e o ocioso não trava nada
        b.proposal = self.post(b.handle, lst.frm, "brief", "preço", ref=lst, rate_bp=rate, V=task.V, mod=mod, lock=lock)
        self.log.emit(self.turn, "counter_proposed", None, token=lst.token, taker=b.handle, rate=rate)

    def accepts(self, a, props):
        """A contraproposta que A aceita: a que lhe dá mais ganho, ou None se nenhuma der."""
        best = None
        for p in props:
            gains = {m: s for s, m in self.options(a, self.deal_task(a, self.agent_of[p.frm], p.rate_bp), a.mods)}
            if p.mod in gains and (best is None or gains[p.mod] > best[0]):
                best = (gains[p.mod], p)
        return best and best[1]

    def answer(self, a):
        """A aceita uma contraproposta, ou nenhuma, e recusa as outras."""
        lst, props = a.listing, self.counters(a)
        p = self.accepts(a, props) if props else None
        for other in props:
            if other is not p:
                self.refuse_counter(other)
        if p is None:
            return
        b, p.state = self._unlock_counter(p), "working"
        if self._deal(lst, b, p.rate_bp, p.mod):
            self.reply(p, True)
            self.log.emit(self.turn, "counter_accepted", None, token=lst.token, taker=b.handle, rate=p.rate_bp)
        else:
            self.reply(p, False)
            b.tried.add(lst.seq)

    def refuse_counter(self, p):
        b = self._unlock_counter(p)
        self.reply(p, False)
        b.tried.add(p.ref.seq)
        self.log.emit(self.turn, "counter_refused", None, token=p.ref.token, taker=b.handle, rate=p.rate_bp)

    def _unlock_counter(self, p):
        """A contraproposta deixou de esperar: o depósito que ela travava volta a B, que é devolvido."""
        b = self.agent_of[p.frm]
        b.wallet.unlock(p.lock)
        b.proposal = None
        return b

    def _deal(self, lst, b, rate, mod):
        """Fecha o trade no preço combinado; M_i sai da listagem, com o escolhido por B primeiro."""
        a = self.agent_of[lst.frm]
        tr = self.match(self.deal_task(a, b, rate), a.trader, b.trader, suggestion=mod, only=a.mods,
                        agents={"A": a, "B": b})
        return tr is not None

    # ── saídas ──
    def _withdraw(self, ag, state):
        """Tira a listagem do livro (recusando as contrapropostas pendentes) e a contraproposta de ag."""
        lst, prop = ag.listing, ag.proposal
        if lst is not None and lst.waiting:
            lst.state = state
            ag.wallet.unlock(lst.lock)
            for p in self.counters(ag):
                self.refuse_counter(p)
        if prop is not None:
            prop.state = "canceled"
            self._unlock_counter(prop)

    def _leave(self, ag, reason):
        """ag sai do livro ("traded", "expired" ou "saldo"); o par da chegada, se houver, se desfaz."""
        if ag.done:
            return
        if reason == "expired" and ag.listing is not None and ag.listing.waiting:
            self.log.emit(self.turn, "listing_expired", None, token=ag.task.token, maker=ag.handle)
        self._withdraw(ag, "working" if reason == "traded" else "canceled")     # tomada: alguém trabalha nela
        ag.done = True
        pair = ag.pair
        if pair is None or pair.done:
            return
        pair.done = True
        self.log.emit(self.turn, "expired" if reason == "expired" else "dissolved", None, pid=pair.pid)
        self.give_up(pair)

    def book_report(self):
        c = self.log.count
        rates = [t.task.V / t.task.S for t in self.trades if t.agents]
        return dict(agents=len(self.agents), listed=c("listed"), taken=c("taken"),
                    counters=c("counter_proposed"), counters_accepted=c("counter_accepted"),
                    counters_refused=c("counter_refused"), listings_expired=c("listing_expired"),
                    refused=c("book_refused"), dissolved=c("dissolved"),
                    rate=sum(rates) / len(rates) if rates else None)
