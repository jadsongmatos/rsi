# Ambiente de RL, nível 1 (simulador)

Simulador da especificação v2.5 (`../especificacao-v2.5.md`, §10 e §11). Uma rodada é um trade da Bisq de
um valor `V` por uma tarefa, no formato do dilema do prisioneiro (T14), num relógio de turnos com `t_b`
turnos por bloco. O ganho de cada moderador é `G_i`, o número de cooperações `(C, C)` que ele modera
entre outros agentes. Só Python 3 da biblioteca padrão; nada de rede, nada de Bisq real (isso é o
nível 2).

## Rodar

```sh
cd rl-env
python3 -m unittest discover -s tests -t .       # 34 testes
python3 -m rlenv.run --populacao racional=0.5,provocador=0.5 --sementes 5
python3 -m rlenv.run --populacao racional=0.8,desertor=0.2 --moderadores v0,conciliador --sem-banda
```

Opções: `--blocos`, `--sementes`, `--populacao` (perfis e pesos), `--moderadores`,
`--tarefas-por-bloco`, `--sem-banda` (controle R3) e `--mercado-unico` (todos competem no mesmo mercado).
A mesma semente gera as mesmas tarefas e os mesmos traders para qualquer moderador, que é o que o §10.6
pede para comparar políticas.

## Módulos

| Módulo | O que faz | Spec |
| :-- | :-- | :-- |
| `params.py` | `comp(d)` da #411, `D(V,d)`, pote, banda de `λ`, cobertura `A_eff,i`, `w`, prazos; tudo em satoshis e pontos-base | §2, §8.3, §10.3 |
| `game.py` | Payoffs de R1–R5 e equilíbrios de Nash: o oráculo dos testes | §7.1, T14 |
| `signer.py` | Guarda de rede (`bcrt1`, `tb1`), Signer dos clientes e as 11 condições do Signer de `M_i` | §3, T6, T2e |
| `tasks.py` | Classe `τ` com validador barato: soma de subconjunto com solução plantada | §11.3 |
| `log.py` | Log público e estatísticas por moderador, de onde os traders estimam `σ` | §3, Estado 1 |
| `market.py` | Oferta, conta do moderador (`B_i`, `K_i`, `L_i,τ`, obrigações abertas) e seleção | §8, T10 |
| `traders.py` | Perfis roteirizados (honesto, desertor, provocador, recusa, mudo) e o racional | §10.1 |
| `moderators.py` | Proposers de linha de base: v0, negador, conciliador, mudo, seletivo | §8.4, §8.5 |
| `env.py` | Estados 2 a 5, DAO como oráculo, falência, `G_i`, J e a verdade-base | §4, §5, §7 |
| `loop_gain.py` | `a_n`, `r_n`, `g_abs`, `g_rel` e a taxonomia do §7.3 | §7.3 |
| `run.py` | Linha de comando das comparações | — |

O teste central (`tests/test_env.py`) simula cada caminho do trade e confere que o payoff de A e de B é
exatamente a célula da T14: R4 (mediação aceita), R5 (recusada, e `M_i` paga), R2 (recusada, e `M_i`
nega) e R3 (sem banda, mediação que divide o pote).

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

## Escolhas e simplificações deste incremento

- **Origem só direta:** ainda não há recrutamento (INTAKE, PROACTIVE, `F_intake`, `C_M`, bônus), então
  o crédito do recrutador (`n_rec/2`) existe na fórmula, mas não é exercitado.
- **Traders:** o racional é melhor resposta míope às estimativas do log, não um aprendiz por reforço
  (§12.17). Ele antecipa uma contraparte racional. Como A não conhece `c_B`, supõe `c_B ~ U(0, V)`.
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

1. Recrutamento (Estados 0A e 0B) e crédito do recrutador em `G_i`.
2. Grupos sybil, cooperação fabricada e caso falso, com a verdade-base completa.
3. Ciclo de RSI (§10.6): o Proposer `v_{n+1}` contra `v_n` nas mesmas sementes, com intervalo de
   confiança, verdade-base e cooperação marginal.
4. Traders aprendizes e o algoritmo de cada um (§12.17).
5. Nível 2: a mesma interface sobre a Bisq em regtest, via gRPC.
