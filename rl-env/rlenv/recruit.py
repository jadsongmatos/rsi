"""Recrutamento (Estados 0, 0A e 0B): pedido com F_intake, proposta proativa com C_M e regra de origem.

Modelo do nível 1: cada chegada traz uma tarefa, o seu A e um B, e cada lado está pronto (negocia no livro
P2P de book.py) ou não (só é alcançável pelo perfil pk_disc, opt-in). Uma chegada com algum lado não pronto
é também um par, que só um recrutador realiza; espera `patience_blocks`, no máximo até o prazo da tarefa, e
expira. Se o lado pronto fecha no livro com outro agente, o par se desfaz.

Tudo passa pelo quadro (board.py). O lado pronto pede ("recrutar") e o recrutador aceita, recusa ou se cala; ele
propõe ("propor") a cada lado não pronto, que responde do mesmo jeito; e, se não pareou, o pedido de devolução
("devolver") é mais um post.
"""
from dataclasses import dataclass, field, replace

from .market import eligible
from .params import BP, frac
from .signer import Refused, check_bonus, verify_origin


@dataclass
class Pair:
    pid: int
    task: object
    a: object
    b: object
    ready: dict
    expires: int             # altura de bloco
    intake: object = None    # o pedido do lado pronto a um recrutador, com `role` e `fee`
    refunded: bool = False   # a F_intake dele voltou
    tried: set = field(default_factory=set)
    done: bool = False
    agents: dict = field(default_factory=dict)   # os agentes da chegada, com carteira, se houver


@dataclass(frozen=True)
class PairInfo:
    """O que um recrutador vê de um par: metadados públicos, nunca u_A nem c_B."""
    pid: int
    tau: str
    V: int
    ready_A: bool
    ready_B: bool
    intake_rec: str | None


class Recruiting:
    """Mixin do Env com o papel de M."""

    def recruiters(self):
        """Quem oferece recrutar."""
        return [acc for _, acc in self.mods if acc.active(self.height) and "M" in acc.offer.services]

    def info(self, pair):
        return PairInfo(pair.pid, pair.task.tau, pair.task.V, pair.ready["A"], pair.ready["B"],
                        pair.intake.to[0] if pair.intake else None)

    @staticmethod
    def side(pair, role):
        """O nome de um lado do par."""
        return pair.agents[role].handle if role in pair.agents else f"p{pair.pid}{role}"

    def add_pair(self, task, a, b, ready_a, ready_b):
        pair = Pair(len(self.pairs), task, a, b, {"A": ready_a, "B": ready_b},
                    min(self.height + self.p.patience_blocks, self.last_height(task)))
        self.pairs.append(pair)
        self.pool.append(pair)
        self.log.emit(self.turn, "dormant", None, pid=pair.pid)
        return pair

    def send_intake(self, pair, role):
        """Estado 0A: o lado pronto pede a um recrutador e paga F_intake."""
        trader, ag = pair.a if role == "A" else pair.b, pair.agents.get(role)
        options = [acc for acc in self.recruiters() if (ag is None or acc.mod_id in ag.known)
                   and not self.refuses(role, trader, ag, pair.task, acc, acc.offer.f_intake)]
        if not options:
            return None
        who = f"p{pair.pid}{role}" if ag is None else ag.aid
        options.sort(key=lambda acc: -self.taste(who, acc.mod_id, 1))    # o empate não é ordem de entrada
        acc = trader.choose_recruiter([(acc, self.log.stats[acc.mod_id]) for acc in options])
        if ag is not None:
            try:
                ag.wallet.debit(acc.offer.f_intake)
            except Refused as e:
                self.log.emit(self.turn, "book_refused", None, agent=ag.handle, rule=e.rule)
                return None
        fee = acc.offer.f_intake
        acc.move("F_intake", fee)
        self.log.emit(self.turn, "intakes", acc.mod_id, pid=pair.pid)
        pair.intake, answer = self.ask(self.side(pair, role), acc, "recrutar",
                                       replace(self.info(pair), intake_rec=acc.mod_id),
                                       due=self.turn + self.p.t_accept, role=role, fee=fee)
        if answer:
            self.accept(pair.intake, until=self.turn + self.p.t_match)
            self.log.emit(self.turn, "intake_accepted", acc.mod_id, pid=pair.pid)
        elif answer is False:
            self.reply(pair.intake, False)
            self.refund(pair)
        else:                                   # silêncio vale REJECT em T_accept
            self.expect(pair.intake, self.refund, pair)
        return acc

    def give_up(self, pair):
        """Quem aceitou o pedido não pareou: o trabalho dele falhou, e a F_intake volta."""
        if pair.intake is not None and pair.intake.state == "working":
            pair.intake.state = "failed"
            self.refund(pair)

    def refund(self, pair):
        """F_intake volta em REJECT, silêncio ou sem pareamento até T_match (T5), se M honrar R_M."""
        it = pair.intake
        acc = self.acc_of[it.to[0]]
        self.log.emit(self.turn, "refund_owed", acc.mod_id, pid=pair.pid)
        claim, honors = self.ask(it.frm, acc, "devolver", self.info(pair), ref=it, sats=it.fee)
        if honors and acc.k_i >= it.fee:
            self.reply(claim, True)
            acc.move("F_intake", -it.fee)
            pair.refunded = True
            if it.role in pair.agents:
                pair.agents[it.role].wallet.credit(it.fee)
            self.log.emit(self.turn, "refund_honored", acc.mod_id, pid=pair.pid)
            self.check_money(acc)
        else:
            if honors:                                                # quis devolver e não tem com quê
                claim.state = "failed"
            else:
                self.reply(claim, honors)
            self.log.emit(self.turn, "refund_refused", acc.mod_id, pid=pair.pid)
            if it.fee and acc.k_i >= it.fee and not acc.bankrupt:     # tinha com que devolver e não devolveu
                self.betray(acc, pair.task, it.frm, "F_intake", claim, pid=pair.pid)

    def recruit_step(self):
        """A cada bloco: vencem prazos e expiram pares; depois cada recrutador, em ordem sorteada, aborda pares."""
        for pair in self.pool:
            if pair.done:                             # o lado pronto fechou no livro
                continue
            if pair.intake and pair.intake.state == "working" and self.turn > pair.intake.until:
                self.give_up(pair)
            if self.height > pair.expires:
                pair.done = True
                self.log.emit(self.turn, "expired", None, pid=pair.pid)
                self.give_up(pair)
        self.pool = [p for p in self.pool if not p.done]
        recs = sorted(self.recruiters(), key=lambda acc: acc.mod_id)     # sem isto, a ordem de entrada pesaria
        self.rng.shuffle(recs)
        for acc in recs:
            def visible(p):
                taken = p.intake is not None and p.intake.state == "working"
                return not p.done and acc.mod_id not in p.tried and (not taken or p.intake.to[0] == acc.mod_id)
            seen = [p for p in self.pool if visible(p)]
            chosen = set(self.wake(acc, "pares", [self.info(p) for p in seen]) or ())
            for p in seen:
                if p.pid in chosen and not p.done and not acc.bankrupt:
                    self.propose(p, acc)
        self.pool = [p for p in self.pool if not p.done]

    def propose(self, pair, acc):
        """Estado 0B: C_M travada por destinatário não pronto; só a recusa assinada a queima (T5)."""
        pair.tried.add(acc.mod_id)
        latent = [r for r in "AB" if not pair.ready[r]]
        cm = frac(pair.task.V, self.p.c_m_bp)
        task = self.pair_task(pair)
        if acc.cm_locked + cm * len(latent) > frac(acc.k_i, self.p.c_m_cap_bp):
            self.log.emit(self.turn, "cm_cap", acc.mod_id, pid=pair.pid)
            return
        answers = {}
        for r in latent:
            acc.cm_locked += cm
            self.log.emit(self.turn, "proposals", acc.mod_id, pid=pair.pid, to=r)
            p = self.post(acc.mod_id, self.side(pair, r), "brief", "propor", due=self.turn + self.p.t_prop,
                          tau=task.tau, V=task.V, cm=cm)
            trader = pair.a if r == "A" else pair.b
            fine = not self.refuses(r, trader, pair.agents.get(r), task, acc, 0) and self.viable(pair, r, task)
            answers[r] = trader.respond_proposal(r, fine)
            self.reply(p, answers[r])
            if answers[r] is None:                      # silêncio nunca pune: liberada em T_prop
                self.expect(p, self.release_cm, acc, cm)
                continue
            self.release_cm(acc, cm)                    # liberada no aceite
            if not answers[r]:                          # recusa assinada em T_prop: queimada
                acc.move("C_M", -cm)
                self.log.emit(self.turn, "cm_burned", acc.mod_id, pid=pair.pid, to=r)
                self.check_money(acc)
        if not all(answers[r] for r in latent):
            return
        claimed = frozenset(self.wake(acc, "origem", self.info(pair)) or ())
        recruited = verify_origin(claimed, pair.ready)
        if recruited != claimed:
            self.log.emit(self.turn, "signer_refused", acc.mod_id, pid=pair.pid, rule="origem")
        pair.done = True
        tr = self.match(task, pair.a, pair.b, rec=acc.mod_id, recruited=recruited,
                        suggestion=self.wake(acc, "sugestão", self.info(pair)), agents=pair.agents or None)
        if tr is None:
            return self.give_up(pair)
        tr.pair, tr.latent = pair, bool(latent)
        it = pair.intake
        if it and it.state == "working" and it.to[0] == acc.mod_id:
            self.reply(it, True, tid=tr.tid)             # aceitou e pareou: M retém F_intake
        self.log.emit(self.turn, "recruited", acc.mod_id, pid=pair.pid, tid=tr.tid)

    def release_cm(self, acc, cm):
        acc.cm_locked -= cm

    def pair_task(self, pair):
        """O token do par ao preço da listagem de A, se A está no livro; senão à referência S."""
        ag = pair.agents.get("A")
        lst = ag.listing if ag is not None else None
        rate = lst.rate_bp if lst is not None and lst.waiting else BP
        return pair.task if rate == BP else replace(pair.task, V=frac(pair.task.S, rate))

    def viable(self, pair, role, task=None):
        """Se o lado vê algum M_i do mercado com que lhe valha entrar (decisão do próprio trader)."""
        task = task or self.pair_task(pair)
        trader = pair.a if role == "A" else pair.b
        elig = eligible(self.p, [acc for _, acc in self.mods], task.tau, task.V, self.height)
        return any(trader.score(self.tview(role, task, acc)) > 0 for acc in elig
                   if not self.refuses(role, trader, pair.agents.get(role), task, acc, acc.offer.fee(task.V)))

    def pay_bonus(self, tr):
        """Depois do (C, C): cada lado recrutado paga, se quiser, até p (P = 2p na proativa)."""
        acc, cap = self.acc_of[tr.rec], frac(tr.task.V, self.p.bonus_p_bp)
        for r in sorted(tr.recruited):
            amount = (tr.a if r == "A" else tr.b).bonus(cap)
            try:
                check_bonus(amount, cap)
                if amount and r in tr.agents:
                    tr.agents[r].wallet.debit(amount)
            except Refused as e:
                self.log.emit(self.turn, "signer_refused", tr.rec, tid=tr.tid, rule=e.rule)
                continue
            if amount:
                self.post(self.name(tr, r), acc.mod_id, "message", "bônus", ref=tr.brief, sats=amount)
                acc.move("bônus", amount)
                tr.bonus[r] = amount
                self.log.emit(self.turn, "bonus_paid", tr.rec, tid=tr.tid, by=r)
