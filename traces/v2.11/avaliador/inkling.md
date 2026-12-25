# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 359 tests in 19.881s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `8d19099`, 60 blocos, sementes 618033988 a 618034027. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 0 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 58,6 | 40,9 | -17,73 [-27,65; -7,80] | -17,73 [-27,65; -7,80] | -14,05 [-20,75; -7,35] | 0 / 0 | 11 / 9 | 0 / 0 |
| 10 % de provocadores | 26,4 | 23,5 | -2,90 [-7,31; 1,51] | -2,90 [-7,31; 1,51] | -10,90 [-17,96; -3,84] | 0 / 0 | 27 / 16 | 0 / 0 |
| 20 % de desertores | 36,3 | 28,5 | -7,78 [-13,96; -1,59] | -7,80 [-13,97; -1,63] | -6,40 [-10,81; -1,99] | 0 / 0 | 10 / 9 | 0 / 0 |
| recrutamento (prontos 0,5) | 58,5 | 48,1 | -10,36 [-21,97; 1,24] | -14,88 [-24,92; -4,83] | -11,85 [-17,94; -5,76] | 0 / 0 | 9 / 9 | 0 / 0 |
| recrutamento com 20 % de sabotadores | 57,2 | 44,4 | -12,76 [-24,20; -1,32] | -15,03 [-25,37; -4,68] | -11,10 [-17,34; -4,86] | 0 / 0 | 10 / 10 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 64,8 | 49,4 | -15,39 [-22,42; -8,35] | -15,36 [-22,40; -8,32] | -16,38 [-23,27; -9,48] | 0 / 0 | 8 / 8 | 0 / 0 |
| **todos** | 50,3 | 39,1 | -11,15 [-14,68; -7,62] | -12,28 [-15,60; -8,96] | -11,78 [-14,28; -9,28] | 0 / 0 | 75 / 61 | 0 / 0 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: não há ganho de `G_i` com IC de 95 % acima de zero; a verdade-base dos trades dela não sobe; piora significativa em: padrão (ritmo de disputas da Bisq), 20 % de desertores, recrutamento (prontos 0,5), recrutamento com 20 % de sabotadores, especialistas (cada dono conhece 2 dos 4 moderadores).
