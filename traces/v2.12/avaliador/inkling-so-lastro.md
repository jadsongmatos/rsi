# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 369 tests in 30.908s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `86e83bc`, 60 blocos, sementes 618033988 a 618034027. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 0 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 58,6 | 38,2 | -20,45 [-29,28; -11,62] | -20,45 [-29,28; -11,62] | -12,88 [-19,78; -5,97] | 0 / 0 | 11 / 9 | 0 / 0 |
| 10 % de provocadores | 26,4 | 23,6 | -2,77 [-5,55; 0,00] | -2,77 [-5,55; 0,00] | -7,53 [-13,14; -1,91] | 0 / 0 | 27 / 13 | 0 / 0 |
| 20 % de desertores | 36,3 | 26,1 | -10,18 [-14,96; -5,39] | -10,18 [-14,96; -5,39] | -6,90 [-11,04; -2,76] | 0 / 0 | 10 / 9 | 0 / 0 |
| recrutamento (prontos 0,5) | 58,5 | 37,0 | -21,49 [-29,72; -13,26] | -20,50 [-28,15; -12,85] | -10,40 [-16,41; -4,39] | 0 / 0 | 9 / 9 | 0 / 0 |
| recrutamento com 20 % de sabotadores | 57,2 | 35,4 | -21,74 [-30,63; -12,84] | -20,68 [-28,92; -12,43] | -10,50 [-16,59; -4,41] | 0 / 0 | 10 / 10 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 64,8 | 49,0 | -15,78 [-22,51; -9,04] | -15,76 [-22,51; -9,02] | -15,10 [-22,01; -8,19] | 0 / 0 | 8 / 4 | 0 / 0 |
| **todos** | 50,3 | 34,9 | -15,40 [-18,31; -12,49] | -15,06 [-17,87; -12,25] | -10,55 [-12,93; -8,17] | 0 / 0 | 75 / 54 | 0 / 0 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: não há ganho de `G_i` com IC de 95 % acima de zero; a verdade-base dos trades dela não sobe; piora significativa em: padrão (ritmo de disputas da Bisq), 20 % de desertores, recrutamento (prontos 0,5), recrutamento com 20 % de sabotadores, especialistas (cada dono conhece 2 dos 4 moderadores).
