# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 369 tests in 32.619s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `86e83bc`, 60 blocos, sementes 618033988 a 618034027. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 0 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 58,6 | 51,7 | -6,97 [-12,03; -1,92] | -6,97 [-12,03; -1,92] | -4,25 [-7,54; -0,96] | 0 / 0 | 11 / 10 | 0 / 0 |
| 10 % de provocadores | 26,4 | 20,7 | -5,67 [-9,37; -1,98] | -5,67 [-9,37; -1,98] | -3,35 [-9,23; 2,53] | 0 / 0 | 27 / 22 | 0 / 0 |
| 20 % de desertores | 36,3 | 30,2 | -6,05 [-9,14; -2,96] | -6,05 [-9,14; -2,96] | -0,30 [-2,76; 2,16] | 0 / 0 | 10 / 10 | 0 / 0 |
| recrutamento (prontos 0,5) | 58,5 | 65,6 | 7,09 [0,84; 13,34] | 1,43 [-2,96; 5,81] | -0,42 [-2,67; 1,82] | 0 / 0 | 9 / 10 | 0 / 0 |
| recrutamento com 20 % de sabotadores | 57,2 | 60,0 | 2,88 [-1,68; 7,43] | -0,07 [-3,55; 3,40] | -1,70 [-3,66; 0,26] | 0 / 0 | 10 / 11 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 64,8 | 52,2 | -12,56 [-15,12; -10,01] | -12,59 [-15,12; -10,05] | -6,95 [-10,09; -3,81] | 0 / 0 | 8 / 10 | 0 / 0 |
| **todos** | 50,3 | 46,7 | -3,55 [-5,46; -1,64] | -4,99 [-6,59; -3,39] | -2,83 [-4,20; -1,46] | 0 / 0 | 75 / 73 | 0 / 0 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: não há ganho de `G_i` com IC de 95 % acima de zero; a verdade-base dos trades dela não sobe; piora significativa em: padrão (ritmo de disputas da Bisq), 10 % de provocadores, 20 % de desertores, especialistas (cada dono conhece 2 dos 4 moderadores).
