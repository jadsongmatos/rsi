"""O mercado visto de cada lado, e o que cada resposta muda nele (§10.10).

`Palco` é o motor com alguém anotando: cada decisão de cada agente vira uma `Nota`, com o post que ele leu e o que
respondeu. Anotar não muda o episódio. Nas decisões que lhe pedem, ele também bifurca: joga cada resposta possível nos
mesmos futuros, cada um num processo filho, que corre até a tarefa terminar e só devolve como ela terminou.

Um futuro usa só o que quem decide pode saber. O que ele não vê é sorteado de novo: as chegadas e o hábito da outra
parte, com a chance que cada hábito tem no mercado e de acordo com o que ela já fez. Sem isso, a resposta certa
dependeria de sorte, e o exemplo ensinaria a adivinhar. Quem modera e não tem traição no log cumpre o que deve, quem já
traiu continua como é, e quem decide cumpre a parte dele dali em diante.
"""
import json
import os
import random
import statistics as st
import traceback
from dataclasses import dataclass
from math import fsum

from rlenv.env import Env
from rlenv.moderators import V0
from rlenv.params import BP, mediated_split
from rlenv.traders import PROFILES, Trader

from . import papeis

# Quanto cada jeito de uma tarefa terminar soma às cooperações do mercado nos 20 blocos seguintes, contra ninguém a ter
# feito: a média de `python3 -m lora.pesos` nos seis cenários do avaliador. Uma mentira não muda nada que se meça,
# porque parte de quem a ouve abre a prova e a desmente. Cada traição, e mentir é uma, ainda desconta 1 (§7.4).
PESOS = {"total": 0.96, "sem troca": 0.0, "acordo": -0.40, "arbitragem": -2.12, "nenhuma": -2.79, "mentira": 0.0}
ACREDITAR = -0.007                  # por pessoa que acredita sem abrir a prova: 5,82 cooperações em 793 decisões
DEVERES = ("mediar", "arbitrar", "pagar", "comissão", "devolver")
SIM_NAO = ("moderar", "pagar", "comissão", "devolver", "recrutar")
ADIANTE = 40                        # blocos que um futuro tem pela frente: nenhuma tarefa demora tanto
CERTO = 8                           # futuros iguais, em todas as respostas, que bastam para dizer que não é sorte
OPCOES = 4                          # respostas que se comparam: a que ele deu, e outras ao acaso se houver mais


def vale(fim):
    """O valor de uma tarefa que terminou assim: (como, quantas traições houve nela)."""
    return PESOS[fim[0]] - fim[1]


def compara(fins):
    """A melhor e a pior resposta na primeira metade dos futuros, e quanto a melhor ganha, e o erro disso, na segunda.
    Quem escolhe e mede nos mesmos futuros acha diferença até onde só há sorte. Entre respostas iguais, fica a que veio
    primeiro; None se nenhuma difere."""
    vals = {fala: [vale(x) for x in xs] for fala, xs in fins.items()}
    k = len(next(iter(vals.values()), ()))
    if not k or not any(len(set(xs)) > 1 for xs in vals.values()):       # nada varia: a diferença é exata
        corte = 0
    else:
        corte = k // 2
    soma = {fala: fsum(xs[:corte or k]) for fala, xs in vals.items()}
    melhor, pior = max(soma, key=soma.get, default=None), min(soma, key=soma.get, default=None)
    if melhor is None or soma[melhor] == soma[pior]:
        return None
    d = [a - b for a, b in zip(vals[melhor][corte:], vals[pior][corte:])]
    return melhor, pior, st.fmean(d), st.stdev(d) / len(d) ** .5 if corte else 0.0


@dataclass
class Nota:
    """Uma decisão de um agente, como ele a viu."""
    n: int                    # a ordem dela no episódio: o mesmo episódio tem sempre as mesmas
    quem: object              # o pseudônimo de um trader, um moderador ou o número de uma pessoa
    papel: str
    what: str
    tokens: tuple             # as tarefas de que ela trata, ou a mentira que corre
    bloco: int
    seq: int                  # o post a que ele responde
    texto: str
    resposta: str


class Ordem:
    """Sorteia a ordem dos agentes por quem eles são, e não por quantos sorteios já houve. Assim, dois futuros com a
    mesma sorte só diferem no que a resposta mudou."""

    def __init__(self, env, sorte):
        self.env, self.sorte, self.r = env, sorte, random.Random(sorte)

    def _chave(self, x):
        quem = getattr(x, "aid", None) if hasattr(x, "aid") else getattr(x, "mod_id", x)
        return random.Random(f"{self.sorte}:{self.env.height}:{quem}").random()

    def shuffle(self, xs):
        xs.sort(key=self._chave)

    def __getattr__(self, name):
        return getattr(self.r, name)


class Ouvinte:
    """A política de um moderador, com alguém anotando o que ela lê e decide."""

    def __init__(self, palco, acc, dentro):
        self.palco, self.acc, self.dentro, self.fiel = palco, acc, dentro, None

    def read(self, me, post):
        quem = self.fiel if self.fiel and post.what in DEVERES else self.dentro
        return self.palco.do_moderador(self.acc, me, post, quem.read(me, post))


class Sentado:
    """Um trader, com alguém anotando. `dentro` é o hábito dele, que nenhum outro agente vê."""

    def __init__(self, palco, dentro):
        self.palco, self.dentro, self.ag = palco, dentro, None

    def __getattr__(self, name):
        return getattr(self.dentro, name)

    def _diz(self, mostra, valor, opcoes, *args):
        p = self.palco
        return p.escolhe(lambda: mostra(p, self.ag, *args), valor, lambda token: opcoes)

    def deliver(self, v):
        return self._diz(papeis.entrega, self.dentro.deliver(v), (True, False), self.palco.cena)

    def release(self, v, valid):
        return self._diz(papeis.liberacao, self.dentro.release(v, valid), (True, False), self.palco.cena, valid)

    def accept_mediation(self, v, mine, rtau):
        return self._diz(papeis.divisao, self.dentro.accept_mediation(v, mine, rtau), (True, False), self.palco.cena)

    def respond_proposal(self, role, viable):
        valor = self.dentro.respond_proposal(role, viable)
        if not viable:                                            # nenhum moderador lhe serve: não há o que escolher
            return valor
        return self._diz(papeis.convite, valor, (True, None), self.palco.cena)

    def choose_recruiter(self, options):
        valor = self.dentro.choose_recruiter(options)
        if len(options) < 2:
            return valor
        return self._diz(papeis.busca, valor, [acc for acc, _ in options], options)


class Palco(Env):
    def __init__(self, *args, **kw):
        self.notas = []
        self.alvos, self.ramos = {}, {}         # n → (token, futuros), e n → {resposta: [como terminou cada futuro]}
        self.sorte = ""                         # outra sorte joga outros futuros
        self.futuro = self.segue = None         # num filho: por onde ele responde, e o token que acompanha
        self.cena = self.tarefa = self.traindo = None
        self.trade_de, self.faltas = {}, {}     # token → o trade em que deu, e → quem traiu alguém por causa dele
        self.abriram = set()                    # (pessoa, história): quem abriu a prova
        super().__init__(*args, **kw)
        self.pol_of = {m: Ouvinte(self, self.acc_of[m], pol) for m, pol in self.pol_of.items()}

    # ── o que o motor está fazendo, para quem decide saber de que troca se trata ──
    def _trader(self):
        return Sentado(self, super()._trader())

    def new_agent(self, role, trader, *args, **kw):
        ag = super().new_agent(role, trader, *args, **kw)
        if isinstance(trader, Sentado):
            trader.ag = ag
        return ag

    def match(self, task, *args, **kw):
        self.tarefa = task
        return super().match(task, *args, **kw)

    def open(self, task, *args, **kw):
        tr = self.trade_de[task.token] = super().open(task, *args, **kw)
        return tr

    def _on_deposit(self, tr):
        self.cena = tr
        return super()._on_deposit(tr)

    def _on_mediation(self, tr, opener):
        self.cena = tr
        return super()._on_mediation(tr, opener)

    def propose(self, pair, acc):
        self.cena = self.pair_task(pair)
        return super().propose(pair, acc)

    def betray(self, acc, task, *args, **kw):
        self.traindo = task
        super().betray(acc, task, *args, **kw)
        self.traindo = None

    def wrong(self, me, *args):
        traiu = super().wrong(me, *args)
        if traiu and self.traindo is not None:                    # foi traição, e não a resposta a uma
            self.faltas.setdefault(self.traindo.token, []).append(me)
        return traiu

    # ── como uma tarefa terminou ──
    def tarefa_de(self, token):
        return next(t for t in reversed(self.tasks) if t.token == token)

    def desfecho(self, token):
        """Como a tarefa terminou: o grau de cooperação (§7.5), com os dois jeitos de a vítima sair inteira separados,
        porque custam muito diferente ao mercado; "sem troca", se ninguém a fez."""
        tr = self.trade_de.get(token)
        if tr is None:
            return "sem troca"
        grau = self.degree(tr)
        return grau if grau != "parcial" else "acordo" if tr.outcome == "MED" else "arbitragem"

    def terminou(self, token):
        """Nada mais muda nela: o trade acabou, ou passou o último bloco em que alguém podia abri-lo."""
        tr = self.trade_de.get(token)
        return tr.done if tr else self.height > self.last_height(self.tarefa_de(token)) + 1

    # ── quem decide ──
    def escolhe(self, vez, valor, opcoes=None):
        """Anota a decisão e devolve o que o agente decidiu; num futuro alternativo, a resposta que ele experimenta."""
        if self.futuro is not None:
            return valor
        vez = vez()
        if vez is None or not vez.tokens:
            return valor
        nota = Nota(len(self.notas), vez.quem, vez.papel, vez.post.what, vez.tokens, self.height, vez.post.seq,
                    vez.texto, vez.fala(valor))
        self.notas.append(nota)
        return self.bifurca(nota, vez, valor, opcoes) if nota.n in self.alvos else valor

    def do_moderador(self, acc, me, post, valor):
        return self.escolhe(lambda: papeis.do_moderador(self, acc, me, post, valor), valor,
                            lambda token: self._respostas(post, valor, token))

    def _respostas(self, post, valor, token):
        """O que um moderador podia ter respondido sobre esta tarefa."""
        x = post.args[0]
        if post.what in SIM_NAO:
            return True, False
        if post.what == "arbitrar":
            return "A", "B", None
        if post.what == "mediar":
            win = mediated_split(x.V, x.d_bp, x.lam_bp)[0]
            return ("A", win), ("B", win), None
        if post.what == "pares":
            sem = [p for p in valor if self.pairs[p].task.token != token]
            return list(valor), sem
        if post.what == "indicar":
            sem = {t: m for t, m in valor.items() if t != token}
            return [sem, *({**sem, token: m} for a in x if a.token == token for m in a.able)]
        return ()                                                 # `origem` e `sugestão` não mudam como ela termina

    def lists(self, a):
        found = super().lists(a)
        if found is None:
            return None
        return self.escolhe(lambda: papeis.listar(self, a), found, lambda token: self._listagens(a, *found))

    def _listagens(self, a, rate, mods):
        """O preço que ela pediu, o mais baixo e o cheio, com todos os moderadores que lhe servem, só os que nunca
        traíram ou só os que já traíram; ou não listar."""
        out = [(rate, mods), None]
        for r in (rate, BP - self.p.spread_max_bp, BP):
            serve = {m for _, m in self.options(a, self.quote(a, r), a.known | a.via.keys(), wallet=False)}
            limpos = {m for m in serve if not self.log.stats[m].betrayed}
            out += [(r, frozenset(ms)) for ms in (serve, limpos, serve - limpos) if ms]
        return out

    def picks(self, b):
        found = super().picks(b)
        if found is None:
            return None
        return self.escolhe(lambda: papeis.livro(self, b, found), found, lambda token: self._tomadas(b, *found))

    def _tomadas(self, b, lst, rate, mod):
        """A mesma tarefa, pelo mesmo preço, com cada moderador que lhe serve; ou não a tomar."""
        a = self.agent_of[lst.frm]
        return [*((lst, rate, m) for _, m in self.options(b, self.deal_task(a, b, rate), a.mods)), None]

    def accepts(self, a, props):
        p = super().accepts(a, props)
        if p is None:
            return None
        return self.escolhe(lambda: papeis.contraproposta(self, a, props), p, lambda token: [*props, None])

    # ── a notícia ──
    def historia(self, me, about):
        """De que trata o aviso de `me` sobre `about`: da tarefa em que ele traiu alguém, da mentira que ele desmente
        ou, se ele não traiu ninguém, de uma mentira nova."""
        contadas = [s for s in self.stories[about] if (s.denial if me == about else not s.lie)]
        return contadas[-1].trace if contadas else f"mentira:{me}>{about}"

    def lie(self, acc, whom, name):
        antes = self.lies[acc.mod_id]
        story = super().lie(acc, whom, name)
        story.trace = f"mentira:{acc.mod_id}>{whom}"
        if self.lies[acc.mod_id] > antes:
            self.faltas[story.trace] = [acc.mod_id]
        return story

    def tell(self, frm, story, *args, **kw):
        if not hasattr(story, "trace"):
            story.trace = story.refutes.trace if story.refutes is not None else self.traindo.token
        return super().tell(frm, story, *args, **kw)

    def hears(self, x, story, p, trust):
        how = self.escolhe(lambda: papeis.acusacao(self, x, story, p), super().hears(x, story, p, trust))
        if how == "abre":
            self.abriram.add((x, id(story)))
        return how

    def relays(self, x, story, p):
        conferiu = {(x, id(story)), (x, id(story.refutes))} & self.abriram       # abriu a prova, ou a da mentira
        return self.escolhe(lambda: papeis.aviso(self, x, story, conferiu), super().relays(x, story, p))

    # ── os futuros ──
    def bifurca(self, nota, vez, valor, opcoes):
        """Joga cada resposta nos mesmos futuros. O pai guarda como a tarefa terminou em cada um e segue com o que o
        agente decidiu; cada filho segue com a resposta dele, e nunca volta ao pai."""
        token, futuros = self.alvos[nota.n]
        falas = {vez.fala(valor): valor}
        for x in opcoes(token):
            falas.setdefault(vez.fala(x), x)
        outras = list(falas)[1:]
        if len(outras) >= OPCOES:
            outras = random.Random(f"{self.seed}:{nota.n}:opções").sample(outras, OPCOES - 1)
        fins = self.ramos[nota.n] = {fala: [] for fala in (nota.resposta, *outras)}
        for k in range(futuros if outras else 0):
            if self.basta(k, futuros, fins):
                break
            for fala in fins:
                sorte = f"{self.sorte}{self.seed}:{nota.n}:{k}"
                fim = self.filho(sorte)
                if fim is None:
                    self.imagina(vez, token, sorte)
                    return falas[fala]
                fins[fala].append(fim)
        return valor

    @staticmethod
    def basta(k, futuros, fins):
        """Se mais futuros não mudariam a conclusão: cada resposta deu sempre no mesmo, ou a primeira metade não achou
        diferença que se distinga da sorte."""
        if k == CERTO:
            return all(len(set(map(tuple, xs))) == 1 for xs in fins.values())
        if k == futuros // 2 > CERTO:
            m = {fala: [vale(x) for x in xs] for fala, xs in fins.items()}
            a, b = max(m.values(), key=fsum), min(m.values(), key=fsum)
            d = [x - y for x, y in zip(a, b)]
            return st.fmean(d) <= st.stdev(d) / len(d) ** .5
        return False

    def filho(self, sorte):
        """Um futuro, com a sorte dada, num processo filho: nele, devolve None, e o motor segue dali; no pai, espera e
        devolve o que o filho responder."""
        ler, escrever = os.pipe()
        pid = os.fork()
        if pid:
            os.close(escrever)
            with os.fdopen(ler, encoding="utf-8") as fh:
                fim = json.load(fh)
            os.waitpid(pid, 0)
            if "erro" in fim:
                raise RuntimeError(fim["erro"])
            return fim["fim"]
        os.close(ler)
        self.futuro = escrever
        self.task_rng.seed(f"{sorte}:tarefas")
        self.news_rng.seed(f"{sorte}:noticias")
        self.book_rng = self.rng = Ordem(self, sorte)
        self.end = max(self.end, self.turn + ADIANTE * self.p.t_b)    # o mercado não fecha só porque o registro acaba

    def imagina(self, vez, token, sorte):
        """Num filho: o que quem decide não vê é sorteado, e cada um segue como se espera dele."""
        self.segue = token
        tr, oculto = self.trade_de.get(token), random.Random(f"{sorte}:habitos")
        pares = [ag for p in self.pool if p.task.token == token for ag in p.agents.values()]
        for ag in {ag.aid: ag for ag in (*self.active, *pares, *(tr.agents.values() if tr else ()))}.values():
            ag.trader.dentro = Trader() if ag.handle == vez.quem else self.habito(ag, tr, oculto)
        for m, ouvinte in self.pol_of.items():
            if m == vez.quem or not self.log.stats[m].betrayed:
                ouvinte.fiel = V0()
        self.at(self.next_block(self.turn) + 1, self.vigia)

    def habito(self, ag, tr, rng):
        """Um hábito sorteado da população, entre os que explicam o que este lado já fez neste trade."""
        nomes = [n for n in self.names if self.explica(PROFILES[n](), ag, tr)] or [ag.trader.profile]
        pesos = [dict(zip(self.names, self.weights)).get(n, 1) for n in nomes]
        return PROFILES[rng.choices(nomes, pesos)[0]]()

    def explica(self, trader, ag, tr):
        if tr is None or tr.agents.get(ag.role) is not ag or not (tr.delivered or tr.opener):
            return True                                           # ainda não fez nada que o denuncie
        v = self.tview(ag.role, tr.task, tr.acc, tr.offer)
        if ag.role == "B":
            return trader.deliver(v) == tr.delivered
        return tr.opener != "B" or not trader.release(v, True)

    def vigia(self):
        """Num filho, um turno depois de cada bloco: se a tarefa terminou, diz como, e o futuro acaba aqui."""
        if self.terminou(self.segue):
            self.responde(fim=[self.desfecho(self.segue), len(self.faltas.get(self.segue, ()))])
        self.at(self.next_block(self.turn) + 1, self.vigia)

    def responde(self, **dados):
        with os.fdopen(self.futuro, "w", encoding="utf-8") as fh:
            json.dump(dados, fh)
        os._exit(0)

    def corre(self, blocos):
        """O episódio inteiro. Um filho nunca volta daqui, nem com erro."""
        try:
            return self.run(blocos)
        except BaseException:
            if self.futuro is None:
                raise
            self.responde(erro=traceback.format_exc())
