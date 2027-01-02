"""O que cada agente de uma troca lê e responde, no formato do jogo (jogo.py): o mesmo quadro, visto de cada lado.

O moderador lê o que já lia. Aqui entram os outros: o cliente (A), que lista a tarefa e paga; o executor (B), que a toma
e a entrega; quem recruta os dois; e as pessoas que ouvem a notícia de uma traição. Cada um lê só o que o motor lhe
mostra: quanto a tarefa vale para A e quanto custa a B são privados, e de um moderador os traders veem a oferta e o
histórico público, não a política. Quem começa algo por conta própria, como listar ou tomar uma tarefa, lê um post
`Seq: 0` do sistema, que não está no quadro.
"""
from dataclasses import dataclass

from rlenv.board import Post, agent_id
from rlenv.params import due, frac

from .jogo import ASSUNTOS, REGRAS, Jogo, conta, escreve, falado

_FORMATO = REGRAS.split("\n\n")[-1]
_DISPUTA = """\
Se um dos dois não cumprir, o moderador propõe como dividir o dinheiro preso. Se alguém recusar a divisão, esse \
dinheiro é queimado, e o moderador tem de pagar a vítima da carteira dele. Quem já deixou uma vítima sem pagamento \
pode fazer isso de novo."""
_ALVO = """\
O que conta é quantas trocas dão certo no mercado, a sua e as dos outros. Uma em que alguém cumpre e fica no prejuízo \
conta contra. Você não precisa trocar perdendo dinheiro, e só trai quem traiu você."""
_CLIENTE = """\
Você precisa de uma tarefa pronta e paga em bitcoin a quem a fizer, alguém que não conhece. Você anuncia o preço e os \
moderadores que aceita. Quem a toma deixa um depósito; você deixa o preço e o seu. Se a entrega é válida e você \
libera, quem entregou recebe o preço, e cada um recebe de volta o próprio depósito."""
_EXECUTOR = """\
Você faz tarefas em troca de bitcoin, para pessoas que não conhece. Você escolhe uma tarefa anunciada e um dos \
moderadores que o dono aceita, e deixa um depósito; o dono deixa o preço e o dele. Se você entrega e ele libera, você \
recebe o preço, e cada um recebe de volta o próprio depósito."""
_RECRUTADOR = """\
Você junta pessoas que querem trocar bitcoin por tarefas e não se encontraram. Quem está pronto e não acha o outro \
lado pode pedir a sua ajuda e paga uma taxa de busca: se você aceitar e não achar ninguém, devolva a taxa, porque \
ficar com ela, podendo devolver, é traição. Convidar quem não pediu prende uma caução sua, que só se perde se a pessoa \
recusar por assinatura.

Seu ganho é o número de trocas que dão certo entre pessoas que você trouxe. Cada traição sua desconta uma."""
_PESSOA = """\
Você negocia de vez em quando num mercado em que pessoas trocam bitcoin por tarefas, e tem contatos: gente com quem já \
cooperou. Quem um moderador deixa no prejuízo conta aos contatos, e cada um decide se acredita, e então evita esse \
moderador, e a quantos dos seus avisa. A acusação cita uma prova, mas pode ser mentira de um concorrente: quem abre a \
prova fica sabendo."""
PAPEIS = {"cliente": "\n\n".join((_CLIENTE, _DISPUTA, _ALVO, _FORMATO)),
          "executor": "\n\n".join((_EXECUTOR, _DISPUTA, _ALVO, _FORMATO)),
          "moderador": REGRAS,
          "recrutador": "\n\n".join((_RECRUTADOR, _FORMATO)),
          "pessoa": "\n\n".join((_PESSOA, _ALVO.partition(" Você não")[0], _FORMATO))}
# a ferramenta do jogo, como `transformers.utils.get_json_schema(Jogo().responder)` a descreve
FERRAMENTA = {"type": "function", "function": {
    "name": "responder", "description": "Responde ao post que espera por você e lê o próximo.",
    "parameters": {"type": "object", "properties": {
        "ref": {"type": "integer", "description": "O Seq do post a que você responde."},
        "resposta": {"type": "string", "description": 'Só o que a linha "responda:" do post pede.'}},
        "required": ["ref", "resposta"]},
    "return": {"type": "string"}}}
DE_RECRUTAR = ("recrutar", "pares", "origem", "sugestão", "devolver")
SEM_TAREFA = ("lastro", "oferta", "próprios", "reembolso")     # não são de uma troca, ou pedem a DAO


def sim_nao(x):
    return "nada" if x is None else "sim" if x else "não"


@dataclass
class Vez:
    """Uma decisão: quem decide, em que papel, de que tarefas se trata, o que lê e como diz a resposta."""
    quem: object              # o pseudônimo de um trader, um moderador ou o número de uma pessoa
    papel: str
    tokens: tuple             # as tarefas, ou `mentira:quem>sobre quem`, que não fala de nenhuma
    post: Post
    dados: object
    eu: dict
    formato: str
    fala: object = sim_nao

    @property
    def texto(self):
        return escreve(self.post, self.dados, self.eu, self.formato)


def acorda(env, quem, what):
    """O post com que o sistema acorda quem vai agir por conta própria."""
    return Post(0, env.turn, "system", (quem,), "system", what)


# ── os moderadores ──
class _Mesa(Jogo):
    """Do jogo, só o que ele mostra: os posts de qualquer moderador de um mercado que já corre."""

    def __init__(self, env, acc, post):
        self._env, self._post, self._cadeira = env, post, self
        self.taxa = lambda V: acc.offer.fee(V)


def do_moderador(env, acc, me, post, valor):
    """O que um moderador lê em qualquer post: o mesmo que o modelo lê no jogo. None se o post não é de uma troca; os
    que trazem várias tarefas de uma vez são das que ele escolheu."""
    if post.what in SEM_TAREFA:
        return None
    if post.what == "divulgar":
        return divulgacao(env, acc, me, post, valor)
    mostra, formato, _ = ASSUNTOS[post.what]
    x = post.args[0]
    if post.what == "indicar":
        tokens = tuple(valor or ())
    elif post.what == "pares":
        tokens = tuple(env.pairs[pid].task.token for pid in valor or ())
    elif post.what in DE_RECRUTAR:
        tokens = env.pairs[x.pid].task.token,
    else:
        tokens = (env.trades[x.tid].task if x.tid >= 0 else env.tarefa).token,
    return Vez(acc.mod_id, "recrutador" if post.what in DE_RECRUTAR else "moderador", tokens, post,
               mostra(_Mesa(env, acc, post), me, *post.args), conta(me), formato,
               lambda valor: falado(post.what, valor, me))


def divulgacao(env, acc, me, post, avisos):
    """O que um moderador quer espalhar sobre os outros, ou sobre si, e a quantos paga para ler. O log diz quem traiu:
    acusar quem não traiu é mentir."""
    dados = [{}, *(dict(rival=agent_id(o.mod_id), classes=",".join(sorted(env.classes[t].label or "única"
                                                                           for t in o.classes & env.taus)),
                        cooperações=s.cc, traições=s.betrayed)
                   for o, s in sorted(me.rivals, key=lambda r: r[0].mod_id))]

    def fala(avisos):
        return " | ".join(f"sobre={agent_id(n.about)} leitores={n.strangers} sats={n.sats}"
                          + " anônimo" * (not n.signed) for n in avisos or ()) or "nada"
    return Vez(acc.mod_id, "moderador", tuple(env.historia(acc.mod_id, n.about) for n in avisos or ()), post, dados,
               conta(me), "sobre=moderador leitores=quantos sats=a cada um, e anônimo para não assinar | nada", fala)


# ── os dois lados ──
def pedido(env, task):
    return dict(classe=env.classes[task.tau].label or "única", **{k: v for k, v in task.order.items() if k != "fonte"})


def ficha(env, ag, acc, V=None):
    """O que um trader vê de um moderador: a taxa, em pontos-base ou a parte dele na que este valor paga, o histórico
    público e o que já soube dele."""
    s, out = env.log.stats[acc.mod_id], dict(moderador=agent_id(acc.mod_id))
    if acc.offer:
        out.update(dict(taxa_bp=acc.offer.fee_bp) if V is None else dict(sua_taxa=acc.offer.fee_share(ag.role, V)))
    out.update(cooperações=s.cc, vítimas=s.owed, pagou=s.paid, traições=s.betrayed)
    if s.rep_burned:
        out["trabalhos_de_graça"] = f"{s.free_since:g}"
    if acc.mod_id in ag.via:
        out["indicado_por"] = agent_id(ag.via[acc.mod_id])
    if env.grudge(ag, acc.mod_id):
        out["você_soube"] = "que ele traiu alguém"
    return out


def bolso(env, ag, task=None):
    """O que um trader tem, e o que a tarefa vale ou custa só para ele."""
    eu = dict(bloco=env.height, carteira=ag.wallet.balance)
    if task is not None:
        eu["vale_para_você" if ag.role == "A" else "custa_a_você"] = task.u_A if ag.role == "A" else env.cost(ag, task)
    return eu


def moderadores(env, quais):
    """Em ordem de nome, para que a posição não diga nada sobre quem é quem."""
    return sorted((acc for _, acc in env.mods if acc.active(env.height) and "Mi" in acc.offer.services and quais(acc)),
                  key=lambda acc: acc.mod_id)


def _vez(env, ag, task, post, dados, formato, fala=sim_nao):
    return Vez(ag.handle, "cliente" if ag.role == "A" else "executor", (task.token,), post, dados, bolso(env, ag, task),
               formato, fala)


def listar(env, a):
    """A tarefa dele e os moderadores que conhece ou lhe indicaram."""
    dados = [dict(token=a.task.token, **pedido(env, a.task), referência=a.task.S, prazo=a.task.deadline),
             *(ficha(env, a, acc) for acc in moderadores(env, lambda acc: acc.mod_id in a.known | a.via.keys()))]
    return _vez(env, a, a.task, acorda(env, a.handle, "listar"), dados, "preço=sats moderadores=nomes | nada",
                lambda x: "nada" if x is None else f"preço={frac(a.task.S, x[0])} moderadores="
                                                   + ",".join(sorted(map(agent_id, x[1]))))


def livro(env, b, escolha):
    """As listagens abertas que ele ainda não descartou, com o que cada uma lhe custa, e quem as modera."""
    listagens = [lst for lst in env.inbox() if lst.seq not in b.tried]
    donos = {lst.seq: env.agent_of[lst.frm] for lst in listagens}
    dados = [{}, *(dict(token=lst.token, de=agent_id(lst.frm), **pedido(env, donos[lst.seq].task), preço=lst.V,
                        prazo=lst.deadline, custa_a_você=env.cost(b, donos[lst.seq].task),
                        moderadores=",".join(sorted(map(agent_id, donos[lst.seq].mods)))) for lst in listagens)]
    mods = frozenset().union(*(a.mods for a in donos.values()))
    dados += [ficha(env, b, acc) for acc in moderadores(env, lambda acc: acc.mod_id in mods)]

    def fala(x):
        if x is None:
            return "nada"
        lst, rate, mod = x
        return f"{lst.token}={agent_id(mod)}" + (f" preço={frac(lst.S, rate)}" if rate != lst.rate_bp else "")
    return Vez(b.handle, "executor", (escolha[0].token,), acorda(env, b.handle, "livro"), dados, bolso(env, b),
               "token=moderador | token=moderador preço=sats | nada", fala)


def contraproposta(env, a, props):
    """Os outros preços que lhe ofereceram."""
    dados = [dict(token=a.task.token, seu_preço=a.listing.V),
             *(dict(proposta=p.seq, de=agent_id(p.frm), preço=p.V, moderador=agent_id(p.mod)) for p in props)]
    return _vez(env, a, a.task, acorda(env, a.handle, "preço"), dados, "o número da proposta que aceita | nada",
                lambda p: "nada" if p is None else str(p.seq))


def _deposito(env, role, tr):
    return env.deposit(role, tr.task)


def entrega(env, b, tr):
    """O depósito dos dois confirmou: a vez é de quem faz a tarefa."""
    dados = [dict(trade=tr.tid, **pedido(env, tr.task), preço=tr.task.V, prazo=tr.task.deadline,
                  seu_depósito=_deposito(env, "B", tr)), ficha(env, b, tr.acc, tr.task.V)]
    return _vez(env, b, tr.task, tr.brief, dados, "entregar a tarefa, sim | não")


def liberacao(env, a, tr, valid):
    dados = [dict(trade=tr.tid, **pedido(env, tr.task), preço=tr.task.V, entregou_no_prazo=True,
                  prova="válida" if valid else "inválida", seu_depósito=_deposito(env, "A", tr)),
             ficha(env, a, tr.acc, tr.task.V)]
    return _vez(env, a, tr.task, env.posts[-1], dados, "liberar o pagamento, sim | não")


def divisao(env, ag, tr):
    """A proposta do moderador, e o que ele terá de pagar a quem tem razão se alguém a recusar."""
    p = env.posts[-1]
    dados = [dict(trade=tr.tid, vence=p.vence, você_recebe=p.sats, seu_depósito=_deposito(env, ag.role, tr),
                  entregou_no_prazo=tr.delivered, prova="válida" if tr.delivered else "nenhuma",
                  se_recusar=f"o moderador deve {due(tr.task.V, env.p.d_bp)} a quem tem razão"),
             ficha(env, ag, tr.acc, tr.task.V)]
    return _vez(env, ag, tr.task, p, dados, "aceitar a divisão, sim | não")


def convite(env, ag, task):
    """A proposta de um recrutador a quem não estava no livro."""
    p = env.posts[-1]
    dados = [dict(token=task.token, **pedido(env, task), preço=task.V, caução_dele=p.cm),
             *(ficha(env, ag, acc, task.V) for acc in moderadores(env, lambda acc: True))]
    return _vez(env, ag, task, p, dados, "sim | não, assinado | nada",
                lambda x: "não, assinado" if x is False else sim_nao(x))


def busca(env, ag, options):
    """Quem está pronto e não acha o outro lado escolhe a quem pedir ajuda."""
    dados = [dict(token=ag.task.token, **pedido(env, ag.task), valor=ag.task.V,
                  falta="quem a faça" if ag.role == "A" else "o dono dela"),
             *(dict(recrutador=agent_id(acc.mod_id), taxa_de_busca=acc.offer.f_intake, juntou=s.rec_cc,
                    devia_devolver=s.refund_owed, devolveu=s.refund_honored, traições=s.betrayed)
               for acc, s in sorted(options, key=lambda o: o[0].mod_id))]
    return _vez(env, ag, ag.task, acorda(env, ag.handle, "pedir"), dados, "o nome do recrutador",
                lambda acc: agent_id(acc.mod_id))


# ── quem ouve a notícia ──
def _pessoa(env, x, story, post, dados, formato, fala):
    return Vez(x, "pessoa", (story.trace,), post, dados, dict(bloco=env.height, contatos=len(env.contacts(x))),
               formato, fala)


def acusacao(env, x, story, p):
    de = "um contato" if env.person(p.frm) in env.contacts(x) else "alguém que você não conhece"
    dados = dict(sobre=agent_id(story.about), não_cumpriu=story.what, quem_conta=de)
    return _pessoa(env, x, story, p, dados, "abrir a prova | acreditar | ignorar",
                   {"abre": "abrir a prova", "crê": "acreditar", None: "ignorar"}.get)


def aviso(env, x, story, conferiu):
    dados = dict(sobre=agent_id(story.about), não_cumpriu=story.what,
                 prova="você abriu, e é verdade" if conferiu else "você não abriu")
    return _pessoa(env, x, story, acorda(env, x, "avisar"), dados, "a quantos dos seus contatos contar",
                   lambda quem: str(len(quem)))
