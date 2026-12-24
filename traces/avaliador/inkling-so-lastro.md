# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 293 tests in 17.314s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `8fa1cec`, 60 blocos, sementes 637922603 a 637922642. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 104 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 81,8 | 60,5 | -21,32 [-30,42; -12,23] | -21,32 [-30,42; -12,23] | -9,85 [-16,00; -3,70] | 0 / 0 | 4 / 4 | 0 / 0 |
| 10 % de provocadores | 34,5 | 29,4 | -5,12 [-8,06; -2,19] | -5,12 [-8,06; -2,19] | -1,93 [-6,63; 2,78] | 0 / 0 | 17 / 8 | 0 / 0 |
| 20 % de desertores | 51,9 | 40,4 | -11,47 [-16,95; -6,00] | -11,47 [-16,95; -6,00] | -7,80 [-12,26; -3,34] | 0 / 0 | 4 / 4 | 0 / 0 |
| recrutamento (prontos 0,5) | 80,6 | 59,3 | -21,27 [-29,41; -13,14] | -20,65 [-28,48; -12,82] | -10,45 [-16,35; -4,55] | 0 / 0 | 4 / 3 | 0 / 0 |
| recrutamento com 20 % de sabotadores | 75,3 | 54,5 | -20,79 [-29,27; -12,31] | -20,40 [-28,44; -12,36] | -9,95 [-15,50; -4,40] | 0 / 0 | 7 / 7 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 89,6 | 72,1 | -17,46 [-25,32; -9,60] | -17,48 [-25,33; -9,62] | -14,60 [-21,12; -8,08] | 0 / 0 | 5 / 3 | 0 / 0 |
| **todos** | 68,9 | 52,7 | -16,24 [-19,21; -13,27] | -16,07 [-18,99; -13,16] | -9,10 [-11,34; -6,85] | 0 / 0 | 41 / 29 | 0 / 0 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: não há ganho de `G_i` com IC de 95 % acima de zero; a verdade-base dos trades dela não sobe; piora significativa em: padrão (ritmo de disputas da Bisq), 10 % de provocadores, 20 % de desertores, recrutamento (prontos 0,5), recrutamento com 20 % de sabotadores, especialistas (cada dono conhece 2 dos 4 moderadores).
