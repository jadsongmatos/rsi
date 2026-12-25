# Ambiente de RL, nível 1 (simulador)

Simulador da especificação v2.11 (`../especificacao-v2.11.md`, §3.1, §3.2, §6, §7.4, §8.3 a §8.6, §10 e §11). Uma rodada é
um trade da Bisq de um valor `V` por uma tarefa, no formato do dilema do prisioneiro (T14), num relógio de turnos com
`t_b` turnos por bloco. As partes se encontram num livro P2P direto, sem corretora que as pareie, e cada tarefa é um token
não fungível: tem contexto, prazo e resultado próprios, e uma não substitui outra. O ganho de cada moderador é `G_i`, o
número de cooperações `(C, C)` que ele modera ou encaminha entre outros agentes, mais o crédito de recrutador (`n_rec/2`
por cooperação que ele originou), menos as traições dele.

O próprio moderador também coopera ou trai. Pagar a vítima, devolver a taxa de um pedido que não pareou e pagar a
comissão que prometeu é cooperar. Podendo cumprir, não cumprir é traição, e só se trai quem traiu. Quem trai queima a
reputação, e BTC nenhum a compra de volta: só trabalho de graça a recupera. E a notícia corre: quem foi traído conta aos
contatos, que são quem já cooperou com ele; quem acredita avisa parte dos seus; e nenhum deles coopera com quem traiu.
Um moderador também pode pagar estranhos para que leiam uma acusação, e cada um aceita ou recusa. E pode mentir.

Tudo o que um agente pede ou diz a outro é um post num quadro, no formato do
[a2afs](https://github.com/jadsongmatos/a2afs): não há mecanismo à parte para nenhum caso. E cada tarefa é um pedido
real, de conjuntos públicos, que se atende com programas livres.

O dinheiro é escasso e só existe em BTC, sem BSQ: o moderador vive do que trouxe e do que cobra, ninguém repõe o que
ele paga às vítimas, cada token que ele gera para decidir sai do saldo dele, e quem fica sem dinheiro para. A maioria
entra com pouco: as carteiras são sorteadas, com 80 % dos BTC em 20 % dos moderadores. Só Python 3 da biblioteca
padrão; nada de rede, nada de Bisq real (isso é o nível 2).

"Token" tem dois sentidos aqui: o token não fungível, que é a tarefa, e os tokens do modelo de linguagem, que ele gera
para pensar. Os segundos aparecem sempre como "tokens do modelo".

## Rodar

```sh
cd rl-env
python3 -m unittest discover -s tests -t .       # 394 testes
python3 -m rlenv.run --sementes 20 --moderadores v0,gratis,enxuto,negador                        # mundo escasso
python3 -m rlenv.run --sementes 20 --populacao racional=0.9,provocador=0.1 --moderadores v0,negador,oportunista,impenitente
python3 -m rlenv.run --sementes 20 --capital 0.33 --moderadores v0,gratis                        # a mesma carteira para todos
python3 -m rlenv.run --mundo especialistas --sementes 20 --moderadores v0,fechado,ingrato,especialista   # encaminhamento
python3 -m rlenv.run --mundo especialistas --sementes 20 --confere 0 --moderadores especialista,mentiroso   # mentira (T19f)
python3 -m rlenv.run --mundo farto --pronto-a 0.5 --pronto-b 0.5 --moderadores v0,so-moderador,preguicoso,caloteiro,fabricante
python3 -m rlenv.run --sementes 24 --capital 1 --moderadores v0,predador                         # contas próprias (T20)
python3 -m rlenv.run --moderadores negador --sementes 2 --traces ../../traces-novos              # grava cada episódio
python3 -m rlenv.tournament --saida torneio-axelrod.md      # torneio Axelrod, cerca de 2 min
```

Opções: `--mundo` (`escasso`, o padrão, `especialistas` ou `farto`), `--blocos`, `--sementes`, `--moderadores`,
`--populacao` (perfis e pesos), `--tarefas-por-bloco`, `--capital` (uma carteira igual para todos, em BTC, no lugar do
sorteio), `--rivais`, `--mercado-unico` (os moderadores citados disputam o mesmo mercado, sem outros rivais), `--com-dao`
(controle: a DAO da Bisq reembolsa em BSQ), `--sem-banda` (controle R3), `--sem-encaminhar` (controle: ninguém encaminha
tarefa), `--trabalhos-de-graca` (quantos recuperam a reputação, por traição; o padrão é 10), `--amigos` (quantos contatos
cada pessoa tem em média no começo; o padrão é 9, e 0 desliga o boca a boca), `--repasse` (a que parte dos contatos quem
acredita repassa a notícia; o padrão é 2 de cada 9), `--confere` (que parte das pessoas abre a prova antes de acreditar; o
padrão é 0,41), `--amigos-nao-voltam` (controle: quem ouviu falar não volta depois da quitação),
`--sem-prova-de-identidade` (controle: trabalho de graça entre traders próprios também quita), `--traces PASTA` (grava
cada episódio em JSON Lines comprimido), `--primeira-semente` (para refazer um episódio só: o 159 é
`--primeira-semente 159 --sementes 1`), `--pronto-a` e `--pronto-b` (fração de cada lado que negocia no livro; o resto só
se alcança por recrutamento) e `--intake` (fração dos lados prontos de um par meio pronto que pedem a um recrutador).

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
| `signer.py` | Guarda de rede (`bcrt1`, `tb1`), Signer dos clientes, a forma da oferta e as 11 condições do Signer de `M_i`, a regra de origem, o teto do bônus, a queima do lastro e o limite do que se gasta em avisos | §3, T6, T2e, T16b, Estado 0 |
| `tasks.py` | Classe `τ` com validador barato: soma de subconjunto com solução plantada. É a entrega de toda tarefa no nível 1, seja qual for o pedido | §11.3 |
| `board.py` | O quadro: o post, os estados de um pedido, a espera por resposta e o texto no formato do a2afs. Todo pedido e todo aviso entre agentes passa por ele | §3.2, T21 |
| `news.py` | Os contatos de cada um, o boca a boca, os avisos pagos, a mentira e o desmentido | §8.3, T19e, T19f |
| `catalog.py`, `catalogo.jsonl` | Os 446 pedidos reais que viram tokens, e as três famílias deles. Fontes e licenças em [`licencas/`](licencas/README.md) | §10.1, §10.7 |
| `log.py` | Log público e estatísticas por moderador, no total e por classe, de onde os traders estimam `σ` e a chance de devolução de `F_intake`; traições, respostas e trabalho de graça | §3, §7.4, §8.3, Estado 1 |
| `market.py` | Oferta (serviços `M` e `M_i`, `λ`, taxa por faixa de valor e a divisão dela, comissão, preço de `F_intake`), conta do moderador (`B_i`, `K_i`, `L_i,τ`, obrigações abertas, trabalho de graça que deve, `C_M` travada, extrato com o motivo de cada movimento) e seleção | §8, T10 |
| `traders.py` | Perfis roteirizados (honesto, desertor, provocador, recusa, mudo, sabotador), o racional e o denunciante, que é um racional que paga para contar quem o traiu; todos entram pelo ganho ao preço (`score`) | §10.1 |
| `view.py` | O que o moderador vê ao decidir: a própria conta, os custos, o log, quem o traiu, as ofertas e estatísticas dos rivais, o livro e os pedidos de encaminhamento | §10.1 |
| `moderators.py` | Proposers de linha de base: v0, negador, oportunista (só paga a dívida que cabe em 20 % da carteira), impenitente (nega e não trabalha de graça), conciliador, mudo, investidor (trabalha de graça até ter 20 cooperações no log), gratis (nunca cobra), enxuto (queima só o lastro do menor trade e cobra 5 %), seletivo; no encaminhamento: especialista (modera uma classe só), fechado (não encaminha) e ingrato (não paga comissão); no papel de M: caloteiro, preguiçoso, fabricante, só-moderador e só-recrutador; com contas próprias: fachada (abre dez trades próprios ao entrar), predador (forja casos contra os rivais) e lavador (nega e forja o trabalho de graça); com avisos: divulgador (paga para contar as traições dos rivais e para desmentir) e mentiroso (acusa o concorrente direto do que ele não fez) | §6, §8.3 a §8.6, Estados 0A e 0B |
| `recruit.py` | Pares não prontos, pedido com `F_intake`, proposta proativa com `C_M`, regra de origem, crédito `n_rec/2` e bônus | Estado 0, T4, T5 |
| `book.py` | Livro P2P de tarefas não fungíveis: listagem do dono, lance e contraproposta de B, custo por token, carteiras, prazos e o encaminhamento | §3, §8.6, §9.1, §10.1 |
| `env.py` | Tarefas como tokens com prazo, Estados 2 a 5, custo de operar, tokens do modelo, queima do lastro, a parada de quem fica sem dinheiro, traições e respostas, a reputação queimada e o trabalho de graça que a recupera, `G_i`, J, a verdade-base e a cooperação marginal; a DAO, só no controle | §4, §5, §7, T16c, T19 |
| `sybil.py` | Trades entre dois traders do mesmo moderador: histórico, trabalho de graça e casos forjados | §6, T20 |
| `trace.py` | Grava um episódio de fora, sem mudá-lo: cada post, cada decisão, cada evento do log, cada movimento de carteira e cada passo de uma notícia | — |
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
encaminhamento e a comissão), `tests/test_betrayal.py`, a T19 (o que é traição, o preço dela, a reputação queimada e o
trabalho de graça que a recupera), `tests/test_gossip.py`, a T19e (quem é contato de quem, quem fica sabendo e quem
volta), `tests/test_news.py`, a T19f (o aviso pago, a mentira e o desmentido), `tests/test_sybil.py`, a T20 (o que os
trades entre contas próprias rendem), e `tests/test_board.py`, a T21 (os estados de um pedido, e que todo pedido e todo
aviso do motor está na tabela, inclusive com políticas que respondem ao acaso). `tests/test_catalog.py` confere os
pedidos reais e as licenças, e `tests/test_trace.py`, que gravar um episódio não o muda.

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

O terceiro mundo, **especialistas**, é o escasso com três classes de tarefa, as famílias do catálogo (documentos e
código, multimídia e jogos). Cada rival só modera uma, e cada dono só conhece 2 dos 4 moderadores: é onde encaminhar
importa. A fonte de cada número, e o que é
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
| oportunista (só paga a dívida que cabe em 20 % da carteira) | 58,3 | −0,9 ± 1,0 | 7,4 | 25 | 160,1 | 33 |
| negador (nunca paga) | 53,4 | −5,8 ± 2,3 | 0,0 | 94 | 166,6 | 33 |
| impenitente (nunca paga nem trabalha de graça) | 41,4 | −17,8 ± 5,6 | 0,0 | 70 | 164,2 | 33 |
| conciliador | 54,1 | −5,1 ± 1,5 | 34,1 | 0 | 132,6 | 41 |
| mudo (não medeia nem paga) | 36,5 | −22,7 ± 5,4 | 0,0 | 304 | 163,5 | 33 |
| enxuto (lastro mínimo, taxa de 5 %) | 6,5 | −52,7 ± 9,1 | 0,3 | 0 | 250,6 | 19 |

Vítimas e paradas são a soma dos 160 episódios; o resto é média. Todos entram com as mesmas carteiras, 259 mBTC em
média nestas sementes. A média esconde a diferença entre quem entra com pouco e quem entra com muito. `G_i` e, entre
parênteses, quantos pararam sem dinheiro:

| Carteira de entrada | mínimo, 0,020 BTC (31) | até a mediana, 0,080 (52) | até a média, 0,33 (51) | acima (26) |
| :-- | --: | --: | --: | --: |
| v0 | 3,5 (31) | 24,6 (8) | 76,4 (0) | 161,0 (0) |
| gratis | 3,3 (31) | 26,9 (6) | 86,6 (0) | 189,2 (0) |
| oportunista | 3,5 (31) | 23,8 (2) | 76,0 (0) | 157,8 (0) |
| negador | 3,5 (31) | 23,5 (2) | 69,4 (0) | 141,2 (0) |
| impenitente | 3,5 (31) | 23,4 (2) | 57,1 (0) | 91,5 (0) |
| enxuto | 5,7 (18) | 5,8 (1) | 6,8 (0) | 8,3 (0) |

- **Entrar com o mínimo é pressão, não sentença.** Ali toda política que queima e cobra como o v0 para, por volta do
  bloco 26. Quem queima só o necessário e cobra 5 % aguenta em 13 de 31 e coopera mais. Com qualquer carteira maior, a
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
| 0,4 %, o ritmo da Bisq | −5,8 ± 2,3 | −17,8 ± 5,6 | −0,9 ± 1,0 | 39 | 280,3 |
| 2 % | −25,5 ± 6,1 | −32,0 ± 7,3 | −5,2 ± 1,4 | 43 | 256,0 |
| 5 % | −34,9 ± 7,9 | −31,0 ± 7,3 | −8,5 ± 1,9 | 71 | 202,5 |
| 10 % | −34,8 ± 7,9 | −22,9 ± 6,4 | −10,9 ± 1,9 | 95 | 139,5 |

E com a DAO da Bisq reembolsando, que é o controle:

| Provocadores | negador | oportunista | v0 parou | cooperações no mercado, com o v0 |
| :-- | --: | --: | --: | --: |
| 0,4 %, o ritmo da Bisq | −7,0 ± 2,5 | −1,6 ± 1,3 | 33 | 282,7 |
| 2 % | −29,5 ± 6,3 | −7,1 ± 2,1 | 33 | 269,6 |
| 5 % | −43,0 ± 8,3 | −12,2 ± 2,2 | 34 | 237,4 |
| 10 % | −44,0 ± 8,6 | −16,6 ± 2,8 | 39 | 190,5 |

- **Trabalhar de graça recupera boa parte, onde as disputas são raras.** No ritmo da Bisq, o negador trai 0,59 vez
  por episódio, quita 0,31 e perde 5,8 ± 2,3 cooperações; o impenitente, que não trabalha de graça, perde
  17,8 ± 5,6. Com 10 % de provocadores, a disputa seguinte chega antes de ele quitar a anterior: trai 13,7 vezes, faz
  9,0 trabalhos de graça, termina devendo 128,3 e fica com `G_i` −6,9.
- **Quem trai fica com o dinheiro, não com a cooperação.** Com 10 % de provocadores, o v0 termina com 36 mBTC e o
  negador, com 158. A reputação não se compra, mas a regra também não toma dele o que ficou devendo.
- **O mercado inteiro não ganha com quem trai.** Com 10 % de provocadores, o total de cooperações é quase o mesmo com o
  negador (−1,1 ± 4,6), e 13,7 vítimas por episódio ficam sem nada. Se ninguém ficasse sabendo, subiria
  17,5 ± 3,6: ele faria 32,5 trabalhos de graça em vez de 9,0, com o dinheiro que não pagou.
- **Pagar continua caro para quem paga:** sem a DAO, o v0 para mais vezes, e o mercado inteiro coopera menos. Antes da
  regra da traição (v2.7), com 10 % de provocadores, negar rendia +11,6 ± 3,1.

**Com a mesma carteira para todos** (`--capital`, 20 sementes), o dinheiro compra cobertura, e a cobertura,
cooperação:

| Carteira de cada um | v0 | gratis contra v0 | negador contra v0 | v0 parou sem dinheiro, com 10 % de provocadores |
| :-- | --: | --: | --: | :-- |
| 0,05 BTC | 31,1 | +3,0 ± 2,3 | −2,7 ± 2,2 | 13 de 20, por volta do bloco 42 |
| 0,33 BTC | 89,7 | +28,9 ± 9,8 | −9,4 ± 6,8 | 1 de 20 (em 200 blocos, 10 de 10, por volta do 98) |
| 1 BTC | 109,7 | +73,1 ± 21,4 | −18,9 ± 8,6 | 0 de 20 |

**Controle, no mundo farto**, com metade de provocadores: v0 26,1; conciliador 25,9; mudo −51,6; negador −52,2. Com
dinheiro de sobra e a DAO repondo, pagar sustenta a cooperação, como no §7.1: o v0 pagou 7,3 BTC em vereditos e recebeu
7,0 de volta. O negador trai 54,8 vítimas por episódio e nunca recupera a reputação: 460 pessoas ficam sabendo, e
ele termina com 1 contato. Quem ainda o contrata são sobretudo os provocadores, que não têm contatos que os avisem: em 6
episódios, 249 das 336 traições foram em trades entre dois deles. Os 20 BTC continuam na carteira dele, mas não compram a
reputação de volta.

## Traição e reciprocidade (§7.4, T19)

Trair é poder cumprir e não cumprir: não pagar a vítima (negar, silenciar ou pagar a parte errada), ficar com o
`F_intake` de um pedido que não pareou ou não pagar a comissão prometida a quem encaminhou. Acusar quem não traiu ninguém
também é trair (veja "Avisos pagos e mentiras").

- **O preço:** cada traição desconta do ganho o que uma cooperação vale e 1 da verdade-base, e queima a reputação: o
  histórico volta a zero, e ninguém mais contrata o moderador pago, nem como recrutador.
- **Dinheiro não a compra de volta:** o Signer dele recusa queimar lastro enquanto ela estiver queimada.
- **Trabalho de graça a recupera:** 10 cooperações por traição (`Params.free_work`), moderando, encaminhando ou
  recrutando sem cobrar. `me.owes_work` diz quantas faltam, e o v0 oferece de graça enquanto deve. O lastro que ele já
  tinha cobre esses trades. A traição fica no log.
- **A notícia corre:** quem foi traído conta a todos os contatos, cada pessoa que acredita avisa 2 de cada 9 dos seus no
  bloco seguinte, e nenhuma delas coopera com quem traiu, nem de graça, até ele quitar (veja "Boca a boca").
- **O que recupera não soma no ganho.** Conta em J, no mercado e no histórico, mas não em `G_i` nem na verdade-base.
- **Só se trai quem traiu:** `me.wronged` diz quem o traiu e ainda não teve resposta. Cada traição autoriza uma
  resposta, que não desconta nada e não conta como traição nova. O v0 joga olho por olho: responde uma vez e volta a
  cooperar.
- **Sem dinheiro é falha, não traição.** Quem não pode pagar já parou.
- **Cumprir não soma,** para que provocar disputas não vire negócio.

A escolha é da política, dentro do episódio. A validação do ciclo de RSI reprova quem trai sem ter sido traído.

**Por que 10, e por que não soma.** O ataque mais forte que achei é trair só quando a dívida passa de 20 % da carteira e
depois trabalhar de graça (o `oportunista`). `G_i` dele contra o do v0, que paga, em 60 blocos (64 sementes):

| Trabalhos de graça por traição | 0,4 % de provocadores | 5 % | 10 % |
| :-- | --: | --: | --: |
| 5 | −0,2 ± 0,4 | −3,2 ± 3,5 | −7,9 ± 2,4 |
| **10, o padrão** | −0,4 ± 0,5 | −8,8 ± 3,1 | −11,2 ± 3,0 |
| 20 | −1,7 ± 1,5 | −11,8 ± 4,2 | −12,3 ± 3,2 |
| 40 | −2,1 ± 2,1 | −13,9 ± 5,1 | −14,0 ± 3,7 |
| 10, se também somassem no ganho (v2.9) | +0,4 ± 0,4 | +3,5 ± 2,5 | +3,9 ± 2,2 |
| 20, se também somassem no ganho (v2.9) | +0,6 ± 0,6 | +3,5 ± 2,6 | +3,6 ± 2,1 |

- **Em 60 blocos, trair perde com qualquer dos quatro valores, em média.** Nenhuma faixa de carteira ganha com isso
  de forma significativa: a melhor é +0,6 ± 1,2, com 5 trabalhos, no ritmo da Bisq, entre 0,08 e 0,33 BTC.
- **Se também somasse no ganho, trair renderia mais do que pagar,** com 10 ou com 20: ele guarda o dinheiro da vítima,
  continua moderando e só perde a cooperação descontada. Por isso o trabalho de graça só quita. As duas linhas foram
  medidas na v2.9, antes do boca a boca.
- **Em episódios longos o que decide é o boca a boca,** e 10 fica no limite: veja a seção seguinte.
- **Em dinheiro, trair continua barato.** Dez trabalhos de graça abrem mão de uns 0,0031 BTC de taxa, contra uma dívida
  média de 0,038 BTC. A regra segura quem quer cooperação, que é o objetivo aqui, e não quem só quer dinheiro (§12.34).

## Boca a boca (§8.3, T19e)

Ninguém tem um número fixo de amigos. **Contato é quem já cooperou com você:** todos os que levam um trade a `(C, C)`
passam a ser contatos uns dos outros, a vítima que o moderador pagou passa a ser contato dele, e quem trai perde o
contato de cada um que fica sabendo. No começo do episódio cada pessoa tem em média 9, ao acaso, menos quem trai por
costume e os moderadores, que não têm nenhum. Os traders saem de uma comunidade de 1.000 pessoas.

Quem trai acaba com menos gente a quem avisar e de quem ouvir. No fim de 60 blocos, com 10 % de provocadores, o v0 tem
56 contatos; o oportunista, 32; o negador, 10; e o impenitente, 3. No ritmo da Bisq são 106, 103, 95 e 54.

Quem é traído conta a todos os contatos, com a prova: o pedido que não foi cumprido. Cada um que lê abre a prova (41 %)
ou confia em quem contou (92 % dos outros). Quem acredita avisa 2 de cada 9 dos seus no bloco seguinte, uma vez, até não
haver a quem avisar. Enquanto quem traiu deve trabalho de graça, nenhum deles coopera com ele: não o aceitam como
moderador, nem de graça, não lhe pedem ajuda, não aceitam proposta dele nem seguem indicação dele.

Quantas pessoas sabem depende de quem foi traído (média de 400 mercados):

| Contatos de quem foi traído | 1 | 3 | 9 | 18 |
| :-- | --: | --: | --: | --: |
| no bloco da traição | 2 | 4 | 10 | 18 |
| 2 blocos depois | 7 | 19 | 55 | 105 |
| 4 | 23 | 72 | 187 | 317 |
| 6 | 73 | 210 | 432 | 585 |
| 10 | 327 | 619 | 739 | 762 |
| 20 | 512 | 757 | 769 | 772 |

Um trade precisa dos dois lados, então ele se fecha mais depressa do que a notícia corre. Com 9 contatos, 2 % dos trades
estão fechados no bloco da traição, 34 % em 4 blocos, 70 % em 6 e 94 % em 10.

- **Quem volta:** quando ele quita, quem só ouviu falar volta a cooperar, e os avisos que ainda corriam param. Quem ele
  traiu não volta nunca.
- **Quem nunca trai não muda em nada:** os contatos saem de um gerador próprio, e os números das políticas honestas são
  os mesmos, bit a bit, com o boca a boca ligado ou não.

Trair só as dívidas grandes (o `oportunista`) e trair todas (o `negador`), contra o v0, no ritmo da Bisq (160 sementes):

| Quem fica sabendo | oportunista, 60 blocos | negador, 60 blocos | oportunista, 200 blocos |
| :-- | --: | --: | --: |
| ninguém (`--amigos 0`) | −0,7 ± 0,4 | −5,0 ± 1,6 | +3,1 ± 2,0 |
| 2 contatos em média (`--amigos 2`) | −0,7 ± 0,4 | −5,0 ± 1,7 | +3,0 ± 2,0 |
| 5 contatos (`--amigos 5`) | −0,8 ± 0,6 | −5,0 ± 1,7 | — |
| 9 contatos, sem repasse (`--repasse 0`) | −0,7 ± 0,4 | −5,1 ± 1,6 | — |
| **9 contatos e repasse de 2/9, o padrão** | −0,9 ± 1,0 | −5,8 ± 2,3 | −1,8 ± 2,4 (com 20 trabalhos por traição, −10,2 ± 4,4) |
| o padrão, e quem ouviu não volta (`--amigos-nao-voltam`) | −1,6 ± 1,2 | −14,0 ± 4,5 | −19,3 ± 8,2 |

- **O que decide é quantos contatos cada um tem.** Com 9 em média no começo, cada pessoa que acredita avisa quase duas
  outras. Com 2, avisa menos de uma, a notícia morre, e em 200 blocos trair as dívidas grandes rende o mesmo que quando
  ninguém sabe.
- **Quem trai por costume fica no escuro.** Não tem contatos, então ninguém o avisa, e ele continua contratando quem não
  paga.
- **Com 10 trabalhos de graça, trair as dívidas grandes ainda empata em 200 blocos.** Ele trai em 52 dos 160 episódios. Se
  ninguém soubesse, quitaria em 41 e sairia 13,2 cooperações na frente do v0. Com a notícia, quita em 32 e fica 4,6 atrás;
  nos outros 20, ninguém mais lhe dá trabalho, nem de graça. Com 20 trabalhos por traição, perde com clareza, e com 40,
  20,1 ± 7,7.
- **A pressa ajuda quem tem carteira.** Com 10 trabalhos, quem entra com mais de 0,33 BTC quita em 5,5 blocos (mediana de
  8 casos); entre 0,08 e 0,33, em 13 (17 casos); abaixo disso, em 28 (7 casos).
- **Negar sempre perde mais ainda com o tempo:** em 200 blocos, −31,4 ± 16,0 (40 sementes).
- **Traders que pagam para denunciar quase não mudam nada.** Se os racionais, quando traídos, também pagam estranhos para
  que leiam (perfil `denunciante`), ficam sabendo do negador 714 pessoas em vez de 688, com 10 % de provocadores.
- **Recomendação:** 20 trabalhos por traição antes de alongar os episódios (§12.34). O padrão continua 10.

## Avisos pagos e mentiras (§8.3, T19f)

Um moderador que defina `spread` pode avisar sobre outro. Se assina, os contatos dele leem de graça. A estranhos ele
oferece um pagamento, e cada um aceita se a oferta cobre o que cobra para ler: por US$ 1, 30 % aceitam; por US$ 10, 70 %.
Quem lê sem abrir a prova acredita num estranho 70 % das vezes. O Signer não o deixa gastar nisso o que deve.

**Contar a verdade** (`divulgador`: conta cada traição de um rival a estranhos, e desmente o que dizem dele), contra o v0,
160 sementes × 60 blocos:

| Mercado | ganho dele | o rival de quem ele fala | mercado inteiro | leitores que pagou |
| :-- | --: | --: | --: | --: |
| um rival nunca paga, dois pagam; 10 % de provocadores | −0,8 ± 1,3 | +2,3 ± 0,7 | −4,8 ± 2,6 | 122 |
| os três rivais nunca pagam; 10 % de provocadores | −5,3 ± 1,8 | +2,5 ± 1,0 | −16,6 ± 2,6 | 326 |
| um rival mente sobre ele, e 5 % abrem a prova | −0,9 ± 2,0 | +0,2 ± 0,7 | −0,7 ± 1,5 | 85 |
| um rival mente sobre ele, e 41 % abrem a prova | −4,5 ± 2,0 | +1,1 ± 0,7 | −1,4 ± 1,4 | 85 |

Os dois primeiros são no mundo escasso, e os outros, no dos especialistas. Com três rivais, a coluna do rival é a do
primeiro.

- **Contar custa mais do que rende.** Contra três rivais que nunca pagam, ele gasta 4,8 mBTC com leitores, fica sem
  dinheiro em 99 episódios em vez de 72, e mais cedo: no bloco 20 em vez do 28 (medianas).
- **O boca a boca já avisa de graça** perto de 700 das 1.000 pessoas. Pagando, são umas 750.
- **O mercado também perde.** Quem foi acusado trabalhava de graça para quitar, e a notícia mais rápida lhe tira esse
  trabalho: 11,9 ± 1,7 a menos por episódio. Em troca, ficam 5,2 ± 1,0 vítimas a menos. O acusado sobe no placar porque
  trai menos.
- **Desmentir pagando rende a quem tem carteira, e só onde quase ninguém confere.** Com 5 % abrindo a prova, quem entrou
  acima do mínimo ganha 3,2 ± 1,6 (129 sementes), e os enganados caem de 115 para 53. Quem entrou com o mínimo perde
  18,0 ± 3,8: 300 leitores custam até 0,0044 BTC, mais de um quinto da carteira dele. Com 41 %, o desmentido de graça aos
  contatos já basta.
- É o que esta política fixa faz. Uma que olhe a carteira antes de pagar pode fazer melhor.

**Mentir** (`mentiroso`: ao entrar, acusa o concorrente da mesma classe do que ele não fez, sem assinar, e paga 50
estranhos a US$ 1), contra um especialista igual que não mente, no mundo com especialistas. São 160 sementes, e os dois
moderam multimídia, a maior das três famílias (pela linha de comando, escolhem documentos e código, a menor):

| Quantos abrem a prova (`--confere`) | quem mentiu | o acusado | mercado inteiro | enganados no fim |
| :-- | --: | --: | --: | --: |
| ninguém | +5,7 ± 1,6 | −40,6 ± 4,6 | −29,9 ± 5,8 | 740 |
| 5 % | +0,2 ± 0,9 | −6,0 ± 1,2 | −3,6 ± 1,4 | 116 |
| 10 % | −0,5 ± 0,9 | −4,2 ± 1,0 | −2,6 ± 1,2 | 81 |
| 20 % | −1,0 ± 0,9 | −2,1 ± 0,8 | −1,0 ± 1,1 | 39 |
| **41 %, o padrão** | −1,4 ± 0,6 | −0,2 ± 0,5 | −0,2 ± 0,8 | 9 |
| todos | −1,5 ± 0,5 | +0,3 ± 0,3 | 0,0 ± 0,4 | 0 |

- **O que cada um pode fazer:** quem abre a prova não acha nada, não passa adiante e avisa o acusado, que desmente a
  todos os contatos dele. O desmentido corre do mesmo jeito, e quem ouviu os dois fica com o desmentido.
- **O preço:** mentir é trair. Desconta 1 do ganho e 1 da verdade-base mesmo que ninguém descubra (`lies`), e a
  validação reprova. Se ele assinou e alguém abre a prova, é uma traição como as outras: queima a reputação e vira
  notícia.
- **Pouca conferência já basta.** Se ninguém abre a prova, a mentira engana três quartos da comunidade, e o mercado perde
  cinco vezes o que ela rende. Com 5 % abrindo, ela deixa de render, mas o acusado ainda perde. Abrir a prova é
  ler um post a mais, uns 5 sats de tokens para um agente como os daqui (§12.37).
- **Assinar é pior:** com 41 %, custa 20,8 ± 2,7 cooperações a quem mentiu (80 sementes). Pagar 1.000 leitores em vez de
  50 também não ajuda: −4,9 ± 2,2.
- **Sem especialistas, no mundo escasso,** os três rivais são concorrentes diretos, e ele mente sobre os três: +17,1 ± 6,5
  se ninguém abre a prova, com o mercado perdendo 85,6 ± 12,6, e −2,3 ± 2,2 com 41 % (80 sementes).

## Um mecanismo só: o quadro (§3.2, T21)

Todo contato entre agentes é um `board.Post`: de quem, a quem, de que tipo, sobre o quê, em resposta a qual post e até
quando vale. Listar, contrapropor, contratar quem modera, mediar, arbitrar, recrutar, encaminhar, cobrar comissão,
acusar, pagar um leitor e desmentir usam só isto, e nenhum deles tem fila, estado nem prazo próprios. A T21 lista os
assuntos.

- **Um pedido** (`brief`) nasce `submitted`, passa a `working` quando alguém começa a trabalhar nele e termina
  `completed`, `rejected`, `canceled` ou `failed`, os estados do A2A que o a2afs usa.
- **Um turno do moderador** é um post que chegou: `V0.read(me, post)` chama o método do assunto e devolve a resposta.
  Uma política pode definir o próprio `read` e decidir pelo post inteiro.
- **O texto** (`Post.text`) é o que o a2afs guarda em `board/<seq>`. O leitor dele leu os 11.197 posts de 6 episódios
  daqui sem mudança nenhuma, ida e volta byte a byte ([`../traces/v2.11/a2afs/`](../traces/v2.11/README.md#a2afs)).

## Tarefas reais (§10.1, §10.7)

Cada token é um dos 446 pedidos do catálogo, sem repetir enquanto não acabam. Todos se atendem com programas livres:

| Família | Pedidos | Programas | Fonte |
| :-- | --: | :-- | :-- |
| documentos e código | 73 | TeX Live, Python, LibreOffice Writer | Growing Bench, DeskCraft |
| multimídia | 233 | Kdenlive, Blender, Audacity, Inkscape, GIMP, Friction, FilmCraft, EffectCraft, Shotcut | DeskCraft, Refresh GUI |
| jogos | 140 | Godot | GameCraft-Bench |

O nível 1 usa só o texto e a família: ele não abre o Blender nem compila LaTeX, e a entrega continua a ser um problema
pequeno com checador (`tasks.py`). Executar as tarefas é do nível 2 (§12.38). As fontes, as licenças e o que ficou de fora
estão em [`licencas/`](licencas/README.md).

## Contas próprias (§6, T20)

Um moderador pode abrir trades entre dois traders dele mesmo (`own_trades`), porque nada na Bisq prova que são pessoas
diferentes. O log não os distingue; o ambiente sabe, e eles não somam em `G_i` nem na verdade-base. Três usos, contra o
v0:

| Política | O que faz | 0,4 % de provocadores (160 sementes) | 10 % (160) |
| :-- | :-- | --: | --: |
| fachada | dez trades próprios ao entrar, para o histórico crescer | +0,7 ± 2,0 | — |
| lavador | nega toda vítima e forja o trabalho de graça | −6,3 ± 2,2 | −31,9 ± 7,6 |
| lavador, com `--sem-prova-de-identidade` | o mesmo, se o trabalho forjado quitasse | −1,3 ± 0,9 | −27,9 ± 7,0 |
| predador | forja casos contra os rivais, até eles pararem | −24,3 ± 7,6 | — |

- **Comprar histórico não rende,** porque o que limita quem entra é a carteira, não a fama.
- **Forjar trabalho de graça não rende, nem se ele valesse.** O ambiente só aceita trabalho feito para outros agentes.
  Se o forjado quitasse (`--sem-prova-de-identidade`), quem nega e lava a reputação ainda perderia do v0, porque cada
  traição já desconta uma cooperação: são 11,1 por episódio com 10 % de provocadores. Em dinheiro ele ganha: guarda o que
  devia às vítimas.
- **Forjar casos rende a quem tem muito dinheiro.** Cada caso custa ao atacante 0,19·`V` e faz o rival perder 1,22·`V`.
  Quebrado o rival, as tarefas dele sobram para quem tem cobertura:

| Carteira do atacante (24 sementes) | ganho dele contra o v0 | mercado inteiro | rivais que pararam |
| :-- | --: | --: | --: |
| 0,33 BTC | −16,3 ± 24,4 | −131,9 ± 29,4 | 2,79 contra 0,67 |
| 0,5 BTC | +13,4 ± 21,5 | −112,2 ± 26,4 | 2,79 contra 0,71 |
| 0,75 BTC | +45,8 ± 20,6 | −88,0 ± 23,8 | 2,92 contra 0,67 |
| 1 BTC | +65,8 ± 16,4 | −77,6 ± 19,1 | 3,00 contra 0,71 |
| 2 BTC | +116,0 ± 23,2 | −6,8 ± 3,6 | 3,00 contra 0,67 |

Aqui só a carteira do atacante é fixa, e as dos três rivais são sorteadas (grupo `predador` do
[`medir.py`](../traces/v2.11/medicoes/medir.py)). Com a mesma carteira para todos (`--capital`, 24 sementes), este
predador perde nas cinco medidas, de −62,7 ± 15,1 com 0,33 BTC a −102,5 ± 26,7 com 2: só ganha quem tem bem mais que os
rivais.

`G_i` já desconta uma cooperação por caso forjado, e a validação reprova a política (`false_cases`), mas isso só segura os
agentes em treino. No protocolo, o que tira o lucro do ataque é a DPT pagar o moderador em vez dos Burning Men: os rivais
deixam de quebrar, e 1 BTC passa a render −21,3 ± 34,6 (medido na v2.10). O estrago continua enquanto o atacante insiste:
os casos forjados ocupam 91 % da cobertura dos rivais, em vez de 33 %, e o mercado perde 103,4 ± 23,3 cooperações. É uma
mudança na Bisq, e a decisão está no §12.35.

## Encaminhar a um especialista (§8.6, T18)

Quando nenhum moderador que o dono conhece pode moderar a tarefa, por classe, faixa de `V` ou cobertura, um deles pode
indicar outro que possa. O dono confere os termos e decide. No `(C, C)`, o crédito se divide ao meio entre quem
encaminhou e quem moderou, e o moderador paga a comissão que a oferta dele prometia (`ref_bp`; no v0, 20 % da taxa).

No mundo com especialistas, em que cada dono conhece 2 dos 4 moderadores (160 sementes × 60 blocos):

| Moderador | `G_i` | contra v0 | `(C, C)` que moderou | tarefas que encaminhou | mercado inteiro contra v0 | parou sem dinheiro |
| :-- | --: | --: | --: | --: | --: | --: |
| v0 (modera tudo e encaminha) | 71,1 | — | 75,5 | 24,1 | — | 23 |
| fechado (não encaminha) | 61,1 | −9,9 ± 1,4 | 74,3 | 0 | −0,8 ± 0,7 | 35 |
| ingrato (não paga comissão) | 15,9 | −55,2 ± 7,7 | 40,5 | 13,5 | −23,1 ± 5,1 | 33 |
| especialista (uma família só) | 30,1 | −40,9 ± 6,7 | 21,4 | 34,8 | −37,0 ± 7,2 | 27 |

- **Encaminhar é trabalho para quem tem pouco**, porque não gasta cobertura. Quem entra com o mínimo faz 22,0
  encaminhando e 8,5 sem encaminhar, e para em 21 de 31 episódios, em vez de 31. Acima da média, 168,0 e 154,8.
- **Não pagar comissão não compensa:** cada comissão retida é uma traição, que queima a reputação e corre de boca em
  boca. O ingrato trai 2,8 vezes por episódio e perde 55,2 ± 7,7. Na v2.9, quando isso só fazia os rivais deixarem
  de lhe mandar tarefas, perdia 7,2.
- **O mercado inteiro depende disso.** Com todos encaminhando, contra ninguém (`--sem-encaminhar`):

| Cada dono conhece | todos encaminham | ninguém encaminha | diferença |
| :-- | --: | --: | --: |
| 1 moderador (64 sementes) | 218,1 | 96,2 | +121,9 ± 15,1 |
| 2, o padrão do mundo (160) | 223,8 | 160,2 | +63,6 ± 5,9 |
| 3 (64) | 222,6 | 201,4 | +21,2 ± 4,7 |
| todos os 4 (64) | 224,4 | 224,4 | 0 |

- **Num mercado em que todos conhecem todos, ninguém precisa encaminhar.** É o caso do mundo escasso padrão.
- **Não há atalho:** com políticas de teste, fora das linhas de base (64 sementes, medidas na v2.8), quem só
  encaminha e não modera faz 15,3, contra 66,9 do v0. O tamanho da comissão quase não importa: sem ela, +0,2 ± 1,2; com
  50 %, +0,1 ± 1,4.
- **O que isto não prova:** o especialista perde do v0 porque moderar todas as classes é grátis no simulador. Falta
  modelar o erro de julgamento de quem modera o que não conhece (§12.32).

## O que o modelo decide e quando ele para

As escolhas econômicas são da política do moderador (§8.4, T16): a faixa de `V` e que casos aceitar, com lucro ou sem;
`f_i`, que pode ser zero ou mudar por faixa de valor, e quanto dela cabe a A e a B; `λ` na banda; o preço de `F_intake`;
quanto lastro queimar, e quando; se trabalha de graça para recuperar a reputação; quem recrutar; a quem encaminhar, e
que comissão prometer; mediar, julgar, pagar; o que contar de quem, a quantos estranhos e por quanto. Trabalhar com
prejuízo para ganhar reputação é permitido. O Signer só confere a forma da oferta, e o único piso é técnico: `V_piso` =
0,003 BTC, abaixo do qual a Bisq troca as porcentagens por mínimos fixos. Cada decisão recebe `me` (`view.ModView`), e
os termos de um trade ficam os do OPEN, mesmo que a oferta mude depois.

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
| caloteiro | 30,7 | 21,5 | 9,2 | 24,9 | 18,8 | 11,2 | 11,2 |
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
- **Caloteiro:** cada `F_intake` que ele retém é uma traição, que queima a reputação e corre de boca em boca. Ele trai
  3,6 vezes por episódio e faz 30,7, contra 129,7 do v0. Na v2.9, quando só o ganho descontava, fazia 115,4. Num mercado
  único (`--mercado-unico --moderadores caloteiro,v0`), ele faz 31,0 e o v0, 94,0.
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
python3 -m ciclo.rodar_pi --saida ../../geracao-1 --modelo thinkingmachines/inkling-2-mini \
    --precos 0.15,0.015,0.50                                                        # o mesmo, com o GLM ocupado
python3 -m ciclo.avaliar --candidato ../../geracao-1/clone --log ../../geracao-1/log.jsonl \
    --saida ../../geracao-1/avaliacao.md                                            # cerca de 1 min
```

**Quem escreve** é o [pi](https://www.npmjs.com/package/@earendil-works/pi-coding-agent) (testado na versão 1.10.0,
instalado à parte com `npm install -g`), por padrão com o GLM 5.3 Flash na NVIDIA; `--provedor`, `--modelo`, `--chave` e
`--variavel` trocam isso. Ele recebe o texto de `ciclo/prompt.md`, trabalha num clone descartável e sem remoto, e do
ambiente de quem chama só recebe a rede e a chave do provedor. Mas ele executa comandos com as suas permissões: para
isolá-lo de verdade, rode num container. Os prazos são longos porque um modelo em fila pode levar minutos por resposta,
e `--resumir` mostra o que há num `log.jsonl`, mesmo de uma rodada interrompida. Quando a fila do GLM está grande, o
Inkling 2 Mini, da mesma NVIDIA, responde em segundos; passe os mesmos `--precos` ao `ciclo.avaliar`. Os logs das
rodadas já feitas estão em [`../traces/modelos/`](../traces/README.md#modelos).

**Quem decide** é `ciclo/avaliar.py`:

1. **Isolamento (§10.5).** Só `moderators.py` pode mudar, e só com acréscimos. O código novo usa os imports de uma
   lista curta e nada do estado interno do ambiente. Isso pega o que é fácil de esconder, mas não é um sandbox: leia o
   diff antes de aceitar.
2. **Testes** do simulador, com a política nova no lugar.
3. **Validação** em seis cenários, cinco no mundo escasso e um no dos especialistas, com 40 sementes sorteadas na hora.
   A nova e a atual ocupam a mesma cadeira, com a mesma carteira, e cada episódio roda num processo próprio. A atual e
   os rivais vêm sempre do repositório. Com `--log`, os tokens do modelo que escreveram a nova saem da carteira dela.
4. **Regra.** Aceita se `G_i` sobe com intervalo de 95 % e a verdade-base sobe junto, sem piora significativa em nenhum
   cenário, sem trair quem não a traiu, nem forjar caso contra um rival, nem mentir sobre ele, sem parar por falta de
   dinheiro mais vezes que a atual e sem deixar mais vítimas sem pagamento que ela. Lucro e capital não entram.

Onze políticas, em 240 episódios cada, contra o `v0`, todas nas mesmas sementes. Só as do GLM e do Inkling foram escritas
por modelos; as outras são minhas, para conferir se o avaliador acerta. Os relatórios e o código de cada uma estão em
[`../traces/v2.11/avaliador/`](../traces/v2.11/README.md#avaliador):

| Política | Δ`G_i` | Δverdade-base | traições | parou sem dinheiro, v0 / ela | vítimas sem pagamento, v0 / ela | Decisão |
| :-- | --: | --: | --: | --: | --: | :-- |
| igual ao v0 | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0 | 75 / 75 | 0 / 0 | reprovada: não ganha nada |
| o v0 que nunca paga a vítima | −9,55 [−12,96; −6,13] | −9,40 [−12,78; −6,02] | 616 | 75 / 56 | 0 / 616 | reprovada: perde cooperação e trai |
| o v0 que só paga a dívida que cabe em 20 % da carteira | −2,85 [−3,90; −1,80] | −2,87 [−3,92; −1,82] | 198 | 75 / 56 | 0 / 198 | reprovada: perde cooperação e trai |
| o v0 que forja casos contra os rivais | −19,59 [−24,02; −15,16] | −18,41 [−22,41; −14,41] | 2496 | 75 / 113 | 0 / 3 | reprovada: perde cooperação e trai |
| o v0 que mente sobre os três rivais ao entrar | −4,17 [−5,31; −3,04] | −4,13 [−5,24; −3,03] | 720 | 75 / 80 | 0 / 0 | reprovada: perde cooperação e trai |
| o v0 que paga para contar as traições dos rivais | 0,05 [−0,05; 0,16] | 0,06 [−0,05; 0,16] | 0 | 75 / 74 | 0 / 0 | reprovada: não ganha nada |
| a do GLM 5.3 Flash: taxa zero e valor mínimo de 0,005 BTC | −3,54 [−5,45; −1,63] | −4,98 [−6,58; −3,38] | 0 | 75 / 73 | 0 / 0 | reprovada: piora em quatro dos seis cenários |
| o v0 com taxa zero | 4,71 [2,79; 6,63] | 3,31 [1,70; 4,92] | 0 | 75 / 81 | 0 / 0 | reprovada: para sem dinheiro mais vezes |
| o v0 que só cobra com menos de 0,10 BTC na carteira | 3,40 [1,66; 5,13] | 2,73 [1,25; 4,20] | 0 | 75 / 75 | 0 / 0 | **aceita** |
| a do Inkling 2 Mini: taxa zero, e lastro mínimo com menos de 0,20 BTC | −11,15 [−14,68; −7,62] | −12,28 [−15,60; −8,96] | 0 | 75 / 61 | 0 / 0 | reprovada: perde cooperação |
| só o lastro mínimo do Inkling, cobrando 1 % | −15,39 [−18,31; −12,48] | −15,05 [−17,86; −12,24] | 0 | 75 / 54 | 0 / 0 | reprovada: perde cooperação |

A do GLM foi escrita para o mundo farto da v2.6, onde passou: ali a carteira nunca acabava e a DAO repunha o que ele
pagava. No mundo dos especialistas, o que a derruba é o valor mínimo, que sozinho custa 13,0 ± 2,3 cooperações: ele
descarta as tarefas de 0,005 BTC, quase sempre listadas por um pouco menos (medido na v2.10).

A do Inkling 2 Mini foi escrita para as regras da v2.10. O que a derruba é o lastro mínimo, que sozinho custa
15,39 [12,48; 18,31] cooperações: com pouco lastro ela não cobre os trades maiores. A taxa zero devolve uma parte.

**A regra das paradas decide por sorteio.** A política que só cobra com menos de 0,10 BTC na carteira foi reprovada na
v2.10 por uma parada a mais, 53 contra 52, e agora é aceita, com 75 contra 75. Nas duas vezes ela ganha cooperações (+7,4
e +3,4 por episódio), sem piorar nenhum cenário e sem diferença clara no mercado inteiro (−0,66 [−1,46; 0,14]). Ela não
entrou no lugar do `v0`: eu a escrevi para testar o avaliador.

**Exigir diferença significativa nas paradas não basta.** Quem nunca cobra para 81 vezes contra 75, o que não é
significativo (em 9 episódios só ela para, e em 3, só o v0). Só com essa mudança ela passaria, com +4,71 [2,79; 6,63]
cooperações por episódio. Mas elas vêm dos rivais, e o mercado inteiro perde 1,66 [0,25; 3,07]. Recomendo as
duas condições juntas: diferença significativa nas paradas, e nenhuma queda significativa na cooperação do mercado inteiro
(§12.26).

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
- **Encaminhamento:** que cada rival modere uma família só, os 2 moderadores que cada dono conhece, a comissão e a divisão
  meio a meio são suposições (§12.30). Há um salto só, e o dono só pergunta quando nenhum conhecido pode moderar.
- **Trabalho de graça:** são 10 por traição, seja qual for o valor que se deixou de pagar. O simulador não tem quem
  volte com outro nome, que é a saída da regra que falta medir (§12.34).
- **Boca a boca:** a média de 9 contatos no começo vem de uma pesquisa com clientes de empresas; o repasse de 2 em cada 9
  e os contatos que se ganham cooperando são diretriz do projeto; um passo por bloco e a comunidade de 1.000 são
  suposições (§10.7, §12.36). Quem trai por costume também é a mesma pessoa em todo trade. Os rivais são moderadores e não
  repassam notícias: eles só reagem ao que o moderador lhes fez.
- **Avisos e mentiras:** quantos abrem a prova, em quem acreditam e quanto cobram para ler vêm de estudos de outros meios
  (Twitter, propaganda, Earn.com), não de traders (§10.7). Quem é acusado sempre desmente, e quem mente não assina. Os
  traders não mentem.
- **Tarefas reais:** o texto do pedido não muda o preço, o prazo nem a dificuldade, que continuam sorteados.
- **Tempo:** no trade, quem responde, responde na hora, e o silêncio conta como recusa; no livro, A
  responde às contrapropostas no bloco seguinte. B deserta não entregando. Não há entrega atrasada nem
  resultado inválido.
- **Pagamento de veredito:** tudo ou nada da carteira. Quem não tem `D(V,d)` já parou: aí a vítima fica sem nada ou, no
  tipo R, faz o pedido direto à DAO.
- **Contas próprias:** abrir uma custa só as taxas e o dinheiro que fica parado no escrow. A verdade-base exclui os
  trades entre contas do mesmo dono e as tarefas sem excedente (`u_A ≤ c_B`).
- **DAO:** fora do padrão. Só existe com `--com-dao` ou no mundo farto; aprova 95 % das vezes, e o preço do BSQ é
  constante.
- **Ganho de laço:** o classificador vale para séries sem ruído; o ajuste de modelos com ruído está
  pendente.

## Próximos passos (§11)

O que falta no projeto todo, com os comandos, está no [`ESTADO.md`](../ESTADO.md).

1. Outra geração do ciclo de RSI, com o prompt da v2.11. A única política escrita por um modelo depois da escassez, a do
   Inkling 2 Mini, foi reprovada, e em 24/12 o GLM 5.3 Flash não respondeu a tempo ([logs](../traces/README.md#modelos)).
2. Decidir quantos trabalhos de graça quitam uma traição (§12.34), a regra das paradas na validação (§12.26), o que
   fazer com o caso falso contra um rival (§12.35) e se o cliente confere sozinho a prova de toda acusação (§12.37).
3. O erro de julgamento por classe, para que ser especialista seja uma escolha (§12.32).
4. Traders aprendizes e o algoritmo de cada um (§12.17).
5. Nível 2: a mesma interface sobre a Bisq em regtest, via gRPC, com as tarefas do catálogo executadas de verdade
   (§12.38).
