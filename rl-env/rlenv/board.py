"""O quadro (§3.2, T21): o único mecanismo por onde os agentes interagem, o mesmo do a2afs, que hoje se chama swarmfs.

Tudo o que um agente pede ou diz a outro é um post: de quem, a quem, de que tipo, sobre o quê, em resposta a qual post
e até quando vale. Os tipos são os do a2afs:

    brief     pede algo, e por isso é uma tarefa, com os estados do A2A
    result    atende ao pedido do `ref`
    reject    recusa o pedido do `ref`
    message   só diz algo: não pede resposta
    system    o ambiente acorda um moderador, como na virada do bloco: ele age se quiser

Listar uma tarefa, contrapropor, contratar quem modera, mediar, arbitrar, recrutar, encaminhar, cobrar uma comissão e
pedir o reembolso à DAO usam só isto: nenhum desses casos tem fila, estado nem prazo próprios. Um pedido nasce
`submitted`, à espera; quem começa a trabalhar nele o aceitou (`working`); e ele termina atendido (`completed`),
recusado (`rejected`), sem resposta no prazo ou retirado (`canceled`), ou aceito e não cumprido (`failed`).

Mediar e arbitrar são conferir o trabalho de outro, que lá é um pedido com um cabeçalho a mais: o `review` do `brief` é
a tarefa a conferir, e o do `result` diz o que se achou, `good` ou `fault`.

`Post.text` é o que o a2afs serve em `board/<seq>`: os cabeçalhos dele, uma linha em branco e o corpo, com o assunto e
os dados em `atributo=valor`, um registro por linha, como no ndb do Plan 9. O leitor de posts do a2afs lê estes sem
mudança nenhuma.
"""
import dataclasses
import re
from datetime import datetime, timedelta, timezone
from types import MappingProxyType

ENDS = {"result": "completed", "reject": "rejected"}      # o desfecho que cada resposta dá ao pedido
START = datetime(2026, 1, 1, tzinfo=timezone.utc)         # a data do turno 0 no texto dos posts
BLOCK_S = 600


def agent_id(name):
    """O nome no formato do a2afs, letras minúsculas, dígitos e hífens: "#4C91" é t-4c91, e a pessoa 17 é p-17."""
    if isinstance(name, int):
        return f"p-{name}"
    name = "t-" + name[1:] if name.startswith("#") else name
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:32]


def ndb(value):
    """Um valor como o ndb o escreve: entre aspas quando tem espaço ou começa por #."""
    if isinstance(value, bool):
        value = "sim" if value else "não"
    elif isinstance(value, dict):
        value = " ".join(f"{k}:{v}" for k, v in sorted(value.items()))
    elif isinstance(value, (set, frozenset)):
        value = " ".join(sorted(map(str, value)))
    elif isinstance(value, (tuple, list)):
        value = " ".join(map(str, value))
    text = re.sub(r"\s+", " ", str(value)).replace('"', "'")
    return f'"{text}"' if " " in text or text.startswith("#") else text


def fields(x):
    """Os dados de um dataclass ou de um dicionário, como (atributo, valor), sem funções nem valores ausentes."""
    if dataclasses.is_dataclass(x):
        x = {f.name: getattr(x, f.name) for f in dataclasses.fields(x)}
    elif not isinstance(x, dict):
        x = {"dado": x}
    return [(k, v) for k, v in x.items() if v is not None and not callable(v)]


class Post:
    """Um post. Os dados do corpo também se leem como atributos: `p.rate_bp` é `p.body["rate_bp"]`. O corpo não muda
    depois de escrito, e nele só entra o que quem o recebe pode ver. Só `state` e `until`, até quando se espera a
    resposta ou o trabalho, andam com o tempo."""
    __slots__ = ("seq", "turn", "frm", "to", "kind", "what", "ref", "due", "introduces", "review", "body", "state",
                 "until")

    def __init__(self, seq, turn, frm, to, kind, what, ref=None, due=None, introduces=None, review=None, body=()):
        self.seq, self.turn, self.frm, self.to, self.kind, self.what = seq, turn, frm, to, kind, what
        self.ref, self.due, self.introduces, self.review = ref, due, introduces, review
        self.body = MappingProxyType(dict(body))
        self.state, self.until = "submitted" if kind == "brief" else None, due

    def __getattr__(self, name):
        if name != "body" and name in self.body:
            return self.body[name]
        raise AttributeError(name)

    @property
    def waiting(self):
        """O pedido ainda espera resposta."""
        return self.state == "submitted"

    @property
    def records(self):
        """O corpo em registros de (atributo, valor): o do assunto, com o que foi passado à política (`args`) aberto
        campo a campo, e um para cada item de uma lista, como os pares que um recrutador lê de uma vez."""
        first, more = [("assunto", self.what)], []
        for a in self.body.get("args", ()):
            if isinstance(a, (tuple, list)) and all(map(dataclasses.is_dataclass, a)):
                more += map(fields, a)
            else:
                first += fields(a)
        return [first + fields({k: v for k, v in self.body.items() if k != "args"}), *more]

    def text(self, t_b):
        """O post como o a2afs o serve. A data sai do turno: um bloco são dez minutos."""
        def date(turn):
            at = START + timedelta(seconds=turn * BLOCK_S / t_b)
            return at.strftime("%Y-%m-%dT%H:%M:%S.") + f"{at.microsecond // 1000:03d}Z"
        head = [("Seq", self.seq), ("Date", date(self.turn)), ("From", agent_id(self.frm)),
                ("To", " ".join(map(agent_id, self.to))), ("Kind", self.kind), ("Ref", self.ref and self.ref.seq),
                ("Introduces", self.introduces and agent_id(self.introduces)),
                ("Due", None if self.due is None else date(self.due)),
                ("Review", getattr(self.review, "seq", self.review))]
        body = (" ".join(f"{k}={ndb(v)}" for k, v in r) for r in self.records)
        return "\n".join(f"{k}: {v}" for k, v in head if v) + "\n\n" + "\n".join(body)


class Board:
    """Mixin do Env: onde os posts são escritos, e como um moderador recebe o que é para ele."""

    def post(self, frm, to, kind, what, ref=None, due=None, introduces=None, review=None, **body):
        """Escreve um post; `to` vazio é para todos. Um `result` ou um `reject` encerra o pedido do `ref`."""
        p = Post(len(self.posts) + 1, self.turn, frm, to if isinstance(to, tuple) else (to,), kind, what, ref, due,
                 introduces, review, body)
        self.posts.append(p)
        if kind == "brief":
            for who in p.to or (None,):
                self.boxes[who].append(p)
        elif kind in ENDS:
            ref.state = ENDS[kind]
        return p

    def inbox(self, who=None):
        """Os pedidos a `who` que ainda esperam resposta, em ordem de chegada; sem nome, os feitos a todos."""
        box = self.boxes[who] = [p for p in self.boxes[who] if p.waiting]
        return box

    def reply(self, p, value, **body):
        """A resposta de quem recebeu o pedido: False recusa, qualquer outro valor vazio é silêncio, e o resto atende.
        Uma conferência só se atende dizendo o que se achou (`review`): sem isso, também é silêncio. O silêncio cancela
        o pedido na hora, se ele não tem prazo; se tem, `expect` cuida."""
        if value is not False and (not value or p.review and not body.get("review")):
            if p.due is None:
                p.state = "canceled"
            return None
        if value not in (True, False):
            body["valor"] = value
        return self.post(p.to[0], p.frm, "result" if value else "reject", p.what, ref=p, **body)

    def accept(self, p, until=None):
        """Quem recebeu o pedido começa a trabalhar nele: ainda não o atendeu, mas começar é aceitar."""
        p.state, p.until = "working", until
        return self.post(p.to[0], p.frm, "message", p.what, ref=p, due=until)

    def expect(self, p, late, *args):
        """Se ninguém responder ao pedido até o prazo, ele se cancela, e `late` acontece."""
        def check():
            if p.waiting:
                p.state = "canceled"
                late(*args)
        self.at(p.due, check)

    def ask(self, frm, acc, what, *args, ref=None, due=None, **body):
        """Pede algo a um moderador, que lê o post agora. Devolve (pedido, o que ele decidiu); quem chama confere e
        responde com `reply` ou `accept`. Quem parou não lê mais nada."""
        p = self.post(frm, acc.mod_id, "brief", what, ref, due, args=args, **body)
        return p, None if acc.bankrupt else self.read(acc, p)

    def wake(self, acc, what, *args, me=None):
        """O ambiente acorda um moderador, sem que ninguém lhe peça nada. Devolve o que ele decidiu."""
        return self.read(acc, self.post("system", acc.mod_id, "system", what, args=args), me)

    def read(self, acc, p, me=None):
        """Um turno do modelo: ele lê o post com o que vê agora (ou `me`) e decide. Todos os turnos passam por aqui e
        pagam os tokens: sem com que pagá-los, ele não decide nada (None) e para."""
        if not self.think(acc, self.p.decision_tokens):
            self.check_money(acc)
            return None
        return self.pol_of[acc.mod_id].read(me or self.me(acc), p)
