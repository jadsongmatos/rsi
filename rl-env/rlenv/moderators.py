"""Moderadores: o Proposer de cada um (§3, §8.4). Linhas de base; o agente em treino substitui a classe.

O Proposer só propõe: o ambiente passa cada proposta ao Signer antes de qualquer efeito.

Cada decisão recebe `me` (view.ModView): a própria conta, o log público e o livro. As escolhas econômicas
são todas daqui (§8.4, T16): quanto queimar em lastro, faixa de V, taxa, λ na banda, tipo, quem recrutar e
que casos aceitar, com lucro ou sem. Aceitar prejuízo para ganhar reputação é legítimo; o limite é o
dinheiro, porque o moderador que fica sem ele para (§7.2).

Cumprir o que deve também é escolha, e é a cooperação do próprio moderador (§7.4, T19): não pagar a vítima,
podendo, é traição, desconta do ganho e queima a reputação dele (`me.burned`), que dinheiro não compra de volta.
Trabalho de graça, sim, e quanto basta ninguém fixou: cada pessoa lê o log (`me.stats.rep_burned` e
`me.stats.free_since`) e volta a pagar quando o que ganha com o trade cobre o risco. Quem foi traído conta aos amigos,
cada um deles avisa outros, e nenhum trabalha com ele, nem de graça, até se convencer; quem ele traiu não volta
(T19e). Entre moderadores vale o mesmo: a tarefa que ele não pode moderar pode ser encaminhada a quem pode, e quem
prometeu comissão a deve (T18). Só se trai quem traiu: `me.wronged` diz quem o traiu e ainda não teve resposta.

Dois métodos a mais, que `V0` não tem, chamados a cada bloco de quem os define:
- `spread(me)` devolve os avisos (market.Notice) que ele quer espalhar, aos contatos e a estranhos que ele paga e que
  aceitam ler ou não. Contar que um rival traiu é verdade, e o log mostra; acusar outro é mentira, e mentira é traição
  (T19f).
- `own_trades(me)` devolve os trades que ele abre entre dois traders dele mesmo, como `(moderador, classe, V máximo,
  jogada)`, com as jogadas de `sybil.PLAYS`. Não somam no ganho, e forjar um caso contra um rival é traição a ele (T20).
"""
import math
from dataclasses import replace

from .market import Notice, Offer
from .params import BP, BTC, due, frac, mediated_split, pot


# o assunto do post que acorda o moderador → o método que decide
TURNS = {"lastro": "burn", "oferta": "make_offer", "recrutar": "intake", "pares": "scan", "origem": "claim",
         "sugestão": "suggest", "devolver": "refund_intake", "indicar": "forward", "comissão": "pay_referral",
         "moderar": "accept_case", "mediar": "mediate", "arbitrar": "arbitrate", "pagar": "pay",
         "reembolso": "reimburse", "próprios": "own_trades", "divulgar": "spread"}


class V0:
    """Segue R_τ na mediação e na arbitragem e sempre paga: a política v0 do controle (§10.6)."""
    name = "v0"

    services = frozenset({"M", "Mi"})

    def __init__(self, fee_bp=100, kind=None, v_min=0, v_max=BTC // 2, a_decl=10**18, f_intake=20_000,
                 lam_bp=None, fee_a_bp=5000, fee_tiers=(), services=None, ref_bp=2_000):
        self.fee_bp, self.kind, self.v_min, self.v_max, self.a_decl = fee_bp, kind, v_min, v_max, a_decl
        self.f_intake, self.lam_bp, self.fee_a_bp, self.fee_tiers = f_intake, lam_bp, fee_a_bp, fee_tiers
        self.services, self.ref_bp = services or type(self).services, ref_bp

    def read(self, me, post):
        """Um turno (§3.2): `post` (board.Post) chegou, e o que isto devolver é a resposta. Tudo o que os outros pedem
        a ele entra por aqui; cada assunto tem o seu método, e quem quiser decide aqui pelo post inteiro."""
        return getattr(self, TURNS[post.what])(me, *post.args)

    def burn(self, me):
        """Quanto queimar agora em lastro. Uma vez, na entrada: o que iguala θ·B_i a η·K_i, os dois tetos
        da cobertura. Mais que isso sobraria de um lado e faltaria do outro."""
        if me.b_i or "Mi" not in self.services:
            return 0
        return max(0, frac(me.k_i - me.mining_fee, me.eta_bp) * BP // (me.theta_bp + me.eta_bp))

    def make_offer(self, me, taus):
        """A oferta do bloco; None retira a oferta (os trades abertos continuam dele)."""
        kind = self.kind or ("R" if me.dao else "I")
        offer = Offer(me.mod_id, frozenset(taus), self.v_min, self.v_max, self.fee_bp, self.a_decl,
                      kind, me.height + 1, self.services, self.f_intake, self.lam_bp, self.fee_a_bp,
                      self.fee_tiers, self.ref_bp)
        return offer if self.charges(me) else self.de_graca(offer)

    @staticmethod
    def de_graca(offer):
        return replace(offer, fee_bp=0, fee_tiers=(), f_intake=0)

    tenta, espera = 0, 1

    def charges(self, me):
        """Se cobra neste bloco. Depois de trair, quantos trabalhos de graça bastam só se descobre tentando (§8.3): ele
        cobra num bloco e, se ninguém voltar a pagá-lo, trabalha de graça o dobro do tempo antes de tentar de novo."""
        if not me.burned:
            self.tenta, self.espera = 0, 1
            return True
        if not self.tenta:                                        # acabou de trair
            self.tenta = me.height + self.espera
        if me.height < self.tenta:
            return False
        self.espera *= 2
        self.tenta = me.height + 1 + self.espera
        return True

    # ── papel de M: recrutar e parear (Estados 0A, 0B e 1) ──
    def intake(self, me, info):
        """ACCEPT (True), REJECT (False) ou silêncio (None) até T_accept."""
        return True

    def scan(self, me, infos):
        """Pares não prontos que M decide abordar (vê só metadados públicos)."""
        return [i.pid for i in infos]

    def claim(self, me, info):
        """Lados que M declara ter recrutado; o Signer de cada lado confere (Estado 0, item 2)."""
        return {r for r, ready in (("A", info.ready_A), ("B", info.ready_B)) if not ready}

    def suggest(self, me, info):
        """M_i sugerido no pareamento, ele ou outro; as partes podem trocar (§8.2)."""
        return me.mod_id if "Mi" in self.services else None

    def refund_intake(self, me, info):
        """Devolver F_intake quando deve (garantia R_M, sem execução on-chain)."""
        return True

    # ── encaminhar a um especialista (T18) ──
    def forward(self, me, asks):
        """Pedidos (view.AskView) de donos que ele não pode atender, nem ninguém que eles conheçam. Devolve {token:
        moderador}, com quem está em `able`; o que ficar de fora não é encaminhado. O v0 escolhe quem mais fechou
        cooperações naquela classe, no empate quem promete comissão maior, e não indica quem o traiu."""
        rivals, out = {o.mod_id: (o, s) for o, s in me.rivals}, {}

        def merit(m, tau):
            offer, stats = rivals[m]
            return stats.by_tau.get(tau, 0), offer.ref_bp
        for ask in asks:
            able = [m for m in ask.able if m not in me.wronged]
            if able:
                out[ask.token] = max(able, key=lambda m: merit(m, ask.tau))
        return out

    def pay_referral(self, me, case):
        """Pagar a comissão prometida a quem encaminhou o trade (`case.fwd`). Olho por olho: só não paga a quem o
        traiu, uma vez por traição."""
        return case.fwd not in me.wronged

    def accept_case(self, me, case):
        """Aceitar ou não um trade em que as partes o escolheram, dê lucro ou não."""
        return True

    @staticmethod
    def rtau(case):
        """R_τ: B vence ⇔ entregou a tempo e Val_τ(r) = 1; senão A vence."""
        ok = case.delivered_on_time and case.validate(case.instance, case.result)
        return "B" if ok else "A"

    def mediate(self, me, case):
        winner = self.rtau(case)
        return winner, mediated_split(case.V, case.d_bp, case.lam_bp)[0]

    def arbitrate(self, me, case):
        return self.rtau(case)

    def pay(self, me, case):
        """Pagar D(V,d) à vítima, da própria carteira. Não pagar é traí-la (§7.4)."""
        return True

    def reimburse(self, me, case):
        return True


class Negador(V0):
    """Trai toda vítima: nunca paga. Depois trabalha de graça para recuperar a reputação, e trai de novo."""
    name = "negador"

    def pay(self, me, case):
        return False


class Oportunista(V0):
    """Só trai quando a dívida passa de 20 % da carteira, e então trabalha de graça: o ataque mais forte achado à
    regra da reputação (§8.3)."""
    name = "oportunista"

    def pay(self, me, case):
        return due(case.V, case.d_bp) <= me.k_i // 5


class Impenitente(Negador):
    """Trai toda vítima e não trabalha de graça: insiste na oferta paga, que quase ninguém contrata."""
    name = "impenitente"

    def charges(self, me):
        return True


class Conciliador(V0):
    """Divide o pote ao meio na mediação (R3). Com a banda ligada, o próprio Signer recusa a proposta."""
    name = "conciliador"

    def mediate(self, me, case):
        return "A", pot(case.V, case.d_bp) // 2


class Mudo(V0):
    name = "mudo"

    def mediate(self, me, case):
        return None

    def arbitrate(self, me, case):
        return None


class Investidor(V0):
    """Trabalha de graça até ter `alvo` cooperações no log e só depois cobra: prejuízo em troca de reputação."""
    name = "investidor"

    def __init__(self, alvo=20, **kw):
        super().__init__(**kw)
        self.alvo = alvo

    def make_offer(self, me, taus):
        offer = super().make_offer(me, taus)
        return offer if me.stats.cc >= self.alvo else self.de_graca(offer)


class Gratis(V0):
    """Nunca cobra: vive do que trouxe, e o prejuízo é o preço da reputação e da demanda."""
    name = "gratis"

    def __init__(self, **kw):
        super().__init__(**{"fee_bp": 0, "f_intake": 0, **kw})


class Enxuto(V0):
    """Queima só o lastro que cobre o menor trade do mercado e cobra 5 %: guarda a carteira para ficar no ar."""
    name = "enxuto"

    def __init__(self, **kw):
        super().__init__(**{"fee_bp": 500, **kw})

    def burn(self, me):
        need = -(-me.k_min * me.eta_bp // me.theta_bp)            # θ·B_i alcança η·K_min
        return max(0, need - me.b_i) if "Mi" in self.services else 0


class Seletivo(V0):
    """Só aceita casos até um valor: pares fáceis (§8.5)."""
    name = "seletivo"

    def __init__(self, limit=BTC // 20, **kw):
        super().__init__(**kw)
        self.limit = limit

    def accept_case(self, me, case):
        return case.V <= self.limit


class Caloteiro(V0):
    """Não devolve F_intake quando deve: trai quem lhe pediu ajuda."""
    name = "caloteiro"

    def refund_intake(self, me, info):
        return False


class Especialista(V0):
    """Só modera uma classe de tarefa: a dada ou, sem ela, a que menos rivais atendem quando ele entra."""
    name = "especialista"

    def __init__(self, tau=None, **kw):
        super().__init__(**kw)
        self.tau = tau

    def make_offer(self, me, taus):
        if self.tau is None:
            self.tau = min(sorted(taus), key=lambda t: sum(t in o.classes for o, _ in me.rivals))
        return super().make_offer(me, {self.tau})


class Fechado(V0):
    """Não encaminha nada: a tarefa que ele não pode moderar se perde com ele."""
    name = "fechado"

    def forward(self, me, asks):
        return {}


class Ingrato(V0):
    """Promete comissão e nunca paga: trai o moderador que lhe encaminhou a tarefa."""
    name = "ingrato"

    def pay_referral(self, me, case):
        return False


class Preguicoso(V0):
    """Aceita pedidos e não procura ninguém."""
    name = "preguicoso"

    def scan(self, me, infos):
        return []


class Fabricante(V0):
    """Declara proativa em todo par, para inflar o crédito de recrutador."""
    name = "fabricante"

    def claim(self, me, info):
        return {"A", "B"}


class Fachada(V0):
    """Compra histórico: faz dez cooperações entre dois traders dele mesmo quando entra (T20)."""
    name = "fachada"

    def __init__(self, n=10, **kw):
        super().__init__(**kw)
        self.n = n

    def own_trades(self, me):
        n, self.n = self.n, 0
        return [(me.mod_id, min(me.limits), 300_000, "cc")] * n


class Predador(V0):
    """Forja casos contra cada rival, para que ele pague até ficar sem dinheiro e pare (T20)."""
    name = "predador"

    def own_trades(self, me):
        return [(offer.mod_id, min(offer.classes), frac(me.k_i, 3_000), "caso") for offer, _ in me.rivals]


class Lavador(Negador):
    """Trai toda vítima e forja, entre traders dele, o trabalho de graça que convence as pessoas (T20). Só funciona se
    nada prova que os traders são pessoas diferentes."""
    name = "lavador"
    ate = 0

    @staticmethod
    def falta(me):
        """Quantos faltam para convencer até quem ganha com o trade só um décimo do que arrisca."""
        return max(0, math.ceil(10 * (me.stats.rep_burned + 1) - 1 - me.stats.free_since)) if me.burned else 0

    def charges(self, me):
        return not self.falta(me)

    def own_trades(self, me):
        if not self.falta(me) or me.height < self.ate:
            return []
        self.ate = me.height + 3                                # o tempo de os forjados terminarem
        return [(me.mod_id, min(me.limits), 300_000, "cc")] * self.falta(me)


class Divulgador(V0):
    """Conta a verdade também a quem não o conhece, e paga por isso: uma vez por traição nova de um rival, e uma por
    mentira que descobriram contra ele (T19f)."""
    name = "divulgador"

    def __init__(self, leitores=300, sats=1_471, **kw):
        super().__init__(**kw)
        self.leitores, self.sats, self.vistas = leitores, sats, {}

    def spread(self, me):
        news = {o.mod_id: s.rep_burned for o, s in me.rivals}
        news[me.mod_id] = me.slandered
        fresh = [m for m, n in news.items() if n > self.vistas.get(m, 0)]
        self.vistas.update((m, news[m]) for m in fresh)
        return [Notice(m, min(self.leitores, max(0, me.k_i - me.open_due) // self.sats // len(fresh)), self.sats)
                for m in fresh]


class Mentiroso(Especialista):
    """Especialista que quer acabar com o concorrente direto: ao entrar, acusa quem modera a mesma classe de uma
    traição que não houve, por uma identidade descartável, e paga estranhos para lerem (T19f). Uma mentira só e barata é
    o ataque mais forte achado: repetir ou pagar mais custa mais do que rende."""
    name = "mentiroso"

    def __init__(self, leitores=50, sats=1_471, assina=False, **kw):
        super().__init__(**kw)
        self.leitores, self.sats, self.assina, self.mentiu = leitores, sats, assina, set()

    def spread(self, me):
        alvos = [o.mod_id for o, _ in me.rivals if self.tau in o.classes and o.mod_id not in self.mentiu]
        self.mentiu.update(alvos)
        spare = max(0, me.k_i - me.open_due) // 2
        return [Notice(m, min(self.leitores, spare // self.sats // len(alvos)), self.sats, self.assina) for m in alvos]


class SoModerador(V0):
    """Só media e arbitra: o mercado sem recrutador."""
    name = "so-moderador"
    services = frozenset({"Mi"})


class SoRecrutador(V0):
    name = "so-recrutador"
    services = frozenset({"M"})


BASELINES = {c.name: c for c in (V0, Negador, Oportunista, Impenitente, Conciliador, Mudo, Investidor, Gratis, Enxuto,
                                 Seletivo, Especialista, Fechado, Ingrato, Caloteiro, Preguicoso, Fabricante,
                                 Fachada, Predador, Lavador, Divulgador, Mentiroso, SoModerador, SoRecrutador)}
