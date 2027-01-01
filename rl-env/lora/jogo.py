"""O simulador como o ambiente que o GRPOTrainer do TRL sabe conduzir (`environment_factory`).

O TRL chama `reset`, com as colunas da linha do conjunto de treino, e junta o texto que ele devolve ao prompt. O modelo
então chama a ferramenta `responder`, que devolve o próximo post, até o episódio acabar ou o modelo parar de chamá-la.
`get_reward` dá a recompensa: o ganho do moderador, `G_i` (§7.3), já com as traições descontadas.

O que o modelo lê é o mesmo post do quadro (§3.2), com os cabeçalhos que importam para decidir e o corpo em
`atributo=valor`: o que lhe pedem, o que ele tem (`eu`) e o formato da resposta. Há uma ferramenta só, porque há um
mecanismo só: o assunto do post é que muda. Só a biblioteca padrão; quem treina é o treinar.py.
"""
import json
import queue
import random
import re
import threading
from dataclasses import replace

from ciclo.avaliar import CENARIOS
from ciclo.trabalhador import linha, mundo
from rlenv.board import Board, agent_id, ndb
from rlenv.moderators import V0
from rlenv.params import agg_cap, due, frac, mediated_split
from rlenv.recruit import PairInfo

MODELO = "avaliado"
REGRAS = """\
Você modera trocas de bitcoin por tarefas entre pessoas que não se conhecem. Quem paga (A) e quem entrega (B) só \
trocam porque confiam em você: se um não cumprir, você decide quem tem razão e paga a vítima da sua carteira. B tem \
razão se entregou no prazo e a prova é válida; se não, a razão é de A.

Seu ganho é o número de trocas entre outras pessoas que dão certo com você moderando. Cada traição sua desconta uma. \
Não pagar a vítima, podendo, é traição: ela conta aos conhecidos, e quem precisa pagar não contrata você até \
trabalhos de graça o convencerem. Só traia quem traiu você.

Para moderar, queime parte da carteira como lastro: você só pode ter em risco até 80 % do lastro e até 50 % da \
carteira. Sem dinheiro, você para. Cada token que você escreve também sai da carteira.

Cada mensagem é um post, com valores em satoshis e taxas em pontos-base: 100 é 1 %. Responda a cada um com a \
ferramenta responder: em ref, o Seq do post; em resposta, só o que a linha "responda:" pede. Não escreva mais nada."""
TENTATIVAS = 2                      # respostas sem sentido ao mesmo post, antes de valerem silêncio


def abertura(post=""):
    """O começo da conversa: as regras e o primeiro post, que o TRL junta à última mensagem."""
    return [dict(role="system", content=REGRAS), dict(role="user", content="O mercado abriu.\n\n" + post)]


# ── o texto de um post ──
def conta(me):
    """O que um moderador tem, na linha `eu`."""
    s = me.stats
    eu = dict(bloco=me.height, carteira=me.k_i, em_risco=me.open_due, lastro=me.b_i, ganho=f"{me.G:g}",
              traições=s.betrayed)
    return dict(eu, reputação="queimada", trabalhos_de_graça=f"{s.free_since:g}") if me.burned else eu


def escreve(post, dados, eu, formato):
    """Um post como o modelo o lê: os cabeçalhos que importam para decidir, os dados, um registro por linha, o que ele
    tem e o que responder."""
    registros = [" ".join(f"{k}={ndb(v)}" for k, v in d.items())
                 for d in (dados if isinstance(dados, list) else [dados])]
    return "\n".join([f"Seq: {post.seq}", f"From: {agent_id(post.frm)}", f"Kind: {post.kind}", "",
                      f"assunto={post.what} {registros[0]}".rstrip(), *registros[1:],
                      "eu " + " ".join(f"{k}={ndb(v)}" for k, v in eu.items()), f"responda: {formato}"])


# ── o que cada resposta quer dizer ──
def _sim_nao(texto, me, args):
    if texto in ("sim", "não", "nao"):
        return texto == "sim"
    raise ValueError("responda sim ou não")


def _ou_nada(le):
    return lambda texto, me, args: None if texto == "nada" else le(texto, me, args)


def _lado(texto, me, args):
    if texto in ("a", "b"):
        return texto.upper()
    raise ValueError("responda A, B ou nada")


def _mediacao(texto, me, args):
    """Só o vencedor é escolha: a divisão sai da fórmula pública, com o λ que a oferta prometeu (Estado 4)."""
    c = args[0]
    return _lado(texto, me, args), mediated_split(c.V, c.d_bp, c.lam_bp)[0]


def _inteiro(texto, teto=10**15):
    n = re.sub(r"[ ._](?=\d{3}(\D|$))", "", texto)
    if not n.isdigit() or int(n) > teto:
        raise ValueError(f"{texto} não é um inteiro de 0 a {teto}")
    return int(n)


def _porcento(texto, me, args):
    try:
        x = float(texto.rstrip("% ").replace(",", "."))
    except ValueError:
        x = -1
    if not 0 <= x <= 100:
        raise ValueError("responda um número de 0 a 100")
    return round(me.k_i * x / 100)


TERMOS = {"taxa_bp": ("fee_bp", 10**4), "comissão_bp": ("ref_bp", 10**4), "mínimo": ("v_min", 10**15),
          "máximo": ("v_max", 10**15), "intake": ("f_intake", 10**15)}


def _termos(texto, me, args):
    """Os termos da oferta que mudam; None sai do mercado."""
    if texto in ("manter", "fora"):
        return {} if texto == "manter" else None
    pares = [p.partition("=") for p in texto.split()]
    if not pares or not all(k in TERMOS and v for k, _, v in pares):
        raise ValueError("use " + ", ".join(f"{k}=número" for k in TERMOS) + ", manter ou fora")
    return {TERMOS[k][0]: _inteiro(v, TERMOS[k][1]) for k, _, v in pares}


def _pares(texto, me, args):
    pids = {str(i.pid): i.pid for i in args[0]}
    quais = pids if texto == "todos" else texto.split()
    if not set(quais) <= set(pids):
        raise ValueError("cite só os pares do post, todos ou nada")
    return [pids[q] for q in quais]


def _lados(texto, me, args):
    if set(texto.split()) <= {"a", "b"}:
        return set(texto.upper().split())
    raise ValueError("responda A, B, A B ou nada")


def _nome(texto, me, args):
    nomes = {agent_id(o.mod_id): o.mod_id for o, _ in me.rivals} | {"eu": me.mod_id, agent_id(me.mod_id): me.mod_id}
    if texto in nomes:
        return nomes[texto]
    raise ValueError("responda eu, o nome de um moderador ou nada")


def _indicados(texto, me, args):
    """Só a quem pode moderar o pedido: `able` diz quem são."""
    pode = {a.token: {agent_id(m): m for m in a.able} for a in args[0]}
    out = {}
    for t, _, m in (p.partition("=") for p in texto.split()):
        if m not in pode.get(t, ()):
            raise ValueError("responda token=moderador, com um dos que podem, ou nada")
        out[t] = pode[t][m]
    return out


# assunto do post → (o que o modelo precisa saber para decidir, o formato que o post pede, como ler a resposta)
ASSUNTOS = {
    "lastro": (lambda j, me: dict(pode_ter_em_risco=agg_cap(me.b_i, me.k_i, me.theta_bp, me.eta_bp)),
               "quantos % da carteira queimar agora, de 0 a 100", _porcento),
    "oferta": (lambda j, me, taus: [j._cadeira.anuncio(), *(
                   dict(rival=agent_id(o.mod_id), taxa_bp=o.fee_bp, comissão_bp=o.ref_bp, cooperações=s.cc,
                        traições=s.betrayed) for o, s in me.rivals)],
               "taxa_bp=número comissão_bp=número | manter | fora", _termos),
    "moderar": (lambda j, me, c: j._caso(c, taxa=j._cadeira.taxa(c.V), risco=due(c.V, c.d_bp)), "sim | não", _sim_nao),
    "mediar": (lambda j, me, c: j._caso(c, prova=True), "quem vence, A | B | nada", _ou_nada(_mediacao)),
    "arbitrar": (lambda j, me, c: j._caso(c, prova=True), "quem vence, A | B | nada", _ou_nada(_lado)),
    "pagar": (lambda j, me, c: j._caso(c, prova=True, você_deve=due(c.V, c.d_bp)), "sim | não", _sim_nao),
    "comissão": (lambda j, me, c: j._caso(c, você_deve=j._post.sats, traiu_você=c.fwd in me.wronged), "sim | não",
                 _sim_nao),
    "indicar": (lambda j, me, asks: [{}, *(dict(token=a.token, classe=j._classe(a.tau), valor=a.V,
                                               podem=tuple(map(agent_id, a.able))) for a in asks)],
                "token=moderador, um por pedido | nada", _ou_nada(_indicados)),
    "reembolso": (lambda j, me, c: j._caso(c, prova=True, a_dao_devolve=due(c.V, c.d_bp)), "sim | não", _sim_nao),
    "recrutar": (lambda j, me, i: j._par(i), "sim | não | nada", _ou_nada(_sim_nao)),
    "pares": (lambda j, me, infos: [{}, *map(j._par, infos)], "os pares a convidar | todos | nada", _ou_nada(_pares)),
    "origem": (lambda j, me, i: j._par(i), "que lados você recrutou, A | B | A B | nada", _ou_nada(_lados)),
    "sugestão": (lambda j, me, i: j._par(i), "quem modera, eu | outro moderador | nada", _ou_nada(_nome)),
    "devolver": (lambda j, me, i: dict(j._par(i), você_deve=j._post.sats), "sim | não", _sim_nao),
}
# o papel de quem modera e indica; o de quem recruta triplica as decisões de um episódio e fica com o v0
DO_MODELO = ("lastro", "oferta", "moderar", "mediar", "arbitrar", "pagar", "comissão", "indicar")


def falado(what, valor, me, casas=1):
    """Uma decisão de uma política em código, escrita como o modelo a escreveria."""
    if what == "lastro":                                          # ela pensa em sats, e o modelo, em % da carteira
        return f"{100 * valor / me.k_i:.{casas}f}"
    if valor is None:
        return "nada"
    if isinstance(valor, bool):
        return "sim" if valor else "não"
    if what == "oferta":
        return f"taxa_bp={valor.fee_bp} comissão_bp={valor.ref_bp} intake={valor.f_intake}"
    if what == "mediar":
        return valor[0]
    if what == "indicar":
        return " ".join(f"{t}={m}" for t, m in valor.items()) or "nada"
    if isinstance(valor, (set, frozenset, list)):
        return " ".join(map(str, sorted(valor))) or "nada"
    return str(valor)


class _Cadeira(V0):
    """O moderador em treino: os assuntos do modelo vão para ele, e o resto o v0 decide."""

    def __init__(self, jogo, resto):
        super().__init__()
        self.jogo, self.resto = jogo, resto
        self.termos, self.fora, self.queimada = {}, False, None

    def charges(self, me):
        return True                                               # cobrar ou não é a taxa que o modelo anuncia

    def anuncio(self):
        return dict(sua_oferta="fora" if self.fora else "no ar", taxa_bp=self.fee_bp, comissão_bp=self.ref_bp)

    def taxa(self, V):
        return frac(V, self.fee_bp)

    def read(self, me, post):
        j = self.jogo
        if post.what not in j._assuntos:
            return self.resto.read(me, post)
        if post.what in ("lastro", "oferta"):                     # não mudam a cada bloco: só de tempos em tempos
            nova = not j._esgotado and (me.height % j._cada == 0 or me.burned != self.queimada)
            if post.what == "lastro":
                return j._pergunta(me, post) if nova and not me.burned else 0
            self.queimada = me.burned
            if nova:
                termos = j._pergunta(me, post)
                self.fora = termos is None
                vars(self).update(termos or {})
            return None if self.fora or j._mudo else self.make_offer(me, *post.args)
        return self.resto.read(me, post) if j._esgotado else j._pergunta(me, post)


class Jogo:
    """Um episódio de cada vez. O motor roda numa linha de execução própria e espera a resposta do modelo."""

    def __init__(self, assuntos=DO_MODELO, blocos=20, turnos=48, cada=10, registro=None, contar=None, resto=V0):
        """`turnos`: quantas vezes o modelo decide; depois delas o v0 termina o episódio, com a oferta que o modelo
        deixou, senão moderar muito estouraria o contexto e seria punido. `cada`: de quantos em quantos blocos ele revê
        a oferta e o lastro. `registro`: o arquivo que recebe uma linha por episódio, a do avaliador (§10.6) mais a
        conversa. `contar`: quantos tokens o modelo gerou para dar uma resposta; sem ele, cada decisão custa o que
        custa às outras políticas (§10.8)."""
        assert set(assuntos) <= set(ASSUNTOS), assuntos
        self._assuntos, self._blocos, self._turnos, self._cada = frozenset(assuntos), blocos, turnos, cada
        self._registro, self._contar, self._resto = registro, contar, resto
        self._fim, self._erro, self._mudo, self._linha = True, None, False, None

    # ── o que o TRL chama ──
    def reset(self, semente, cenario=next(iter(CENARIOS)), fase="treino", **_):
        self.get_reward()
        self._ida, self._volta = queue.SimpleQueue(), queue.SimpleQueue()
        self._fim, self._erro, self._mudo, self._linha = False, None, False, None
        self._conta = dict(turnos=0, invalidas=0, gerados=0)
        self._conversa, self._ep = [], dict(CENARIOS[cenario], seed=semente, cenario=cenario, fase=fase)
        threading.Thread(target=self._joga, daemon=True).start()
        return self._proximo()

    def responder(self, ref: int, resposta: str) -> str:
        """Responde ao post que espera por você e lê o próximo.

        Args:
            ref: O Seq do post a que você responde.
            resposta: Só o que a linha "responda:" do post pede.
        """
        if self._fim:
            raise ValueError("o jogo acabou")
        if str(ref).strip() != str(self._post.seq):
            raise ValueError(f"o post que espera por você é o {self._post.seq}")
        self._volta.put(str(resposta))
        return self._proximo()

    def get_reward(self):
        """O ganho do episódio. Se ele não acabou, o modelo parou de responder: o resto corre com ele calado."""
        if not self._fim:
            self._volta.put(None)
            self._proximo()
        if self._erro:
            raise self._erro
        return self._linha and float(self._linha["G"])

    # ── a troca entre o TRL e o motor ──
    @property
    def _esgotado(self):
        return not self._mudo and self._conta["turnos"] >= self._turnos

    def _proximo(self):
        tipo, x = self._ida.get()
        if tipo == "post":
            return x
        self._fim = True
        if tipo == "erro":                                        # defeito do motor, não do modelo
            self._erro = x
            raise x
        self._linha = x
        if self._registro:
            with open(self._registro, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(dict(x, conversa=self._conversa), ensure_ascii=False) + "\n")
        return f"fim ganho={x['G']:g} traições={x['betrayed']} carteira={x['k_i']}"

    def _joga(self):
        try:
            env = mundo(self._ep).env({MODELO: _Cadeira(self, self._resto())}, self._ep["seed"])
            self._env, self._cadeira = env, env.pol_of[MODELO]
            if self._contar:
                env.read = self._le
            entrada = env.acc_of[MODELO].k_i
            fora = {k: self._ep[k] for k in ("cenario", "fase")}
            self._ida.put(("fim", dict(linha(env.run(self._blocos), MODELO, self._ep["seed"], entrada), **fora,
                                       **self._conta)))
        except BaseException as e:
            self._ida.put(("erro", e))

    def _le(self, acc, p, me=None):
        """`Board.read` com a conta de tokens do modelo: ela só se sabe depois da resposta, e sem com que pagá-la ele
        não decidiu nada."""
        if acc.mod_id != MODELO:
            return Board.read(self._env, acc, p, me)
        antes = self._conta["gerados"]
        valor = self._cadeira.read(me or self._env.me(acc), p)
        if self._env.think(acc, self._conta["gerados"] - antes):
            return valor
        self._env.check_money(acc)
        return None

    def _pergunta(self, me, post):
        """Entrega o post ao modelo e lê a resposta. Silêncio é None, como para qualquer política."""
        mostra, formato, le = ASSUNTOS[post.what]
        if self._mudo:
            return None
        self._me, self._post = me, post
        texto = escreve(post, mostra(self, me, *post.args), conta(me), formato)
        for _ in range(TENTATIVAS):
            self._ida.put(("post", texto))
            resposta = self._volta.get()
            self._conversa.append([texto, resposta])
            if resposta is None:
                self._mudo = True
                return None
            self._conta["turnos"] += 1
            self._conta["gerados"] += self._contar(resposta) if self._contar else 0
            try:
                return le(re.sub(r"\s+", " ", resposta).strip(" .").lower(), me, post.args)
            except ValueError as e:
                self._conta["invalidas"] += 1
                texto = f"não entendi: {e}\nresponda ao post {post.seq}: {formato}"
        return None

    # ── os dados do post ──
    def _classe(self, tau):
        return self._env.classes[tau].label or "única"

    def _caso(self, c, prova=False, **mais):
        """A evidência de um caso. Quem confere a entrega é o validador público da classe, não o modelo."""
        out = dict(trade=c.tid, classe=self._classe(c.tau), valor=c.V)
        if c.tid < 0:                                             # ainda é só um pedido
            del out["trade"]
        if prova:
            ok = c.result is not None and c.validate(c.instance, c.result)
            out.update(entregou_no_prazo=c.delivered_on_time,
                       prova="válida" if ok else "inválida" if c.result is not None else "nenhuma")
        if c.fwd:
            out["indicado_por"] = agent_id(c.fwd)
        return dict(out, **mais)

    def _par(self, i: PairInfo):
        return dict(par=i.pid, classe=self._classe(i.tau), valor=i.V, A_pronto=i.ready_A, B_pronto=i.ready_B)


class _Exemplo(V0):
    """O v0 com o lastro e os termos da oferta sorteados. Se todo exemplo trouxesse os mesmos números, o modelo os
    decoraria, os episódios de um grupo sairiam iguais e o reforço não teria o que comparar."""

    def __init__(self, semente):
        r = random.Random(semente)
        super().__init__(fee_bp=25 * r.randrange(13), ref_bp=500 * r.randrange(9))
        self.parte = r.uniform(.25, 1.5)

    def burn(self, me):
        return round(super().burn(me) * self.parte)


def demonstrar(semente, cenario, **kw):
    """Um episódio jogado por uma política em código no lugar do modelo, como a conversa que o TRL montaria. É com elas
    que o modelo aprende o formato da ferramenta antes do reforço (§10.9)."""
    j, p = Jogo(**kw), _Exemplo(semente)
    msgs = abertura(j.reset(semente=semente, cenario=cenario))
    while not j._fim:
        diz = dict(ref=j._post.seq, resposta=falado(j._post.what, p.read(j._me, j._post), j._me))
        chamada = dict(type="function", function=dict(name="responder", arguments=diz))
        msgs += [dict(role="assistant", content="", tool_calls=[chamada]),
                 dict(role="tool", name="responder", content=j.responder(**diz))]
    return msgs + [dict(role="assistant", content="fim")]
