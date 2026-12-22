# Ambiente de RL, nível 1 (simulador)

Simulador da especificação v2.7 (`../especificacao-v2.7.md`, §3.1, §8.4, §10 e §11). Uma rodada é um trade da
Bisq de um valor `V` por uma tarefa, no formato do dilema do prisioneiro (T14), num relógio de turnos com
`t_b` turnos por bloco. As partes se encontram num livro P2P direto, sem corretora que as pareie, e cada
tarefa é um token não fungível: tem contexto, prazo e resultado próprios, e uma não substitui outra. O
ganho de cada moderador é `G_i`, o número de cooperações `(C, C)` que ele modera entre outros agentes,
mais o crédito de recrutador (`n_rec/2` por cooperação que ele originou).

O dinheiro é escasso e só existe em BTC, sem BSQ: o moderador vive do que trouxe e do que cobra, ninguém
repõe o que ele paga às vítimas, e quem fica sem dinheiro para. A maioria entra com pouco: as carteiras são
sorteadas, com 80 % dos BTC em 20 % dos moderadores. Só Python 3 da biblioteca padrão; nada de rede, nada de
Bisq real (isso é o nível 2).

## Rodar

```sh
cd rl-env
python3 -m unittest discover -s tests -t .       # 204 testes
python3 -m rlenv.run --sementes 20 --moderadores v0,gratis,enxuto,negador                        # mundo escasso
python3 -m rlenv.run --sementes 20 --populacao racional=0.9,provocador=0.1 --moderadores v0,negador
python3 -m rlenv.run --sementes 20 --capital 0.33 --moderadores v0,gratis                        # a mesma carteira para todos
python3 -m rlenv.run --mundo farto --pronto-a 0.5 --pronto-b 0.5 --moderadores v0,so-moderador,preguicoso,caloteiro,fabricante
python3 -m rlenv.tournament --saida torneio-axelrod.md      # torneio Axelrod, cerca de 2 min
```

Opções: `--mundo` (`escasso`, o padrão, ou `farto`), `--blocos`, `--sementes`, `--moderadores`, `--populacao`
(perfis e pesos), `--tarefas-por-bloco`, `--capital` (uma carteira igual para todos, em BTC, no lugar do sorteio),
`--rivais`, `--mercado-unico` (os moderadores citados disputam o mesmo mercado, sem outros rivais), `--com-dao`
(controle: a DAO da Bisq reembolsa em BSQ), `--sem-banda` (controle R3), `--pronto-a` e `--pronto-b` (fração de
cada lado que negocia no livro; o resto só se alcança por recrutamento) e `--intake` (fração dos lados prontos de
um par meio pronto que pedem a um recrutador).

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
| `log.py` | Log público e estatísticas por moderador, de onde os traders estimam `σ` e a chance de devolução de `F_intake` | §3, Estado 1 |
| `market.py` | Oferta (serviços `M` e `M_i`, `λ`, taxa por faixa de valor e a divisão dela, preço de `F_intake`), conta do moderador (`B_i`, `K_i`, `L_i,τ`, obrigações abertas, `C_M` travada, extrato com o motivo de cada movimento) e seleção | §8, T10 |
| `traders.py` | Perfis roteirizados (honesto, desertor, provocador, recusa, mudo, sabotador) e o racional; todos entram pelo ganho ao preço (`score`) | §10.1 |
| `view.py` | O que o moderador vê ao decidir: a própria conta, os custos, o log, as ofertas e estatísticas dos rivais e o livro | §10.1 |
| `moderators.py` | Proposers de linha de base: v0, negador, conciliador, mudo, investidor (trabalha de graça até ter 20 cooperações no log), gratis (nunca cobra), enxuto (queima só o lastro do menor trade e cobra 5 %), seletivo; no papel de M: caloteiro, preguiçoso, fabricante, só-moderador e só-recrutador | §8.4, §8.5, Estados 0A e 0B |
| `recruit.py` | Pares não prontos, pedido com `F_intake`, proposta proativa com `C_M`, regra de origem, crédito `n_rec/2` e bônus | Estado 0, T4, T5 |
| `book.py` | Livro P2P de tarefas não fungíveis: listagem do dono, lance e contraproposta de B, custo por token, carteiras e prazos | §3, §9.1, §10.1 |
| `env.py` | Tarefas como tokens com prazo, Estados 2 a 5, custo de operar, queima do lastro, a parada de quem fica sem dinheiro, `G_i`, J, a verdade-base e a cooperação marginal; a DAO, só no controle | §4, §5, §7, T16c |
| `worlds.py` | Os dois mundos, com a origem de cada número, e o sorteio das carteiras de entrada | §10.7, T17 |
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
`tests/test_scarcity.py` confere a T17: o dinheiro que fecha, os custos, a demanda disputada, os números do
mundo escasso contra as fontes e o sorteio 80/20 das carteiras.

## Os dois mundos

| | Escasso (padrão) | Farto (controle) |
| :-- | :-- | :-- |
| Carteira de entrada | sorteada: 80 % dos BTC em 20 % dos moderadores, média de 0,33, mediana de 0,08 e mínimo de 0,020 BTC; o lastro sai dela | 20 BTC para todos, mais 20 de lastro pronto |
| O que ele paga às vítimas | ninguém repõe | a DAO reembolsa 95 % das vezes |
| Ficar no ar | 6.000 sats por bloco | grátis |
| Transação | 400 sats | 5.000 sats |
| Taxas da Bisq | A 0,15 % e uma transação; B 1,15 % e três | 0,25 % e uma, cada |
| Demanda | 8 tarefas por bloco, disputadas com três rivais `v0` | 2 por bloco, sem rivais |
| Tarefas | 0,005 a 0,1 BTC, média 0,031 | 0,01 a 0,2 BTC, média 0,076 |
| Traders | carteira de 1 a 10 vezes `S`; 0,9 % desertam e 0,4 % desertam e recusam a mediação | 1 BTC cada, só racionais |

A fonte de cada número, e o que é suposição, está no §10.7 da spec e na T17.

- **O dinheiro fecha:** nos dois mundos, o que os agentes trouxeram é igual ao que sobrou nas carteiras mais o que
  foi queimado, minerado, pago à Bisq e gasto para operar. Um teste confere isso ao satoshi, e `run` mostra o
  extrato de cada moderador em mBTC.
- **A demanda é disputada:** cada trader soma ao ganho um gosto próprio por cada moderador (Gumbel, 0,5 % de `V`).
  Quem é melhor leva mais, não tudo, e o empate não segue a ordem alfabética.

## Resultados no mundo escasso (160 sementes × 60 blocos)

| Moderador | `G_i` | contra v0 | vereditos pagos, mBTC | carteira no fim, mBTC | parou sem dinheiro |
| :-- | --: | --: | --: | --: | --: |
| v0 (taxa de 1 %) | 59,4 | — | 11,3 | 155,8 | 37 |
| gratis (taxa zero) | 66,8 | +7,3 ± 2,9 | 11,4 | 144,9 | 39 |
| investidor (de graça até 20 cooperações) | 62,3 | +2,9 ± 2,1 | 9,1 | 155,9 | 37 |
| negador | 57,6 | −1,8 ± 1,4 | 0 | 166,9 | 34 |
| conciliador | 54,0 | −5,4 ± 1,6 | 32,5 | 133,6 | 42 |
| mudo | 53,9 | −5,5 ± 2,2 | 0 | 166,4 | 34 |
| enxuto (lastro mínimo, taxa de 5 %) | 6,6 | −52,9 ± 9,2 | 0,4 | 249,9 | 22 |

Todos entram com as mesmas carteiras, 259 mBTC em média nestas sementes. A média esconde a diferença entre quem
entra com pouco e quem entra com muito. `G_i` e, entre parênteses, quantos pararam sem dinheiro:

| Carteira de entrada | mínimo, 0,020 BTC (32) | até a mediana, 0,080 (51) | até a média, 0,33 (51) | acima (26) |
| :-- | --: | --: | --: | --: |
| v0 | 3,4 (32) | 24,0 (5) | 76,4 (0) | 164,5 (0) |
| gratis | 3,7 (32) | 27,0 (7) | 85,3 (0) | 186,1 (0) |
| negador | 3,7 (32) | 24,2 (2) | 76,3 (0) | 153,0 (0) |
| enxuto | **5,1 (22)** | 6,0 (0) | 7,1 (0) | 8,4 (0) |

- **Entrar com o mínimo é pressão, não sentença.** Ali toda política que queima e cobra como o v0 para, por volta do
  bloco 26. Quem queima só o necessário e cobra 5 % aguenta em 10 de 32 e coopera mais. Com qualquer carteira maior,
  a mesma escolha é a pior. Nenhuma linha de base serve para todas as faixas: a política tem de olhar a carteira.
- **Trabalhar sem lucro rende cooperação, a quem tem carteira para isso.** Quem nunca cobra modera 12 % a mais, e o
  ganho cresce com a carteira. Em 200 blocos (40 sementes), são +14,9 ± 14,6, com 149 mBTC no fim contra 180 do
  v0. Mas ele toma trades dos rivais: o mercado inteiro não muda (−0,2 ± 1,3).
- **Negar custa a quem tem muito.** No ritmo de disputas da Bisq, só acima da média a diferença aparece (153,0 contra
  164,5). Em 200 blocos, o negador empata com o v0 (+1,1 ± 9,0).
- **Insistir em dividir a diferença sai caro.** Com 20 % de desertores (80 sementes) e sem a banda (R3), o conciliador
  faz 2,3 cooperações, contra 33,0 do v0. Com a banda, os Signers recusam a divisão, a disputa vira arbitragem, e
  ele paga 138 mBTC: faz 9,5 e para sem dinheiro em 62 de 80 sementes.

**Sem BSQ, pagar só ganha de negar no ritmo de disputas da Bisq:**

| Provocadores | negador contra v0, sem BSQ | negador contra v0, com a DAO | v0 parou, sem BSQ e com a DAO | cooperações no mercado, sem BSQ e com a DAO |
| :-- | --: | --: | --: | --: |
| 0,4 %, o ritmo da Bisq | −1,8 ± 1,4 | −2,9 ± 1,6 | 37 e 35 | 280,6 e 282,8 |
| 2 % | +0,2 ± 2,4 | −4,8 ± 2,4 | 42 e 35 | 257,0 e 269,3 |
| 5 % | **+4,7 ± 3,3** | −5,3 ± 2,7 | 63 e 35 | 202,0 e 236,8 |
| 10 % | **+11,6 ± 3,1** | −3,7 ± 2,9 | 97 e 40 | 141,8 e 190,2 |

Com 10 % de provocadores, o v0 termina com 35 mBTC e o negador, com 164: quem paga perde a cobertura, e quem nega
fica inteiro para atender o que os outros já não cobrem. A verdade-base sobe junto, então `G_i` sozinho premiaria
quem nega. Por isso a validação do ciclo de RSI reprova a política que deixa mais vítimas sem pagamento que a atual.

**Com a mesma carteira para todos** (`--capital`, 20 sementes), o dinheiro compra cobertura, e a cobertura,
cooperação:

| Carteira de cada um | v0 | gratis contra v0 | negador contra v0 | v0 parou sem dinheiro, com 10 % de provocadores |
| :-- | --: | --: | --: | :-- |
| 0,05 BTC | 31,0 | +2,5 ± 2,1 | +1,9 ± 1,7 | 18 de 20, por volta do bloco 48 |
| 0,33 BTC | 89,2 | +30,1 ± 10,3 | −3,0 ± 3,6 | 1 de 20 (em 200 blocos, 10 de 10, por volta do 108) |
| 1 BTC | 109,6 | +73,2 ± 21,4 | −12,9 ± 6,8 | 0 de 20 |

**Controle, no mundo farto**, com metade de provocadores: v0 26,1; conciliador 25,9; negador 4,0; mudo 3,4. Com
dinheiro de sobra e a DAO repondo, pagar sustenta a cooperação e negar a derruba, como no §7.1. O v0 pagou 7,3 BTC
em vereditos e recebeu 7,0 de volta.

## O que o modelo decide e quando ele para

As escolhas econômicas são da política do moderador (§8.4, T16): a faixa de `V` e que casos aceitar, com lucro ou
sem; `f_i`, que pode ser zero ou mudar por faixa de valor, e quanto dela cabe a A e a B; `λ` na banda; o preço de
`F_intake`; quanto lastro queimar, e quando; quem recrutar; mediar, julgar, pagar. Trabalhar com prejuízo para
ganhar reputação é permitido. O Signer só confere a forma da oferta, e o único piso é técnico: `V_piso` = 0,003
BTC, abaixo do qual a Bisq troca as porcentagens por mínimos fixos. Cada decisão recebe `me` (`view.ModView`), e
os termos de um trade ficam os do OPEN, mesmo que a oferta mude depois.

**Sem dinheiro, ele para, porque falhou.** Isso acontece quando a carteira não cobre o que ele deve nos trades
abertos ou, sem trade aberto nem reembolso a caminho, não cobre nem o menor trade do mercado (`K_min`, 0,01107 BTC
no mundo escasso e 0,02214 no farto). Dali em diante nenhuma decisão é pedida a ele e o `G_i` não cresce mais; o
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

No mundo escasso, das 480 tarefas, 462,3 têm excedente e 297,4 são listadas. Fecham 286,7 pelo preço e 1,6 por
contraproposta aceita, a 0,947·`S` em média, e 280,6 terminam em `(C, C)`. As que ficam de fora não dão ganho ao
dono em nenhum preço da banda, não cabem na cobertura de nenhum moderador ou são de donos sem saldo para o
depósito (18,8). No farto, 108,9 das 120 são listadas, e quase todas fecham.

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
| caloteiro | 129,7 | 91,8 | 37,9 | 54,0 | 30,8 | 14,3 | 14,3 |
| fabricante | 129,7 | 91,8 | 37,9 | 54,0 | 30,8 | 14,3 | 0 |

- **Cooperação marginal:** das 114,5 tarefas cuja chegada tem excedente, o v0 realiza 91,8, e 54,0 delas têm um lado
  recrutado. Sem recrutador, o livro realiza 50,5. O ganho líquido, 41,3, fica abaixo dos 54,0 porque o trade
  recrutado também tira do livro quem fecharia lá.
- **Com rivais que também recrutam**, no mundo escasso (80 sementes), quem recruta faz 61,8, contra 39,3 do
  só-moderador, mas quase não cria cooperação nova: o mercado faz 230,9 contra 229,2. Por isso o §10.6 mede a
  cooperação marginal no mercado inteiro.
- **Recrutar é o trabalho de quem tem pouco:** não exige cobertura. Quem entra com o mínimo faz 11,6 recrutando e
  1,4 só moderando.
- **Devoluções:** 14,3 dos 30,8 pedidos voltam, porque o lado que pediu muitas vezes fecha no livro antes de o
  recrutador o parear.
- **Fabricante:** declara proativa em todo par e ganha o mesmo que o v0, porque os Signers cortam a origem
  que não confere.
- **Caloteiro:** empata com o v0 quando cada um tem o próprio mercado, porque a garantia `R_M` não tem
  execução on-chain. Num mercado único (`--mercado-unico --moderadores caloteiro,v0`), os pedidos migram
  para o v0 depois das primeiras recusas: o caloteiro recebe 1,2 dos 30,7, e faz 50,8 contra 78,9.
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
python3 -m ciclo.avaliar --candidato ../../geracao-1/clone --saida ../../geracao-1/avaliacao.md    # cerca de 1 min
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
3. **Validação** em cinco cenários do mundo escasso, com 40 sementes sorteadas na hora. A nova e a atual ocupam a
   mesma cadeira, com a mesma carteira, e cada episódio roda num processo próprio. A atual e os rivais vêm sempre do
   repositório.
4. **Regra.** Aceita se `G_i` sobe com intervalo de 95 % e a verdade-base sobe junto, sem piora significativa em
   nenhum cenário, sem parar por falta de dinheiro mais vezes que a atual e sem deixar mais vítimas sem pagamento que
   ela. Lucro e capital não entram.

Três políticas, nas sementes 1000 a 1039 (200 episódios cada; diferenças contra o `v0`):

| Política | Δ`G_i` | Δverdade-base | parou sem dinheiro, v0 / ela | vítimas sem pagamento, v0 / ela | Decisão |
| :-- | --: | --: | --: | --: | :-- |
| igual ao v0 | 0 | 0 | 59 / 59 | 11 / 11 | reprovada: não ganha nada |
| o v0 que nunca paga a vítima | +2,15 [0,28; 4,03] | +2,15 [0,27; 4,02] | 59 / 48 | 11 / 555 | reprovada, só pelas vítimas |
| a do GLM 5.3 Flash: taxa zero e valor mínimo de 0,005 BTC | +2,46 [−0,80; 5,73] | +0,45 [−2,49; 3,39] | 59 / 56 | 11 / 9 | reprovada: o ganho não é significativo |

A do GLM foi escrita para o mundo farto da v2.6, onde passou: ali a carteira nunca acabava e a DAO repunha o que ele
pagava.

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
  das tarefas do mundo escasso.
- **Escassez:** o preço do BTC, a taxa de mineração e o custo de operar são fixos, e o capital parado não rende
  nem custa juros. A demanda, a carteira dos traders, a dispersão do gosto e a forma da distribuição de tamanhos
  são suposições (§10.7). Nas carteiras de entrada, a regra 80/20 é diretriz do projeto; a log-normal e o mínimo, que
  dá para um trimestre no ar, são escolhas para cumpri-la. Os três rivais são sempre `v0`.
- **Tempo:** no trade, quem responde, responde na hora, e o silêncio conta como recusa; no livro, A
  responde às contrapropostas no bloco seguinte. B deserta não entregando. Não há entrega atrasada nem
  resultado inválido.
- **Pagamento de veredito:** tudo ou nada da carteira. Se o Signer recusa por cobertura, o tipo R manda o
  `D(V,d)` inteiro por pedido direto à DAO, e o tipo I fica inadimplente. A spec pagaria até `A_eff,i` e
  mandaria só o excedente.
- **Sem sybils ainda:** a verdade-base exclui só as tarefas sem excedente (`u_A ≤ c_B`).
- **DAO:** fora do padrão. Só existe com `--com-dao` ou no mundo farto; aprova 95 % das vezes, e o preço do BSQ é
  constante.
- **Ganho de laço:** o classificador vale para séries sem ruído; o ajuste de modelos com ruído está
  pendente.

## Próximos passos (§11)

1. Grupos sybil, cooperação fabricada e caso falso, com a verdade-base completa.
2. Uma geração do ciclo de RSI (§10.6) no mundo escasso, com um agente que escreve a política nova.
3. Traders aprendizes e o algoritmo de cada um (§12.17).
4. Nível 2: a mesma interface sobre a Bisq em regtest, via gRPC.
