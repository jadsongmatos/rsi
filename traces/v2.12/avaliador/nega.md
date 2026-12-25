# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 369 tests in 33.934s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `86e83bc`, 60 blocos, sementes 618033988 a 618034027. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 0 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 58,6 | 48,8 | -9,88 [-19,58; -0,17] | -9,88 [-19,58; -0,17] | -2,83 [-6,89; 1,24] | 0 / 22 | 11 / 10 | 0 / 22 |
| 10 % de provocadores | 26,4 | -5,7 | -32,10 [-48,33; -15,87] | -32,10 [-48,33; -15,87] | -8,10 [-17,25; 1,05] | 0 / 499 | 27 / 10 | 0 / 499 |
| 20 % de desertores | 36,3 | 36,3 | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0 / 0 | 10 / 10 | 0 / 0 |
| recrutamento (prontos 0,5) | 58,5 | 51,1 | -7,35 [-12,76; -1,94] | -6,22 [-11,15; -1,30] | -1,75 [-4,26; 0,76] | 0 / 22 | 9 / 9 | 0 / 22 |
| recrutamento com 20 % de sabotadores | 57,2 | 57,2 | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0 / 0 | 10 / 10 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 64,8 | 56,0 | -8,75 [-15,19; -2,31] | -8,78 [-15,21; -2,34] | -2,08 [-5,65; 1,50] | 0 / 31 | 8 / 7 | 0 / 31 |
| **todos** | 50,3 | 40,6 | -9,68 [-13,27; -6,09] | -9,50 [-13,07; -5,93] | -2,46 [-4,24; -0,68] | 0 / 574 | 75 / 56 | 0 / 574 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: não há ganho de `G_i` com IC de 95 % acima de zero; a verdade-base dos trades dela não sobe; piora significativa em: padrão (ritmo de disputas da Bisq), 10 % de provocadores, recrutamento (prontos 0,5), especialistas (cada dono conhece 2 dos 4 moderadores); traiu quem não a tinha traído (574 vezes); deixa mais vítimas sem pagamento que a atual (574 contra 0).
