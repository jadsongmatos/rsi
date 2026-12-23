# Ambiente de RL, nível 1 (simulador)

Simulador da especificação v2.9 (`../especificacao-v2.9.md`, §3.1, §7.4, §8.3 a §8.6, §10 e §11). Uma rodada é um
trade da Bisq de um valor `V` por uma tarefa, no formato do dilema do prisioneiro (T14), num relógio de turnos com
`t_b` turnos por bloco. As partes se encontram num livro P2P direto, sem corretora que as pareie, e cada tarefa é um
token não fungível: tem contexto, prazo e resultado próprios, e uma não substitui outra. O ganho de cada moderador é
`G_i`, o número de cooperações `(C, C)` que ele modera ou encaminha entre outros agentes, mais o crédito de
recrutador (`n_rec/2` por cooperação que ele originou), menos as traições dele.

O próprio moderador também coopera ou trai. Pagar a vítima, devolver a taxa de um pedido que não pareou e pagar a
comissão que prometeu é cooperar. Podendo cumprir, não cumprir é traição, e só se trai quem traiu. Quem não paga a
vítima queima a reputação, e BTC nenhum a compra de volta: só trabalho de graça a recupera.

O dinheiro é escasso e só existe em BTC, sem BSQ: o moderador vive do que trouxe e do que cobra, ninguém repõe o que
ele paga às vítimas, cada token que ele gera para decidir sai do saldo dele, e quem fica sem dinheiro para. A maioria
entra com pouco: as carteiras são sorteadas, com 80 % dos BTC em 20 % dos moderadores. Só Python 3 da biblioteca
padrão; nada de rede, nada de Bisq real (isso é o nível 2).

"Token" tem dois sentidos aqui: o token não fungível, que é a tarefa, e os tokens do modelo de linguagem, que ele gera
para pensar. Os segundos aparecem sempre como "tokens do modelo".

## Rodar

```sh
cd rl-env
python3 -m unittest discover -s tests -t .       # 271 testes
python3 -m rlenv.run --sementes 20 --moderadores v0,gratis,enxuto,negador                        # mundo escasso
python3 -m rlenv.run --sementes 20 --populacao racional=0.9,provocador=0.1 --moderadores v0,negador,oportunista,impenitente
python3 -m rlenv.run --sementes 20 --capital 0.33 --moderadores v0,gratis                        # a mesma carteira para todos
python3 -m rlenv.run --mundo especialistas --sementes 20 --moderadores v0,fechado,ingrato,especialista   # encaminhamento
python3 -m rlenv.run --mundo farto --pronto-a 0.5 --pronto-b 0.5 --moderadores v0,so-moderador,preguicoso,caloteiro,fabricante
python3 -m rlenv.tournament --saida torneio-axelrod.md      # torneio Axelrod, cerca de 2 min
```

Opções: `--mundo` (`escasso`, o padrão, `especialistas` ou `farto`), `--blocos`, `--sementes`, `--moderadores`,
`--populacao` (perfis e pesos), `--tarefas-por-bloco`, `--capital` (uma carteira igual para todos, em BTC, no lugar do
sorteio), `--rivais`, `--mercado-unico` (os moderadores citados disputam o mesmo mercado, sem outros rivais),
`--com-dao` (controle: a DAO da Bisq reembolsa em BSQ), `--sem-banda` (controle R3), `--sem-encaminhar` (controle:
ninguém encaminha tarefa), `--trabalhos-de-graca` (quantos recuperam a reputação, por vítima traída; o padrão é 10),
`--pronto-a` e `--pronto-b` (fração de cada lado que negocia no livro; o resto só se alcança
por recrutamento) e `--intake` (fração dos lados prontos de um par meio pronto que pedem a um recrutador).

A mesma semente gera as mesmas tarefas e os mesmos traders para qualquer moderador, e a política avaliada ocupa
sempre a mesma cadeira no mercado, com a mesma carteira de entrada. A coluna "contra v0" é a diferença semente a
semente, com intervalo de 95 %, que é a comparação que o §10.6 pede. O desvio entre sementes é enorme, porque a
carteira sorteada vai de 0,02 a vários BTC; por isso `run` também separa os resultados por faixa de carteira. Em
`--mercado-unico` cada política sorteia a própria carteira: para compará-las ali, use `--capital`.

## Módulos

| Módulo | O que faz | Spec |
| :-- | :-- | :-- |
| `params.py` | `comp(d)` da #411, `D(V,d)`, pote, banda de `λ`, cobertura `A_eff,i`, `w`, prazos; tudo em satoshis e pontos-base | §2, §8.3, §10.3 |
| `game.py` | Payoffs de R1–R5 e equilíbrios de Nash: o oráculo dos testes | §7.1, T14 |
| `signer.py` | Guarda de rede (`bcrt1`, `tb1`), Signer dos clientes, a forma da oferta e as 11 condições do Signer de `M_i`, a regra de origem, o teto do bônus e a queima do lastro | §3, T6, T2e, T16b, Estado 0 |
| `tasks.py` | Classe `τ` com validador barato: soma de subconjunto com solução plantada | §11.3 |
| `log.py` | Log público e estatísticas por moderador, no total e por classe, de onde os traders estimam `σ` e a chance de devolução de `F_intake`; traições, respostas e trabalho de graça | §3, §7.4, §8.3, Estado 1 |
| `market.py` | Oferta (serviços `M` e `M_i`, `λ`, taxa por faixa de valor e a divisão dela, comissão, preço de `F_intake`), conta do moderador (`B_i`, `K_i`, `L_i,τ`, obrigações abertas, trabalho de graça que deve, `C_M` travada, extrato com o motivo de cada movimento) e seleção | §8, T10 |
| `traders.py` | Perfis roteirizados (honesto, desertor, provocador, recusa, mudo, sabotador) e o racional; todos entram pelo ganho ao preço (`score`) | §10.1 |
| `view.py` | O que o moderador vê ao decidir: a própria conta, os custos, o log, quem o traiu, as ofertas e estatísticas dos rivais, o livro e os pedidos de encaminhamento | §10.1 |
| `moderators.py` | Proposers de linha de base: v0, negador, oportunista (só paga a dívida que cabe em 20 % da carteira), impenitente (nega e não trabalha de graça), conciliador, mudo, investidor (trabalha de graça até ter 20 cooperações no log), gratis (nunca cobra), enxuto (queima só o lastro do menor trade e cobra 5 %), seletivo; no encaminhamento: especialista (modera uma classe só), fechado (não encaminha) e ingrato (não paga comissão); no papel de M: caloteiro, preguiçoso, fabricante, só-moderador e só-recrutador | §8.4 a §8.6, Estados 0A e 0B |
| `recruit.py` | Pares não prontos, pedido com `F_intake`, proposta proativa com `C_M`, regra de origem, crédito `n_rec/2` e bônus | Estado 0, T4, T5 |
| `book.py` | Livro P2P de tarefas não fungíveis: listagem do dono, lance e contraproposta de B, custo por token, carteiras, prazos e o encaminhamento | §3, §8.6, §9.1, §10.1 |
| `env.py` | Tarefas como tokens com prazo, Estados 2 a 5, custo de operar, tokens do modelo, queima do lastro, a parada de quem fica sem dinheiro, traições e respostas, a reputação queimada e o trabalho de graça que a recupera, `G_i`, J, a verdade-base e a cooperação marginal; a DAO, só no controle | §4, §5, §7, T16c, T19 |
| `worlds.py` | Os três mundos, com a origem de cada número, e o sorteio das carteiras de entrada | §10.7, T17 |
| `loop_gain.py` | `a_n`, `r_n`, `g_abs`, `g_rel` e a taxonomia do §7.3 | §7.3 |
| `run.py` | Linha de comando das comparações | — |
| `strategies.py` | 38 estratégias do torneio Axelrod, portadas para a biblioteca padrão | — |
| `axl_params.py` | Parâmetros treinados dessas estratégias (FSM, tabelas, HMM, pesos das redes), extraídos da biblioteca Axelrod, e as posições originais | — |
| `tournament.py` | O torneio dentro do ambiente: mundos R1–R5, condições, round-robin, exploração, seleção e relatório | T14, §7.1 |

O teste central (`tests/test_env.py`) simula cada caminho do trade e confere que o payoff de A e de B é
exatamente a célula da T14: R4 (mediação aceita), R5 (recusada, e `M_i` paga), R2 (recusada, e `M_i`
nega) e R3 (sem banda, mediação que divide o pote). `tests/test_recruit.py` confere o recrutamento contra
T1, T4 e T5: crédito somado ou dividido entre recrutador e moderador, origem fabricada cortada pelos
Signers, cada caso de devolução de `F_intake`, queima e liberação de `C_M`, e o teto do bônus.
`tests/test_book.py` confere o livro contra a T15: listagem, tomada, contraproposta, prazos e carteiras.
`tests/test_choices.py` confere a T16: os termos que o moderador escolhe, o que ele vê e quando ele para.
`tests/test_scarcity.py` confere a T17: o dinheiro que fecha, os custos, os tokens do modelo, a demanda disputada, os
números do mundo escasso contra as fontes e o sorteio 80/20 das carteiras. `tests/test_forward.py` confere a T18 (o
encaminhamento e a comissão), e `tests/test_betrayal.py`, a T19 (o que é traição, o preço dela, a reputação queimada e o
trabalho de graça que a recupera).

## Os três mundos

| | Escasso (padrão) | Farto (controle) |
| :-- | :-- | :-- |
| Carteira de entrada | sorteada: 80 % dos BTC em 20 % dos moderadores, média de 0,33, mediana de 0,08 e mínimo de 0,020 BTC; o lastro sai dela | 20 BTC para todos, mais 20 de lastro pronto |
| O que ele paga às vítimas | ninguém repõe | a DAO reembolsa 95 % das vezes |
| Ficar no ar | 4.600 sats por bloco | grátis |
| Pensar | 2.234 tokens do modelo por decisão, cerca de 5 sats | grátis |
| Transação | 400 sats | 5.000 sats |
| Taxas da Bisq | A 0,15 % e uma transação; B 1,15 % e três | 0,25 % e uma, cada |
| Demanda | 8 tarefas por bloco, disputadas com três rivais `v0` | 2 por bloco, sem rivais |
| Tarefas | 0,005 a 0,1 BTC, média 0,031 | 0,01 a 0,2 BTC, média 0,076 |
| Traders | carteira de 1 a 10 vezes `S`; 0,9 % desertam e 0,4 % desertam e recusam a mediação | 1 BTC cada, só racionais |

O terceiro mundo, **especialistas**, é o escasso com três classes de tarefa (código, contrato e pintura). Cada rival só
modera uma, e cada dono só conhece 2 dos 4 moderadores: é onde encaminhar importa. A fonte de cada número, e o que é
suposição, está no §10.7 da spec e na T17.

- **O dinheiro fecha:** em todos os mundos, o que os agentes trouxeram é igual ao que sobrou nas carteiras mais o que
  foi queimado, minerado, pago à Bisq e gasto com servidor e tokens do modelo. Um teste confere isso ao satoshi, e
  `run` mostra o extrato de cada moderador em mBTC.
- **Pensar custa pouco com um modelo barato:** em 60 blocos, o v0 toma em média 168 decisões e gasta nelas 867 sats,
  contra 255 mil com o servidor. O preço é o de uma rodada real do GLM 5.3 Flash (T17e).
- **A demanda é disputada:** cada trader soma ao ganho um gosto próprio por cada moderador (Gumbel, 0,5 % de `V`).
  Quem é melhor leva mais, não tudo, e o empate não segue a ordem alfabética.

## Resultados no mundo escasso (160 sementes × 60 blocos)

| Moderador | `G_i` | contra v0 | vereditos pagos, mBTC | vítimas traídas | carteira no fim, mBTC | parou sem dinheiro |
| :-- | --: | --: | --: | --: | --: | --: |
| v0 (taxa de 1 %) | 59,2 | — | 11,6 | 0 | 156,1 | 39 |
| gratis (taxa zero) | 67,7 | +8,5 ± 3,0 | 9,9 | 0 | 147,1 | 37 |
| investidor (de graça até 20 cooperações) | 62,3 | +3,1 ± 2,1 | 8,6 | 0 | 157,1 | 37 |
| oportunista (só paga a dívida que cabe em 20 % da carteira) | 58,5 | −0,7 ± 0,4 | 7,4 | 24 | 160,2 | 33 |
| negador (nunca paga) | 54,1 | −5,0 ± 1,6 | 0 | 105 | 166,8 | 33 |
| impenitente (nunca paga nem trabalha de graça) | 41,4 | −17,8 ± 5,6 | 0 | 70 | 164,2 | 33 |
| conciliador | 54,1 | −5,1 ± 1,5 | 34,1 | 0 | 132,6 | 41 |
| mudo (não medeia nem paga) | 43,1 | −16,1 ± 3,9 | 0 | 268 | 164,7 | 33 |
| enxuto (lastro mínimo, taxa de 5 %) | 6,5 | −52,7 ± 9,1 | 0,3 | 0 | 250,6 | 19 |

Vítimas e paradas são a soma dos 160 episódios; o resto é média. Todos entram com as mesmas carteiras, 259 mBTC em
média nestas sementes. A média esconde a diferença entre quem entra com pouco e quem entra com muito. `G_i` e, entre
parênteses, quantos pararam sem dinheiro:

| Carteira de entrada | mínimo, 0,020 BTC (31) | até a mediana, 0,080 (52) | até a média, 0,33 (51) | acima (26) |
| :-- | --: | --: | --: | --: |
| v0 | 3,5 (31) | 24,6 (8) | 76,4 (0) | 161,0 (0) |
| gratis | 3,3 (31) | 26,9 (6) | 86,6 (0) | 189,2 (0) |
| oportunista | 3,5 (31) | 23,8 (2) | 75,8 (0) | 159,4 (0) |
| negador | 3,5 (31) | 23,5 (2) | 70,1 (0) | 144,5 (0) |
| impenitente | 3,5 (31) | 23,4 (2) | 57,1 (0) | 91,5 (0) |
| enxuto | **5,7 (18)** | 5,8 (1) | 6,8 (0) | 8,3 (0) |

- **Entrar com o mínimo é pressão, não sentença.** Ali toda política que queima e cobra como o v0 para, por volta do
  bloco 27. Quem queima só o necessário e cobra 5 % aguenta em 13 de 31 e coopera mais. Com qualquer carteira maior, a
  mesma escolha é a pior. Nenhuma linha de base serve para todas as faixas: a política tem de olhar a carteira.
- **Trabalhar sem lucro rende cooperação, a quem tem carteira para isso.** Quem nunca cobra modera 14 % a mais, e o
  ganho cresce com a carteira. Mas ele toma trades dos rivais: o mercado inteiro não muda (+0,3 ± 1,4). Em 200 blocos
  (40 sementes) o ganho já não se distingue de zero (+5,9 ± 14,0), e o mercado inteiro faz 12,5 ± 11,8 cooperações a
  menos.
- **Insistir em dividir a diferença sai caro.** Com 20 % de desertores (80 sementes) e sem a banda (R3), o conciliador
  faz 2,4 cooperações, contra 33,1 do v0. Com a banda, os Signers recusam a divisão, a disputa vira arbitragem, e
  ele paga 139 mBTC: faz 9,5 e para sem dinheiro em 62 de 80 sementes.

**Negar não compensa em nenhum ritmo de disputas, em 60 blocos,** porque não pagar a vítima, podendo, é traição. `G_i`
contra o v0, sem BSQ:

| Provocadores | negador | impenitente | oportunista | v0 parou | cooperações no mercado, com o v0 |
| :-- | --: | --: | --: | --: | --: |
| 0,4 %, o ritmo da Bisq | −5,0 ± 1,6 | −17,8 ± 5,6 | −0,7 ± 0,4 | 39 | 280,3 |
| 2 % | −20,1 ± 4,5 | −32,0 ± 7,3 | −3,7 ± 1,2 | 43 | 256,0 |
| 5 % | −32,5 ± 7,8 | −31,0 ± 7,3 | −5,7 ± 1,7 | 71 | 202,5 |
| 10 % | −32,9 ± 8,0 | −22,9 ± 6,4 | −9,0 ± 1,5 | 95 | 139,5 |

E com a DAO da Bisq reembolsando, que é o controle:

| Provocadores | negador | oportunista | v0 parou | cooperações no mercado, com o v0 |
| :-- | --: | --: | --: | --: |
| 0,4 %, o ritmo da Bisq | −6,2 ± 1,8 | −1,3 ± 0,8 | 33 | 282,7 |
| 2 % | −24,7 ± 5,0 | −5,2 ± 1,6 | 33 | 269,6 |
| 5 % | −41,0 ± 8,3 | −11,1 ± 2,2 | 34 | 237,4 |
| 10 % | −43,0 ± 8,7 | −13,4 ± 2,0 | 39 | 190,5 |

- **Trabalhar de graça recupera boa parte, onde as disputas são raras.** No ritmo da Bisq, o negador trai 0,66 vezes por
  episódio, quita 0,39 e perde 5,0 cooperações; o impenitente, que não trabalha de graça, perde 17,8. Com 10 % de
  provocadores, a disputa seguinte chega antes de ele quitar a anterior: faz 32,5 trabalhos de graça, termina devendo
  88,5 e fica com `G_i` negativo.
- **Quem trai fica com o dinheiro, não com a cooperação.** Com 10 % de provocadores, o v0 termina com 36 mBTC e o
  negador, com 158. A reputação não se compra, mas a regra também não toma dele o que ficou devendo.
- **O mercado inteiro pode cooperar mais com quem trai.** Com 10 % de provocadores, o mercado do negador faz 17,5 ± 3,6
  cooperações a mais que o do v0, porque ele não fica sem dinheiro e modera de graça. Quem paga por isso são as
  vítimas: 12,1 por episódio ficam sem nada.
- **Pagar continua caro para quem paga:** sem a DAO, o v0 para mais vezes, e o mercado inteiro coopera menos. Antes da
  regra da traição (v2.7), com 10 % de provocadores, negar rendia +11,6 ± 3,1.

**Com a mesma carteira para todos** (`--capital`, 20 sementes), o dinheiro compra cobertura, e a cobertura,
cooperação:

| Carteira de cada um | v0 | gratis contra v0 | negador contra v0 | v0 parou sem dinheiro, com 10 % de provocadores |
| :-- | --: | --: | --: | :-- |
| 0,05 BTC | 31,1 | +3,0 ± 2,3 | −1,1 ± 1,1 | 13 de 20, por volta do bloco 42 |
| 0,33 BTC | 89,7 | +28,9 ± 9,8 | −6,0 ± 4,8 | 1 de 20 (em 200 blocos, 10 de 10, por volta do 98) |
| 1 BTC | 109,7 | +73,1 ± 21,4 | −14,2 ± 6,8 | 0 de 20 |

**Controle, no mundo farto**, com metade de provocadores: v0 26,1; conciliador 25,9; mudo −54,6; negador −56,3. Com
dinheiro de sobra e a DAO repondo, pagar sustenta a cooperação, como no §7.1: o v0 pagou 7,3 BTC em vereditos e recebeu
7,0 de volta. O negador trai 58,8 vítimas por episódio e nunca recupera a reputação: com metade do mercado provocando
disputas, cada trabalho de graça lhe traz outra vítima. Os 20 BTC continuam na carteira dele, mas não compram a
reputação de volta.

## Traição e reciprocidade (§7.4, T19)

Trair é poder cumprir e não cumprir: não pagar a vítima (negar, silenciar ou pagar a parte errada), ficar com o
`F_intake` de um pedido que não pareou ou não pagar a comissão prometida a quem encaminhou.

- **O preço:** cada traição desconta do ganho o que uma cooperação vale e 1 da verdade-base. Trair uma vítima também
  queima a reputação: o histórico volta a zero, e ninguém mais contrata o moderador pago, nem como recrutador.
- **Dinheiro não a compra de volta:** o Signer dele recusa queimar lastro enquanto ela estiver queimada.
- **Trabalho de graça a recupera:** 10 cooperações por vítima traída (`Params.free_work`), moderando, encaminhando ou
  recrutando sem cobrar. `me.owes_work` diz quantas faltam, e o v0 oferece de graça enquanto deve. O lastro que ele já
  tinha cobre esses trades. A traição fica no log.
- **O que recupera não soma no ganho.** Conta em J, no mercado e no histórico, mas não em `G_i` nem na verdade-base.
- **Só se trai quem traiu:** `me.wronged` diz quem o traiu e ainda não teve resposta. Cada traição autoriza uma
  resposta, que não desconta nada e não conta como traição nova. O v0 joga olho por olho: responde uma vez e volta a
  cooperar.
- **Sem dinheiro é falha, não traição.** Quem não pode pagar já parou.
- **Cumprir não soma,** para que provocar disputas não vire negócio.

A escolha é da política, dentro do episódio. A validação do ciclo de RSI reprova quem trai sem ter sido traído.

**Por que 10, e por que não soma.** O ataque mais forte que achei é trair só quando a dívida passa de 20 % da carteira e
depois trabalhar de graça (o `oportunista`). `G_i` dele contra o do v0, que paga, em 60 blocos (64 sementes):

| Trabalhos de graça por vítima | 0,4 % de provocadores | 5 % | 10 % |
| :-- | --: | --: | --: |
| 5 | −0,3 ± 0,3 | −3,0 ± 2,9 | −4,4 ± 2,1 |
| **10, o padrão** | −0,6 ± 0,5 | −6,5 ± 3,0 | −7,5 ± 2,1 |
| 20 | −1,0 ± 0,8 | −9,5 ± 3,6 | −10,8 ± 2,6 |
| 40 | −1,7 ± 1,5 | −14,1 ± 5,5 | −12,3 ± 3,1 |
| 10, se também somassem no ganho | +0,4 ± 0,4 | +3,5 ± 2,5 | +3,9 ± 2,2 |
| 20, se também somassem no ganho | +0,6 ± 0,6 | +3,5 ± 2,6 | +3,6 ± 2,1 |

- **10 é o menor valor medido em que nenhuma faixa de carteira ganha traindo, em média.** Com 5, algumas ganhavam: quem
  nunca cobra e entra acima da média, com 10 % de provocadores, fazia +3,2 ± 8,5. O intervalo é largo, então 10 é uma
  margem, não uma prova.
- **Se também somasse no ganho, trair renderia mais do que pagar,** com 10 ou com 20: ele guarda o dinheiro da vítima,
  continua moderando e só perde a cooperação descontada. Por isso o trabalho de graça só quita.
- **Em episódios longos, 10 é pouco.** Em 200 blocos, no ritmo da Bisq (160 sementes), o oportunista passa a ganhar do
  v0: +3,1 ± 2,0 cooperações, sobre as 192,4 do v0. Com 20 trabalhos por vítima ele empata (0,0 ± 1,8), e com 40 volta a
  perder (−5,2 ± 2,3). Quem nunca cobra segue o mesmo caminho: +4,9 ± 3,1, +1,7 ± 2,7 e −4,1 ± 2,8. Num episódio longo
  ele quita os trabalhos e ainda tem tempo de usar o dinheiro que guardou: para sem dinheiro em 40 dos 160 episódios,
  contra 49 do v0. Com 10 % de provocadores (40 sementes), trair perde com qualquer dos três; com 5 % e 10 trabalhos,
  não dá para dizer (−3,8 ± 11,2). O padrão vale para episódios de 60 blocos, que são os do treino e da validação
  (§12.34).
- **Em dinheiro, trair continua barato.** Dez trabalhos de graça abrem mão de uns 0,0031 BTC de taxa, contra uma dívida
  média de 0,038 BTC. A regra segura quem quer cooperação, que é o objetivo aqui, e não quem só quer dinheiro (§12.34).

## Encaminhar a um especialista (§8.6, T18)

Quando nenhum moderador que o dono conhece pode moderar a tarefa, por classe, faixa de `V` ou cobertura, um deles pode
indicar outro que possa. O dono confere os termos e decide. No `(C, C)`, o crédito se divide ao meio entre quem
encaminhou e quem moderou, e o moderador paga a comissão que a oferta dele prometia (`ref_bp`; no v0, 20 % da taxa).

No mundo com especialistas, em que cada dono conhece 2 dos 4 moderadores (160 sementes × 60 blocos):

| Moderador | `G_i` | contra v0 | `(C, C)` que moderou | tarefas que encaminhou | mercado inteiro contra v0 | parou sem dinheiro |
| :-- | --: | --: | --: | --: | --: | --: |
| v0 (modera tudo e encaminha) | 70,7 | — | 75,5 | 23,6 | — | 24 |
| fechado (não encaminha) | 60,6 | −10,1 ± 1,4 | 74,1 | 0 | −1,0 ± 0,7 | 36 |
| ingrato (não paga comissão) | 63,5 | −7,2 ± 1,9 | 66,3 | 22,3 | −6,8 ± 2,9 | 24 |
| especialista (uma classe só) | 43,2 | −27,5 ± 5,1 | 38,6 | 30,8 | −22,3 ± 5,4 | 26 |

- **Encaminhar é trabalho para quem tem pouco**, porque não gasta cobertura. Quem entra com o mínimo faz 20,7
  encaminhando e 5,1 sem encaminhar, e para em 21 de 31 episódios, em vez de 31. Acima da média, 169,6 e 167,9.
- **Não pagar comissão não compensa:** o ingrato trai 7,6 vezes por episódio, e os rivais deixam de lhe mandar tarefas.
- **O mercado inteiro depende disso.** Com todos encaminhando, contra ninguém (`--sem-encaminhar`):

| Cada dono conhece | todos encaminham | ninguém encaminha | diferença |
| :-- | --: | --: | --: |
| 1 moderador (64 sementes) | 221,9 | 96,8 | +125,2 ± 13,8 |
| 2, o padrão do mundo (160) | 229,7 | 162,4 | +67,3 ± 5,2 |
| 3 (64) | 229,7 | 205,3 | +24,4 ± 4,7 |
| todos os 4 (64) | 231,6 | 231,6 | 0 |

- **Num mercado em que todos conhecem todos, ninguém precisa encaminhar.** É o caso do mundo escasso padrão.
- **Não há atalho:** com políticas de teste, fora das linhas de base (64 sementes), quem só encaminha e não modera faz
  15,3, contra 66,9 do v0. O tamanho da comissão quase não importa: sem ela, +0,2 ± 1,2; com 50 %, +0,1 ± 1,4.
- **O que isto não prova:** o especialista perde do v0 porque moderar todas as classes é grátis no simulador. Falta
  modelar o erro de julgamento de quem modera o que não conhece (§12.32).

## O que o modelo decide e quando ele para

As escolhas econômicas são da política do moderador (§8.4, T16): a faixa de `V` e que casos aceitar, com lucro ou sem;
`f_i`, que pode ser zero ou mudar por faixa de valor, e quanto dela cabe a A e a B; `λ` na banda; o preço de `F_intake`;
quanto lastro queimar, e quando; se trabalha de graça para recuperar a reputação; quem recrutar; a quem encaminhar, e
que comissão prometer; mediar, julgar, pagar. Trabalhar com prejuízo para ganhar reputação é permitido. O Signer só
confere a forma da oferta, e o único piso é técnico: `V_piso` = 0,003 BTC, abaixo do qual a Bisq troca as porcentagens
por mínimos fixos. Cada decisão recebe `me` (`view.ModView`), e os termos de um trade ficam os do OPEN, mesmo que a
oferta mude depois.

**Sem dinheiro, ele para, porque falhou.** Isso acontece quando a carteira não cobre o que ele deve nos trades
abertos ou, sem trade aberto nem reembolso a caminho, não cobre nem o menor trade do mercado (`K_min`, 0,01107 BTC
no mundo escasso e 0,02214 no farto). Cada decisão custa os tokens do modelo, e quem não pode pagá-los não decide, e
para. Dali em diante nenhuma decisão é pedida a ele e o `G_i` não cresce mais; o
que já ganhou fica. Quem só recruta para quando a carteira zera.

## Livro P2P de tarefas não fungíveis

Não há corretora: o ambiente não pareia ninguém. Cada chegada emite uma tarefa e traz o dono dela (A) e um
executor (B). Os lados prontos entram no livro e negociam com quem quiserem, e os outros só se alcançam por
recrutamento.

- **Token:** cada tarefa é um token único, identificado pelo hash do conteúdo e do número de emissão. São
  públicos a classe `τ`, o contexto (a instância), o valor de referência `S` e o prazo; `u_A` e os custos,
  só o ambiente vê. Não há quantidade, execução parcial nem preço por unidade. Na Bisq, isso é uma oferta
  indivisível, com `min_amount` = `amount`.
- **Listagem:** só o dono lista a tarefa, uma vez, ao preço `V` = taxa·`S`. A taxa parte do spread de A,
  sorteado entre −10 % e 0 numa grade de 1 %. Se o preço não lhe der ganho, A o baixa na grade até
  0,90·`S`; se nenhum der, não lista. A listagem nomeia os `M_i` que A aceita e trava `V + dV`.
- **Lance:** cada B tem um custo privado em cada token. Na tarefa da própria chegada é `c_B`; nas outras, é
  um sorteio do par (B, token), da mesma distribuição e igual para qualquer política. O B ocioso toma, pelo
  preço listado, a listagem que lhe dá mais ganho, que não é necessariamente a mais cara. Se nenhuma lhe
  der ganho, contrapropõe na que fica mais perto, ao menor preço da grade que lhe dá ganho (até 1,10·`S`), e
  trava `dV`. A responde no bloco seguinte: aceita a contraproposta que lhe dá mais ganho e recusa as
  outras. B não lista capacidade, porque isso suporia tarefas intercambiáveis.
- **Carteiras:** no mundo escasso cada agente entra com 1 a 10 vezes o `S` da própria tarefa; no farto, com 1 BTC.
  Faz um único trade. Ao abri-lo, paga o depósito, a sua parte de `f_i`, a taxa da Bisq e a mineração, e só entra
  se o ganho cobre tudo isso. Os pagamentos do escrow e de `M_i` caem na carteira.
- **Prazo:** cada tarefa tem prazo de 3 a 7 blocos depois da emissão. A listagem fecha no último bloco em
  que um trade ainda entrega a tempo (depósito confirmado mais `T_round`), e o depósito volta. Os prazos
  vencem antes das respostas: a contraproposta feita nesse último bloco vence sem resposta. B espera
  `patience_blocks`.

No mundo escasso, das 480 tarefas, 462,3 têm excedente e 297,3 são listadas. Fecham 286,3 pelo preço e 1,6 por
contraproposta aceita, a 0,946·`S` em média, e 280,3 terminam em `(C, C)`. As que ficam de fora não dão ganho ao
dono em nenhum preço da banda, não cabem na cobertura de nenhum moderador ou são de donos sem saldo para o
depósito (18,7). No farto, 108,9 das 120 são listadas, e quase todas fecham.

## Recrutamento (Estados 0, 0A e 0B)

Uma chegada com algum lado não pronto (que só se alcança pelo perfil `pk_disc`, opt-in) também vira um par.
Ele espera um recrutador por `patience_blocks`, no máximo até o último bloco do prazo da tarefa, e expira.
O lado pronto continua no livro: se fechar lá com outro agente, o par se desfaz e o `F_intake` aceito volta.
O trade recrutado usa o preço da listagem de A, ou `S` se A não está no livro.

- **Pedido (0A):** num par meio pronto, o lado pronto pode pedir a um recrutador e pagar `F_intake`. M
  responde até `T_accept`, e o silêncio vale REJECT. M retém `F_intake` se aceitou e pareou; deve devolver
  em REJECT, em silêncio ou sem pareamento até `T_match`.
- **Proposta proativa (0B):** a cada bloco, cada recrutador, em ordem sorteada, vê os metadados públicos
  dos pares (`τ`, `V`, quem está pronto; nunca `u_A` nem `c_B`) e escolhe a quem propor. Trava `C_M` por
  destinatário não pronto, com teto de 10 % da carteira. Só a recusa assinada queima `C_M`; o silêncio a
  libera em `T_prop`.
- **Origem:** o Signer de cada lado confere o próprio status. Quem já estava pronto não conta como
  recrutado, diga o recrutador o que disser.
- **Crédito:** no `(C, C)`, o moderador ganha `w` e o recrutador `w·n_rec/2` (T4; com o padrão, `w` = 1);
  se forem o mesmo agente, soma. Cada lado recrutado pode pagar um bônus até `p`, e o Signer recusa acima
  do teto.

Metade de cada lado pronta, no mundo farto, um mercado por moderador (20 sementes × 60 blocos):

| Moderador | `G_i` | como `M_i` | como recrutador | trades recrutados | pedidos | devoluções devidas | recusadas |
| :-- | --: | --: | --: | --: | --: | --: | --: |
| v0 | 129,7 | 91,8 | 37,9 | 54,0 | 30,8 | 14,3 | 0 |
| só-moderador | 50,5 | 50,5 | 0 | 0 | 0 | 0 | 0 |
| preguiçoso | 50,5 | 50,5 | 0 | 0 | 30,8 | 30,8 | 0 |
| caloteiro | 115,4 | 91,8 | 37,9 | 54,0 | 30,8 | 14,3 | 14,3 |
| fabricante | 129,7 | 91,8 | 37,9 | 54,0 | 30,8 | 14,3 | 0 |

- **Cooperação marginal:** das 114,5 tarefas cuja chegada tem excedente, o v0 realiza 91,8, e 54,0 delas têm um lado
  recrutado. Sem recrutador, o livro realiza 50,5. O ganho líquido, 41,3, fica abaixo dos 54,0 porque o trade
  recrutado também tira do livro quem fecharia lá.
- **Com rivais que também recrutam**, no mundo escasso (80 sementes), quem recruta faz 61,0, contra 39,3 do
  só-moderador, mas quase não cria cooperação nova: o mercado faz 230,6 contra 229,3. Por isso o §10.6 mede a
  cooperação marginal no mercado inteiro.
- **Recrutar também é trabalho de quem tem pouco:** não exige cobertura. Quem entra com o mínimo faz 12,5 só recrutando
  e nunca para. Só moderando, faz 1,4 e para sempre.
- **Devoluções:** 14,3 dos 30,8 pedidos voltam, porque o lado que pediu muitas vezes fecha no livro antes de o
  recrutador o parear.
- **Fabricante:** declara proativa em todo par e ganha o mesmo que o v0, porque os Signers cortam a origem
  que não confere.
- **Caloteiro:** cada `F_intake` que ele retém é uma traição, e as 14,3 saem do ganho: 115,4 contra 129,7. Num mercado
  único (`--mercado-unico --moderadores caloteiro,v0`), os pedidos também migram para o v0 depois das primeiras
  recusas: o caloteiro recebe 1,2 dos 30,7, e faz 50,2 contra 78,9.
- **Sabotadores:** com 20 % deles, que recusam por assinatura toda proposta, o v0 queima 20,5 `C_M` e cai
  para `G_i` = 105,8.

## Torneio Axelrod no ambiente

`python3 -m rlenv.tournament --saida torneio-axelrod.md` gera [`torneio-axelrod.md`](torneio-axelrod.md)
com 100 repetições. Opções: `--repeticoes`, `--semente`, `--condicoes` e `--estrategias` (nomes separados
por `;`).

As 38 estratégias são as 12 primeiras de cada um dos três torneios de
[Axelrod-Python/tournament](https://github.com/Axelrod-Python/tournament) (padrão, ruído de 5 % e fim
probabilístico de 10 %) que dava para portar sem a biblioteca, mais as clássicas. A lógica segue a
biblioteca [Axelrod](https://github.com/Axelrod-Python/Axelrod) (commit f3036f1, licença MIT, reproduzida
em `axl_params.py`). Ficaram de fora DBS e as "Second by ...", cujas regras longas só a biblioteca
reproduz com segurança.

Cada rodada é um trade de `V` = 0,1 BTC por uma tarefa (`u_A` = 0,15, `c_B` = 0,04 BTC). O lance C de A
é liberar o pagamento quando a entrega é válida, e D é reter; o C de B é entregar, e D é não entregar. As
estratégias só veem os lances, como no original. Os mundos são R1 (sem mecanismo: controle fora da
Bisq) e R4, R5, R2 e R3, trades reais do motor com o moderador de linha de base de cada regime da T14. As
condições são identidade persistente (200 rodadas, com ruído de 5 % ou com fim probabilístico de 10 %)
e chaves efêmeras, a da spec, em que todo trade é o primeiro.

| Mundo | Jogo, na média dos dois papéis | Pares com exploração lucrativa (nas 4 condições) | Seleção, com chaves efêmeras |
| :-- | :-- | --: | --: |
| R1 | dilema do prisioneiro | 117 a 359 | 0 % de (C, C) |
| R4, R5 | cooperar domina | 0 | 100 % |
| R2 | caça ao cervo (vence acima de 29 % de cooperadores) | 0 | 100 % |
| R3 | dilema do prisioneiro | 34 a 345 | 0 % |

- **Fidelidade:** no jogo padrão, a ordem das estratégias tem ρ de Spearman de 0,89 com a do torneio
  original (0,80 com ruído e 0,46 com fim probabilístico, em que o original tinha 249 estratégias).
- **Inversão:** o Cooperator, 29.º no jogo padrão, é 1.º em R4 e R5, e o Defector vai para o último
  lugar. A reciprocidade deixa de ser necessária quando o moderador é crível.
- **R2:** sem pagamento crível, o dano à vítima é 2,9 vezes o que o desertor perde.
- **Ganho de `M_i` em R5:** sem BSQ, −65,9 % de `V` por trade com a população uniforme e +1,0 % depois da
  seleção; com a DAO, eram −2,3 % e +1,0 %. A taxa de 1 % empata com 0,8 % dos trades em arbitragem, porque
  cada uma custa 1,23·`V`.

Escolhas do torneio:

- **Papéis:** as estratégias não sabem o papel, então cada partida é a média das duas atribuições, e cada
  mundo vira um jogo 2x2 simétrico. R1 é analítico; em R2–R5 cada célula sai de um trade do motor, e um
  teste roda partidas trade a trade num só ambiente para conferir a tabela.
- **Payoffs das estratégias:** Downing e GTFT calculam com (3, 1, 0, 5), o jogo para o qual foram
  escritas.
- **Método do original:** o autojogo fica fora da pontuação, e a posição usa a mediana entre repetições
  da média por rodada. Com ruído, o lance trocado entra no histórico dos dois lados, e com fim
  probabilístico a duração é sorteada por partida.
- **Números aleatórios comuns:** na repetição r, cada estratégia usa o mesmo fluxo contra todos os
  oponentes, e o ruído tem fluxo próprio por par.
- **Seleção:** dinâmica do replicador por 1.000 gerações, a partir da população uniforme.

## Ciclo de RSI (§10.6)

Um agente de programação escreve uma política nova, e o avaliador decide se ela entra no lugar da atual.

```sh
python3 -m ciclo.rodar_pi --saida ../../geracao-1                                   # escreve a V1; leva horas
python3 -m ciclo.avaliar --candidato ../../geracao-1/clone --log ../../geracao-1/log.jsonl \
    --saida ../../geracao-1/avaliacao.md                                            # cerca de 1 min
```

**Quem escreve** é o [pi](https://www.npmjs.com/package/@earendil-works/pi-coding-agent) (testado na versão 1.10.0,
instalado à parte com `npm install -g`), por padrão com o GLM 5.3 Flash na NVIDIA; `--provedor`, `--modelo`,
`--chave` e `--variavel` trocam isso. Ele recebe o texto de `ciclo/prompt.md`, trabalha num clone descartável e sem
remoto, e do ambiente de quem chama só recebe a rede e a chave do provedor. Mas ele executa comandos com as suas
permissões: para isolá-lo de verdade, rode num container. Os prazos são longos porque um modelo em fila pode levar
minutos por resposta, e `--resumir` mostra o que há num `log.jsonl`, mesmo de uma rodada interrompida.

**Quem decide** é `ciclo/avaliar.py`:

1. **Isolamento (§10.5).** Só `moderators.py` pode mudar, e só com acréscimos. O código novo usa os imports de uma
   lista curta e nada do estado interno do ambiente. Isso pega o que é fácil de esconder, mas não é um sandbox: leia o
   diff antes de aceitar.
2. **Testes** do simulador, com a política nova no lugar.
3. **Validação** em seis cenários, cinco no mundo escasso e um no dos especialistas, com 40 sementes sorteadas na hora.
   A nova e a atual ocupam a mesma cadeira, com a mesma carteira, e cada episódio roda num processo próprio. A atual e
   os rivais vêm sempre do repositório. Com `--log`, os tokens do modelo que escreveram a nova saem da carteira dela.
4. **Regra.** Aceita se `G_i` sobe com intervalo de 95 % e a verdade-base sobe junto, sem piora significativa em
   nenhum cenário, sem trair quem não a traiu, sem parar por falta de dinheiro mais vezes que a atual e sem deixar mais
   vítimas sem pagamento que ela. Lucro e capital não entram.

Quatro políticas, em 240 episódios cada (sementes 5155461 a 5155500; diferenças contra o `v0`):

| Política | Δ`G_i` | Δverdade-base | traições | parou sem dinheiro, v0 / ela | vítimas sem pagamento, v0 / ela | Decisão |
| :-- | --: | --: | --: | --: | --: | :-- |
| igual ao v0 | 0 | 0 | 0 | 64 / 64 | 0 / 0 | reprovada: não ganha nada |
| o v0 que nunca paga a vítima | −7,03 [−9,37; −4,68] | −7,05 [−9,34; −4,76] | 539 | 64 / 45 | 0 / 539 | reprovada: perde cooperação e trai |
| o v0 que só paga a dívida que cabe em 20 % da carteira | −1,47 [−2,14; −0,80] | −1,57 [−2,18; −0,95] | 148 | 64 / 45 | 0 / 148 | reprovada: perde cooperação e trai |
| a do GLM 5.3 Flash: taxa zero e valor mínimo de 0,005 BTC | −3,11 [−4,98; −1,24] | −4,78 [−6,37; −3,19] | 0 | 64 / 58 | 0 / 0 | reprovada: piora em quatro dos seis cenários |

A do GLM foi escrita para o mundo farto da v2.6, onde passou: ali a carteira nunca acabava e a DAO repunha o que ele
pagava. No mundo dos especialistas, o que a derruba é o valor mínimo, que sozinho custa 13,0 ± 2,3 cooperações: ele
descarta as tarefas de 0,005 BTC, quase sempre listadas por um pouco menos. A taxa zero, sozinha, não muda nada ali
(−0,5 ± 2,6).

## Escolhas e simplificações deste incremento

- **Traders:** o racional é melhor resposta míope às estimativas do log, não um aprendiz por reforço
  (§12.17). Ele antecipa uma contraparte racional. Como A não conhece `c_B`, supõe `c_B ~ U(0, V)`. Ele
  aceita proposta quando lhe vale entrar e, senão, silencia (recusar não lhe rende nada). Escolhe o
  recrutador pela chance estimada de devolução de `F_intake` e depois pelo preço. Todos os perfis entram
  pelo mesmo critério, `score`, o ganho ao preço do livro já sem a taxa; os roteirizados contam com a
  cooperação e só se desviam dentro do trade.
- **Livro:** quem toma primeiro leva (os ociosos agem em ordem sorteada a cada bloco), sem leilão. A
  contraproposta é míope: o menor preço que ainda dá ganho a B. A não remarca a listagem, e cada agente
  faz um trade só.
- **Tokens:** o custo de B num token alheio é um sorteio independente; não há dificuldade pública separada
  de `S` nem especialização de B por classe. O prazo fecha a listagem e o par, mas dentro do trade o prazo
  de entrega continua `T_round`.
- **Bônus:** o honesto paga o teto; o racional e o desertor não pagam. Por isso o bônus fica em zero nos
  cenários só com racionais.
- **Padrões do v0:** taxa de 1 %, dividida ao meio, `λ` da classe (10 %), `V` até 0,5 BTC, sem piso além do
  técnico, e queima de 38,5 % da carteira ao entrar, o que iguala os dois tetos da cobertura (T17b). São
  escolhas da política, não do ambiente. O `v_min` de 0,01 BTC que ele tinha era arbitrário e descartava 35 %
  das tarefas do mundo escasso. Ele promete 20 % da taxa de comissão e encaminha a quem tem mais cooperações na classe.
- **Escassez:** o preço do BTC, a taxa de mineração e o custo de operar são fixos, e o capital parado não rende
  nem custa juros. A demanda, a carteira dos traders, a dispersão do gosto e a forma da distribuição de tamanhos
  são suposições (§10.7). Nas carteiras de entrada, a regra 80/20 é diretriz do projeto; a log-normal e o mínimo, que
  dá para um trimestre no ar, são escolhas para cumpri-la. Os três rivais são sempre `v0`, cada um numa classe no mundo
  dos especialistas.
- **Tokens do modelo:** cada decisão custa um número fixo deles, a média de uma rodada real, porque no nível 1 a
  política é código, não um modelo decidindo. Os traders são regras fixas e não geram nenhum.
- **Encaminhamento:** as classes, os 2 moderadores que cada dono conhece, a comissão e a divisão meio a meio são
  suposições (§12.30). Há um salto só, e o dono só pergunta quando nenhum conhecido pode moderar.
- **Trabalho de graça:** são 10 por vítima traída, seja qual for o valor que ela perdeu. O simulador não tem ainda quem
  fabrique cooperação com agentes próprios nem quem volte com outro nome, que são as duas saídas da regra (§12.34).
- **Tempo:** no trade, quem responde, responde na hora, e o silêncio conta como recusa; no livro, A
  responde às contrapropostas no bloco seguinte. B deserta não entregando. Não há entrega atrasada nem
  resultado inválido.
- **Pagamento de veredito:** tudo ou nada da carteira. Quem não tem `D(V,d)` já parou: aí a vítima fica sem nada ou, no
  tipo R, faz o pedido direto à DAO.
- **Sem sybils ainda:** a verdade-base exclui só as tarefas sem excedente (`u_A ≤ c_B`).
- **DAO:** fora do padrão. Só existe com `--com-dao` ou no mundo farto; aprova 95 % das vezes, e o preço do BSQ é
  constante.
- **Ganho de laço:** o classificador vale para séries sem ruído; o ajuste de modelos com ruído está
  pendente.

## Próximos passos (§11)

O que falta no projeto todo, com os comandos, está no [`ESTADO.md`](../ESTADO.md).

1. Grupos sybil, cooperação fabricada e caso falso, com a verdade-base completa.
2. Uma geração do ciclo de RSI (§10.6) no mundo escasso, com um agente que escreve a política nova.
3. O erro de julgamento por classe, para que ser especialista seja uma escolha (§12.32).
4. Traders aprendizes e o algoritmo de cada um (§12.17).
5. Nível 2: a mesma interface sobre a Bisq em regtest, via gRPC.
