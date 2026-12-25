# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 369 tests in 31.837s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `86e83bc`, 60 blocos, sementes 618033988 a 618034027. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 0 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 58,6 | 61,8 | 3,10 [-1,04; 7,24] | 3,10 [-1,04; 7,24] | -2,85 [-6,53; 0,83] | 0 / 0 | 11 / 11 | 0 / 0 |
| 10 % de provocadores | 26,4 | 26,2 | -0,17 [-4,36; 4,01] | -0,17 [-4,36; 4,01] | -4,50 [-10,81; 1,81] | 0 / 0 | 27 / 29 | 0 / 0 |
| 20 % de desertores | 36,3 | 39,2 | 2,88 [-0,42; 6,17] | 2,85 [-0,44; 6,14] | 1,65 [-0,49; 3,79] | 0 / 0 | 10 / 10 | 0 / 0 |
| recrutamento (prontos 0,5) | 58,5 | 71,5 | 13,03 [6,30; 19,75] | 7,60 [2,67; 12,53] | -2,67 [-5,73; 0,38] | 0 / 0 | 9 / 10 | 0 / 0 |
| recrutamento com 20 % de sabotadores | 57,2 | 67,6 | 10,41 [4,98; 15,84] | 7,50 [3,31; 11,69] | -0,45 [-2,31; 1,41] | 0 / 0 | 10 / 12 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 64,8 | 63,8 | -0,95 [-3,45; 1,55] | -1,00 [-3,50; 1,50] | -1,15 [-3,32; 1,02] | 0 / 0 | 8 / 9 | 0 / 0 |
| **todos** | 50,3 | 55,0 | 4,71 [2,80; 6,63] | 3,31 [1,71; 4,92] | -1,66 [-3,07; -0,25] | 0 / 0 | 75 / 81 | 0 / 0 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: fica sem dinheiro mais vezes que a atual (81 contra 75).
