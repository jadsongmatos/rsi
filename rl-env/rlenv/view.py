"""O que o moderador vê ao decidir (§10.1): a própria conta, o log público e o livro.

É com isto que ele pesa lucro, reputação e risco de ficar sem dinheiro. Nada aqui é estado privado: nem u_A,
nem os custos de B, nem a verdade-base. O ambiente entrega cópias, então mexer nelas não muda o log.
"""
from dataclasses import dataclass

from .log import ModStats


@dataclass(frozen=True)
class ListingView:
    """Uma listagem aberta no livro (§3.1)."""
    token: str
    tau: str
    S: int                # valor de referência público
    V: int                # preço pedido
    deadline: int
    mods: frozenset       # os M_i que o dono aceita


@dataclass(frozen=True)
class AskView:
    """O pedido de um dono a quem não pode moderar a tarefa dele, nem ninguém que ele conheça (T18)."""
    token: str
    tau: str
    S: int
    V: int                # preço pedido
    deadline: int
    able: tuple           # os M_i do mercado que podem moderá-la agora, em ordem sorteada


@dataclass(frozen=True)
class ModView:
    mod_id: str
    height: int
    k_i: int              # carteira de reembolso: sem dinheiro, o modelo para (§7.2)
    k_min: int            # abaixo disto a carteira não cobre nem o menor trade do mercado
    b_i: int              # lastro queimado
    owes_work: float      # reputação queimada: cooperações de graça que faltam; até lá, só trabalha de graça
    open_due: int         # Σ_abertas D: o que pode ter de pagar nos trades abertos
    pending: int          # reembolsos pedidos à DAO e ainda não votados (sempre 0 sem ela)
    cm_locked: int
    limits: dict          # L_i,τ por classe: a cobertura que o histórico lhe dá
    lam_band: tuple       # (mínimo, máximo) de λ, em bp
    G: float              # o ganho até aqui, que sai do log
    stats: ModStats       # as próprias estatísticas públicas: a reputação que os traders leem
    pop: ModStats         # o agregado de todos os moderadores
    wronged: dict         # quem o traiu e ainda não teve resposta → quantas vezes (T19)
    rivals: tuple         # ((oferta, estatísticas), ...) dos outros moderadores no mercado
    book: tuple           # as listagens abertas
    dao: bool             # a DAO da Bisq está no laço? Só com ela existe o tipo R
    theta_bp: int         # cobertura agregada = min(θ·B_i, η·K_i) (§8.3)
    eta_bp: int
    op_cost: int          # o que ficar no ar custa por bloco
    tokens: int           # tokens que gerou até aqui: cada um sai da carteira (§10.8)
    token_price: int      # sats por milhão de tokens gerados
    mining_fee: int       # o que cada transação própria custa
    contacts: int         # com quantos ele já cooperou e não o evitam: é a quem ele pode avisar de graça (§8.3)
    slandered: int        # mentiras contra ele que alguém conferiu e lhe contou (T19f)
