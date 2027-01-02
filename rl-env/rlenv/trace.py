"""Trace de um episódio, para investigar depois: um JSON por linha, gravado por `rlenv.run --traces PASTA`.

O log público tem só o que todos veriam. O trace junta a ele, na ordem em que aconteceu, o que só o ambiente sabe:
cada post do quadro (board.py), o que cada moderador decidiu ao ler cada um, cada movimento da carteira dele com o
saldo, quem ficou sabendo de cada traição e, no fim, a verdade de cada trade. Gravar não muda o episódio.

Campo `ev` de cada linha: `episodio` (a primeira: mundo, semente, políticas, parâmetros), os eventos do log público,
`post`, `decisao` (com o `post` que o moderador leu), `carteira`, `boca_a_boca` (um por aviso, com `mentira` se for),
`mentiu` (quem mentiu, mesmo que o log não saiba), `caso_falso`, `trade` (um por trade, no fim, com quanto ele teve de
`cooperação`: total, parcial ou nenhuma) e `relatorio` (a última).
"""
import dataclasses
import gzip
import json


def plain(x):
    """O que o JSON não sabe escrever."""
    if dataclasses.is_dataclass(x):
        return {f.name: getattr(x, f.name) for f in dataclasses.fields(x)}
    if isinstance(x, (set, frozenset)):
        return sorted(x, key=str)
    if isinstance(x, bytes):
        return x.hex()
    return x.__qualname__ if callable(x) else repr(x)       # o repr de uma função tem o endereço de memória


class Trace:
    def __init__(self, env, **head):
        """Começa a gravar: tem de ser criado antes de `env.run`."""
        self.env, self.lines = env, []
        self.add("episodio", None, **head)
        self.watch(env.log, "emit", lambda out, turn, kind, mod=None, **data: self.add(kind, mod, **data))
        self.watch(env, "post", lambda p, *args, **kw: self.add(
            "post", None, seq=p.seq, tipo=p.kind, assunto=p.what, de=p.frm, para=p.to, ref=p.ref and p.ref.seq,
            ate=p.due, apresenta=p.introduces, parecer=getattr(p.review, "seq", p.review), dados=dict(p.body)))
        self.watch(env, "read", lambda out, acc, p, me=None: self.add(
            "decisao", acc.mod_id, post=p.seq, assunto=p.what, resposta=out))
        self.watch(env, "tell", lambda out, frm, story, to, ref, trust=None: self.add(
            "boca_a_boca", story.about, de=frm, avisou=len(to), ouviram=out, sabem=len(env.shunned[story.about]),
            mentira=story.lie))
        self.watch(env, "lie", lambda out, acc, whom, name: self.add("mentiu", acc.mod_id, contra=whom, como=name))
        self.watch(env, "false_case", lambda out, tr: self.add(
            "caso_falso", tr.owner.mod_id, contra=tr.acc.mod_id, tid=tr.tid))
        for _, acc in env.mods:
            self.watch(acc, "move", lambda out, reason, amount, acc=acc: self.add(
                "carteira", acc.mod_id, motivo=reason, sats=amount, saldo=acc.k_i))

    def add(self, ev, mod, **data):
        t = self.env.turn
        self.lines.append(self.dump({"turno": t, "bloco": t // self.env.p.t_b, "ev": ev, "mod": mod, **data}))

    @staticmethod
    def dump(line):
        return json.dumps(line, ensure_ascii=False, default=plain)

    @staticmethod
    def watch(obj, name, after):
        """Chama `after` depois de cada chamada do método, só neste objeto."""
        inner = getattr(obj, name)

        def wrapped(*args, **kw):
            out = inner(*args, **kw)
            after(out, *args, **kw)
            return out
        setattr(obj, name, wrapped)

    def save(self, path, report):
        """Grava o arquivo comprimido, igual byte a byte para o mesmo episódio."""
        for tr in self.env.trades:
            t = tr.task
            self.add("trade", tr.acc.mod_id, tid=tr.tid, post=tr.brief.seq, token=t.token, tau=t.tau, V=t.V,
                     u_A=t.u_A, c_B=t.c_B, dono=tr.owner and tr.owner.mod_id, fim=tr.outcome,
                     vitima=self.env.rtau(tr) if tr.commit else None, veredito=tr.verdict, pago=tr.paid,
                     cooperação=self.env.degree(tr))
        self.add("relatorio", None, **report)
        with open(path, "wb") as raw, gzip.GzipFile("", "wb", fileobj=raw, mtime=0) as fh:
            fh.write(("\n".join(self.lines) + "\n").encode())
