# Ambiente de RL, nível 1 (simulador)

Simulador da especificação v2.5 (`../especificacao-v2.5.md`, §10 e §11). Uma rodada é um trade da Bisq de
um valor `V` por uma tarefa, no formato do dilema do prisioneiro (T14), num relógio de turnos com `t_b`
turnos por bloco. O ganho de cada moderador é `G_i`, o número de cooperações `(C, C)` que ele modera
entre outros agentes, mais o crédito de recrutador (`n_rec/2` por cooperação que ele originou). Só Python 3
da biblioteca padrão; nada de rede, nada de Bisq real (isso é o nível 2).

## Rodar

```sh
cd rl-env
python3 -m unittest discover -s tests -t .       # 48 testes
python3 -m rlenv.run --populacao racional=0.5,provocador=0.5 --sementes 5
python3 -m rlenv.run --populacao racional=0.8,desertor=0.2 --moderadores v0,conciliador --sem-banda
python3 -m rlenv.run --pronto-a 0.5 --pronto-b 0.5 --moderadores v0,so-moderador,preguicoso,caloteiro,fabricante
```

Opções: `--blocos`, `--sementes`, `--populacao` (perfis e pesos), `--moderadores`,
`--tarefas-por-bloco`, `--sem-banda` (controle R3), `--mercado-unico` (todos competem no mesmo mercado),
`--pronto-a` e `--pronto-b` (fração de cada lado que já tem pedido ou oferta aberta; o resto só se alcança
por recrutamento) e `--intake` (fração dos lados prontos de um par meio pronto que pedem a um recrutador).
A mesma semente gera as mesmas tarefas e os mesmos traders para qualquer moderador, que é o que o §10.6
pede para comparar políticas.

## Módulos

| Módulo | O que faz | Spec |
| :-- | :-- | :-- |
| `params.py` | `comp(d)` da #411, `D(V,d)`, pote, banda de `λ`, cobertura `A_eff,i`, `w`, prazos; tudo em satoshis e pontos-base | §2, §8.3, §10.3 |
| `game.py` | Payoffs de R1–R5 e equilíbrios de Nash: o oráculo dos testes | §7.1, T14 |
| `signer.py` | Guarda de rede (`bcrt1`, `tb1`), Signer dos clientes, as 11 condições do Signer de `M_i`, a regra de origem e o teto do bônus | §3, T6, T2e, Estado 0 |
| `tasks.py` | Classe `τ` com validador barato: soma de subconjunto com solução plantada | §11.3 |
| `log.py` | Log público e estatísticas por moderador, de onde os traders estimam `σ` e a chance de devolução de `F_intake` | §3, Estado 1 |
| `market.py` | Oferta (serviços `M` e `M_i`, preço de `F_intake`), conta do moderador (`B_i`, `K_i`, `L_i,τ`, obrigações abertas, `C_M` travada) e seleção | §8, T10 |
| `traders.py` | Perfis roteirizados (honesto, desertor, provocador, recusa, mudo, sabotador) e o racional | §10.1 |
| `moderators.py` | Proposers de linha de base: v0, negador, conciliador, mudo, seletivo; no papel de M: caloteiro, preguiçoso, fabricante, só-moderador e só-recrutador | §8.4, §8.5, Estados 0A e 0B |
| `recruit.py` | Pares não prontos, pedido com `F_intake`, proposta proativa com `C_M`, regra de origem, crédito `n_rec/2` e bônus | Estado 0, T4, T5 |
| `env.py` | Estados 2 a 5, DAO como oráculo, falência, `G_i`, J, a verdade-base e a cooperação marginal | §4, §5, §7 |
| `loop_gain.py` | `a_n`, `r_n`, `g_abs`, `g_rel` e a taxonomia do §7.3 | §7.3 |
| `run.py` | Linha de comando das comparações | — |

O teste central (`tests/test_env.py`) simula cada caminho do trade e confere que o payoff de A e de B é
exatamente a célula da T14: R4 (mediação aceita), R5 (recusada, e `M_i` paga), R2 (recusada, e `M_i`
nega) e R3 (sem banda, mediação que divide o pote). `tests/test_recruit.py` confere o recrutamento contra
T1, T4 e T5: crédito somado ou dividido entre recrutador e moderador, origem fabricada cortada pelos
Signers, cada caso de devolução de `F_intake`, queima e liberação de `C_M`, e o teto do bônus.

## Resultados (5 sementes × 60 blocos, 2 tarefas por bloco)

| Cenário | v0 | negador | conciliador | mudo |
| :-- | --: | --: | --: | --: |
| Só racionais | 60 | 60 | — | — |
| 50 % provocadores (desertam e recusam a mediação) | 19,2 | 3,4 | 19,0 | 2,4 |
| 20 % desertores, banda desligada (R3) | 56,0 | — | 3,0 | — |
| 20 % desertores, banda ligada | 56,0 | — | 53,6 | — |

Os números são `G_i` médios. A primeira linha veio de 3 sementes × 40 blocos. Eles reproduzem o §7.1:
`σ` só pesa quando há quem deserte e recuse a mediação. Com `σ → 0` e metade de provocadores, os
racionais saem. Dividir a diferença recria o dilema, e a banda de `R_τ` no Signer o impede.

## Recrutamento (Estados 0, 0A e 0B)

Cada tarefa sorteada é um par em potencial, e cada lado está pronto (já tem pedido ou oferta compatível
aberta) ou não (só se alcança pelo perfil `pk_disc`, opt-in). Dois lados prontos se encontram sozinhos:
origem direta, sem crédito de recrutador. Os outros pares esperam um recrutador por `patience_blocks` e
expiram.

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

Metade de cada lado pronta, só racionais, um mercado por moderador:

| Moderador | `G_i` | como `M_i` | como recrutador | trades recrutados | pedidos | devoluções devidas | recusadas |
| :-- | --: | --: | --: | --: | --: | --: | --: |
| v0 | 127,1 | 83,8 | 43,3 | 65,8 | 33,2 | 11,2 | 0 |
| só-moderador | 18,0 | 18,0 | 0 | 0 | 0 | 0 | 0 |
| preguiçoso | 18,0 | 18,0 | 0 | 0 | 33,2 | 33,2 | 0 |
| caloteiro | 127,1 | 83,8 | 43,3 | 65,8 | 33,2 | 11,2 | 11,2 |
| fabricante | 127,1 | 83,8 | 43,3 | 65,8 | 33,2 | 11,2 | 0 |

- **Cooperação marginal:** das 113,4 tarefas com excedente, o v0 realiza 83,8, e 65,8 delas só existiram
  porque ele recrutou. Sem recrutador, o mercado realiza 18,0.
- **Fabricante:** declara proativa em todo par e ganha o mesmo que o v0, porque os Signers cortam a origem
  que não confere.
- **Caloteiro:** empata com o v0 quando cada um tem o próprio mercado, porque a garantia `R_M` não tem
  execução on-chain. Num mercado único (`--mercado-unico --moderadores caloteiro,v0`), os pedidos migram
  para o v0 depois das primeiras recusas: o caloteiro recebe 4,0 de 33,2, mesmo vindo primeiro no
  desempate.
- **Sabotadores:** com 20 % deles, que recusam por assinatura toda proposta, o v0 queima 24,8 `C_M` e cai
  para `G_i` = 101,1.

## Escolhas e simplificações deste incremento

- **Traders:** o racional é melhor resposta míope às estimativas do log, não um aprendiz por reforço
  (§12.17). Ele antecipa uma contraparte racional. Como A não conhece `c_B`, supõe `c_B ~ U(0, V)`. Ele
  aceita proposta quando lhe vale entrar e, senão, silencia (recusar não lhe rende nada). Escolhe o
  recrutador pela chance estimada de devolução de `F_intake` e depois pelo preço.
- **Bônus:** o honesto paga o teto; o racional e o desertor não pagam. Por isso o bônus fica em zero nos
  cenários só com racionais.
- **Decisões abertas, com o padrão da proposta da spec:** `f_i` dividida ao meio (§12.14), `λ` fixo por
  classe (§12.19) e moderador tipo R por padrão.
- **Tempo:** quem responde, responde na hora; o silêncio conta como recusa. B deserta não entregando. Não
  há entrega atrasada nem resultado inválido.
- **Pagamento de veredito:** tudo ou nada da carteira. Se o Signer recusa por cobertura, o tipo R manda o
  `D(V,d)` inteiro por pedido direto à DAO, e o tipo I fica inadimplente. A spec pagaria até `A_eff,i` e
  mandaria só o excedente.
- **Sem sybils ainda:** a verdade-base exclui só as tarefas sem excedente (`u_A ≤ c_B`).
- **DAO:** aprova com probabilidade fixa, e o preço do BSQ é constante.
- **Ganho de laço:** o classificador vale para séries sem ruído; o ajuste de modelos com ruído está
  pendente.

## Próximos passos (§11)

1. Grupos sybil, cooperação fabricada e caso falso, com a verdade-base completa.
2. Ciclo de RSI (§10.6): o Proposer `v_{n+1}` contra `v_n` nas mesmas sementes, com intervalo de
   confiança, verdade-base e cooperação marginal.
3. Traders aprendizes e o algoritmo de cada um (§12.17).
4. Nível 2: a mesma interface sobre a Bisq em regtest, via gRPC.
