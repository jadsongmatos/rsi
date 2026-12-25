# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 369 tests in 29.425s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `86e83bc`, 60 blocos, sementes 618033988 a 618034027. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 0 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 58,6 | 58,5 | -0,12 [-0,38; 0,13] | -0,12 [-0,38; 0,13] | 0,40 [-0,37; 1,17] | 0 / 3 | 11 / 10 | 0 / 3 |
| 10 % de provocadores | 26,4 | 16,3 | -10,07 [-13,51; -6,64] | -10,07 [-13,51; -6,64] | -0,50 [-4,66; 3,66] | 0 / 164 | 27 / 10 | 0 / 164 |
| 20 % de desertores | 36,3 | 36,3 | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0 / 0 | 10 / 10 | 0 / 0 |
| recrutamento (prontos 0,5) | 58,5 | 58,6 | 0,09 [-0,33; 0,51] | 0,07 [-0,33; 0,48] | 0,70 [-0,34; 1,74] | 0 / 4 | 9 / 9 | 0 / 4 |
| recrutamento com 20 % de sabotadores | 57,2 | 57,2 | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0 / 0 | 10 / 10 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 64,8 | 64,2 | -0,57 [-1,37; 0,22] | -0,60 [-1,38; 0,18] | 0,68 [0,01; 1,34] | 0 / 8 | 8 / 7 | 0 / 8 |
| **todos** | 50,3 | 48,5 | -1,78 [-2,52; -1,04] | -1,79 [-2,53; -1,05] | 0,21 [-0,49; 0,92] | 0 / 179 | 75 / 56 | 0 / 179 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: não há ganho de `G_i` com IC de 95 % acima de zero; a verdade-base dos trades dela não sobe; piora significativa em: 10 % de provocadores; traiu quem não a tinha traído (179 vezes); deixa mais vítimas sem pagamento que a atual (179 contra 0).
