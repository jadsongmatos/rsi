"""Mundos de treino (§10.7, T17): quanto existe de cada recurso, e de onde saiu cada número.

ESCASSO é o padrão. Tudo é em BTC: não há BSQ nem DAO que reponha o que o moderador paga. Ele entra com uma
carteira só, e dela saem o lastro, os vereditos, a mineração, o custo de ficar no ar e cada token que ele gera
para decidir. Quem entra com muito dinheiro tem pouco motivo para trabalhar, então as carteiras são sorteadas
de uma log-normal em que 20 % dos moderadores ficam com 80 % dos BTC: a maioria entra com pouco. A demanda é
disputada com rivais, e os traders também têm carteiras desiguais. FARTO é o controle: lastro e capital de
presente, iguais para todos, DAO que reembolsa e nenhum rival, como o simulador era antes.

As fontes, com data e link, estão no §10.7 da spec. O que não tem fonte está marcado como suposição.
"""
import math
import random
from dataclasses import dataclass, replace
from statistics import NormalDist

from .catalog import FAMILIES
from .env import Env
from .market import ModAccount
from .moderators import V0, Especialista
from .params import BTC, Params
from .tasks import SubsetSum

SATS_PER_USD = 1_471      # US$ 68.000 por BTC (média de novembro de 2026)
BSQ_SATS = 1_260          # sats por BSQ no ciclo 87: só converte o bond da Bisq, que é a régua do capital
SIGMA_80_20 = 2 * NormalDist().inv_cdf(0.8)   # 1,683: a log-normal em que 20 % ficam com 80 % do total


@dataclass(frozen=True)
class World:
    name: str
    params: Params
    population: tuple         # ((perfil, peso), ...)
    sizes: tuple              # valores de referência S das tarefas, com a mesma chance cada um
    rate: float               # tarefas novas por bloco, no mercado inteiro
    capital: int              # a carteira média com que os moderadores entram
    rivals: int = 0           # moderadores v0 que disputam o mesmo mercado
    classes: tuple = ()       # rótulos das classes de tarefa; com eles, cada rival só modera uma
    lastro: int = 0           # lastro já queimado na entrada, fora do capital: só o controle dá isso
    sigma: float = 0.0        # dispersão (log-normal) das carteiras de entrada; 0: todas iguais à média
    floor: int = 0            # ninguém entra com menos que isto
    l_base: int = BTC         # L_i,τ: limite por histórico (§8.3)
    l_step: int = BTC // 20

    @property
    def median(self):
        """Metade dos moderadores sorteia menos que isto."""
        return round(self.capital * math.exp(-self.sigma ** 2 / 2))

    def wallet(self, seed, mod_id):
        """A carteira de entrada: sorteada por semente e cadeira, a mesma para qualquer política."""
        if not self.sigma:
            return self.capital
        rng, mu = random.Random(f"{seed}:capital:{mod_id}"), math.log(self.capital) - self.sigma ** 2 / 2
        return max(self.floor, round(rng.lognormvariate(mu, self.sigma)))

    def account(self, mod_id, seed):
        return ModAccount(mod_id, b_i=self.lastro, k_i=self.wallet(seed, mod_id), l_base=self.l_base,
                          l_step=self.l_step)

    def env(self, policies, seed, motor=Env, names=None):
        """O mercado com as políticas dadas ({mod_id: política}) mais os rivais do mundo, com os nomes dados ou rival1,
        rival2…"""
        classes = [SubsetSum(label=x) for x in self.classes]
        names = names or [f"rival{k + 1}" for k in range(self.rivals)]
        rivals = {m: Especialista(classes[k % len(classes)].tau) if classes else V0() for k, m in enumerate(names)}
        mods = {**policies, **rivals}
        return motor(self.params, [(pol, self.account(m, seed)) for m, pol in mods.items()], self.population, seed,
                     self.rate, v_choices=self.sizes, classes=classes)


ESCASSO = World(
    name="escasso",
    params=Params(
        mining_fee=400,                       # ~200 vB a 2 sat/vB, o mínimo da Bisq para trades
        maker_fee_bp=15, taker_fee_bp=115,    # taxas da Bisq pagas em BTC
        maker_txs=1, taker_txs=3,
        op_cost=4_600,                        # US$ 38 por mês: servidor com nó completo
        decision_tokens=2_234,                # tokens por resposta e custo por milhão deles, com a leitura:
        token_price=2_312,                    # medidos na rodada real do GLM 5.3 Flash (98 sats em 19 respostas)
        c_ref=5_000,                          # todo trade a partir de V_piso pesa 1: G_i é contagem
        v_teto=BTC // 4,                      # teto atual por trade na Bisq
        wallet_x=(1, 10)),                    # suposição
    population=(("racional", 0.987), ("desertor", 0.009), ("provocador", 0.004)),   # disputas da Bisq (T17)
    sizes=(BTC // 200, BTC // 100, BTC // 100, BTC // 50, BTC // 50, BTC // 20, BTC // 10),   # média 0,031 BTC
    rate=8.0,                                 # suposição: ocupa em média ~3/4 da cobertura dos quatro
    capital=33 * BTC // 100,                  # na média, o lastro do v0 vale o bond de um mediador da Bisq
    sigma=SIGMA_80_20,                        # 20 % dos moderadores entram com 80 % dos BTC
    floor=1_964_475,                          # cobre o menor trade (D/θ + D/η) e um trimestre no ar
    rivals=3)

ESPECIALISTAS = replace(
    ESCASSO,
    name="especialistas",
    classes=FAMILIES,                          # as três famílias do catálogo de tarefas reais, na proporção dele
    params=replace(ESCASSO.params, known_mods=2))   # cada dono só conhece metade dos moderadores

FARTO = World(
    name="farto",
    params=Params(dao=True),
    population=(("racional", 1.0),),
    sizes=(BTC // 100, BTC // 50, BTC // 20, BTC // 10, BTC // 5),
    rate=2.0,
    capital=20 * BTC,
    lastro=20 * BTC)

WORLDS = {w.name: w for w in (ESCASSO, ESPECIALISTAS, FARTO)}
