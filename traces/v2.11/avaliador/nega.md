# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 359 tests in 20.708s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `8d19099`, 60 blocos, sementes 618033988 a 618034027. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 0 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 58,6 | 52,8 | -5,83 [-10,13; -1,52] | -5,83 [-10,13; -1,52] | 0,60 [-0,21; 1,41] | 0 / 21 | 11 / 10 | 0 / 21 |
| 10 % de provocadores | 26,4 | -7,5 | -33,83 [-50,22; -17,43] | -33,83 [-50,22; -17,43] | -5,85 [-14,33; 2,63] | 0 / 540 | 27 / 10 | 0 / 540 |
| 20 % de desertores | 36,3 | 36,3 | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0 / 0 | 10 / 10 | 0 / 0 |
| recrutamento (prontos 0,5) | 58,5 | 48,3 | -10,18 [-17,91; -2,44] | -9,28 [-16,33; -2,22] | -2,48 [-6,34; 1,39] | 0 / 25 | 9 / 9 | 0 / 25 |
| recrutamento com 20 % de sabotadores | 57,2 | 57,2 | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0 / 0 | 10 / 10 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 64,8 | 57,3 | -7,45 [-12,48; -2,42] | -7,47 [-12,50; -2,45] | 0,82 [-0,48; 2,13] | 0 / 30 | 8 / 7 | 0 / 30 |
| **todos** | 50,3 | 40,7 | -9,55 [-12,96; -6,13] | -9,40 [-12,78; -6,02] | -1,15 [-2,69; 0,39] | 0 / 616 | 75 / 56 | 0 / 616 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: não há ganho de `G_i` com IC de 95 % acima de zero; a verdade-base dos trades dela não sobe; piora significativa em: padrão (ritmo de disputas da Bisq), 10 % de provocadores, recrutamento (prontos 0,5), especialistas (cada dono conhece 2 dos 4 moderadores); traiu quem não a tinha traído (616 vezes); deixa mais vítimas sem pagamento que a atual (616 contra 0).
