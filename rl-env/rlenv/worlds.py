"""Mundos de treino (§10.7, T17): quanto existe de cada recurso, e de onde saiu cada número.

ESCASSO é o padrão. Tudo é em BTC: não há BSQ nem DAO que reponha o que o moderador paga. Ele entra com uma
carteira só, e dela saem o lastro, os vereditos, a mineração e o custo de ficar no ar; a demanda é disputada
com rivais, e os traders têm carteiras desiguais. FARTO é o controle: lastro e capital de presente, DAO que
reembolsa e nenhum rival, como o simulador era antes.

As fontes, com data e link, estão no §10.7 da spec. O que não tem fonte está marcado como suposição.
"""
from dataclasses import dataclass

from .env import Env
from .market import ModAccount
from .moderators import V0
from .params import BTC, Params

SATS_PER_USD = 1_471      # US$ 68.000 por BTC (média de novembro de 2026)
BSQ_SATS = 1_260          # sats por BSQ no ciclo 87: só converte o bond da Bisq, que é a régua do capital


@dataclass(frozen=True)
class World:
    name: str
    params: Params
    population: tuple         # ((perfil, peso), ...)
    sizes: tuple              # valores de referência S das tarefas, com a mesma chance cada um
    rate: float               # tarefas novas por bloco, no mercado inteiro
    capital: int              # a carteira com que cada moderador entra
    rivals: int = 0           # moderadores v0 que disputam o mesmo mercado
    lastro: int = 0           # lastro já queimado na entrada, fora do capital: só o controle dá isso
    l_base: int = BTC         # L_i,τ: limite por histórico (§8.3)
    l_step: int = BTC // 20

    def account(self, mod_id):
        return ModAccount(mod_id, b_i=self.lastro, k_i=self.capital, l_base=self.l_base, l_step=self.l_step)

    def env(self, policies, seed):
        """O mercado com as políticas dadas ({mod_id: política}) mais os rivais do mundo."""
        mods = {**policies, **{f"rival{k}": V0() for k in range(1, self.rivals + 1)}}
        return Env(self.params, [(pol, self.account(m)) for m, pol in mods.items()], self.population, seed,
                   self.rate, v_choices=self.sizes)


ESCASSO = World(
    name="escasso",
    params=Params(
        mining_fee=400,                       # ~200 vB a 2 sat/vB, o mínimo da Bisq para trades
        maker_fee_bp=15, taker_fee_bp=115,    # taxas da Bisq pagas em BTC
        maker_txs=1, taker_txs=3,
        op_cost=6_000,                        # US$ 49 por mês: servidor com nó completo e inferência
        c_ref=5_000,                          # todo trade a partir de V_piso pesa 1: G_i é contagem
        v_teto=BTC // 4,                      # teto atual por trade na Bisq
        wallet_x=(1, 10)),                    # suposição
    population=(("racional", 0.987), ("desertor", 0.009), ("provocador", 0.004)),   # disputas da Bisq (T17)
    sizes=(BTC // 200, BTC // 100, BTC // 100, BTC // 50, BTC // 50, BTC // 20, BTC // 10),   # média 0,031 BTC
    rate=8.0,                                 # suposição: ocupa ~60 % da cobertura de quatro moderadores
    capital=33 * BTC // 100,                  # com ele, o lastro do v0 vale o bond de um mediador da Bisq
    rivals=3)

FARTO = World(
    name="farto",
    params=Params(dao=True),
    population=(("racional", 1.0),),
    sizes=(BTC // 100, BTC // 50, BTC // 20, BTC // 10, BTC // 5),
    rate=2.0,
    capital=20 * BTC,
    lastro=20 * BTC)

WORLDS = {w.name: w for w in (ESCASSO, FARTO)}
