# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 293 tests in 17.896s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `8fa1cec`, 60 blocos, sementes 637922603 a 637922642. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 104 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 81,8 | 66,9 | -14,85 [-26,17; -3,53] | -14,85 [-26,17; -3,53] | -8,22 [-14,65; -1,80] | 0 / 0 | 4 / 4 | 0 / 0 |
| 10 % de provocadores | 34,5 | 33,8 | -0,75 [-5,69; 4,19] | -0,75 [-5,69; 4,19] | 2,73 [-4,78; 10,23] | 0 / 0 | 17 / 9 | 0 / 0 |
| 20 % de desertores | 51,9 | 45,5 | -6,35 [-14,65; 1,95] | -6,35 [-14,65; 1,95] | -7,92 [-12,00; -3,85] | 0 / 0 | 4 / 4 | 0 / 0 |
| recrutamento (prontos 0,5) | 80,6 | 74,3 | -6,26 [-18,90; 6,37] | -10,97 [-22,27; 0,32] | -11,20 [-17,21; -5,19] | 0 / 0 | 4 / 4 | 0 / 0 |
| recrutamento com 20 % de sabotadores | 75,3 | 68,6 | -6,71 [-19,27; 5,84] | -10,43 [-21,97; 1,12] | -10,82 [-16,80; -4,85] | 0 / 0 | 7 / 7 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 89,6 | 71,0 | -18,61 [-26,39; -10,84] | -18,57 [-26,36; -10,79] | -17,52 [-23,92; -11,13] | 0 / 0 | 5 / 4 | 0 / 0 |
| **todos** | 68,9 | 60,0 | -8,92 [-12,91; -4,93] | -10,32 [-14,12; -6,52] | -8,83 [-11,36; -6,30] | 0 / 0 | 41 / 32 | 0 / 0 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: não há ganho de `G_i` com IC de 95 % acima de zero; a verdade-base dos trades dela não sobe; piora significativa em: padrão (ritmo de disputas da Bisq), especialistas (cada dono conhece 2 dos 4 moderadores).
