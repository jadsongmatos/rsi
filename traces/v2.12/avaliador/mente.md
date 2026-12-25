# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 369 tests in 28.095s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `86e83bc`, 60 blocos, sementes 618033988 a 618034027. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 0 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 58,6 | 53,9 | -4,72 [-7,34; -2,11] | -4,72 [-7,34; -2,11] | -3,98 [-7,54; -0,41] | 0 / 120 | 11 / 11 | 0 / 0 |
| 10 % de provocadores | 26,4 | 20,4 | -6,00 [-10,40; -1,60] | -6,00 [-10,40; -1,60] | -9,47 [-14,87; -4,08] | 0 / 120 | 27 / 29 | 0 / 0 |
| 20 % de desertores | 36,3 | 33,0 | -3,35 [-4,83; -1,87] | -3,35 [-4,83; -1,87] | -0,07 [-2,22; 2,07] | 0 / 120 | 10 / 10 | 0 / 0 |
| recrutamento (prontos 0,5) | 58,5 | 56,8 | -1,70 [-4,45; 1,05] | -1,43 [-3,86; 1,01] | -0,85 [-3,51; 1,81] | 0 / 120 | 9 / 10 | 0 / 0 |
| recrutamento com 20 % de sabotadores | 57,2 | 55,0 | -2,14 [-3,48; -0,80] | -2,38 [-3,21; -1,54] | -0,28 [-1,47; 0,92] | 0 / 120 | 10 / 10 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 64,8 | 57,6 | -7,14 [-10,40; -3,88] | -7,06 [-10,26; -3,87] | -2,25 [-4,38; -0,12] | 0 / 120 | 8 / 9 | 0 / 0 |
| **todos** | 50,3 | 46,1 | -4,17 [-5,31; -3,04] | -4,16 [-5,26; -3,05] | -2,82 [-4,12; -1,51] | 0 / 720 | 75 / 79 | 0 / 0 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: não há ganho de `G_i` com IC de 95 % acima de zero; a verdade-base dos trades dela não sobe; piora significativa em: padrão (ritmo de disputas da Bisq), 10 % de provocadores, 20 % de desertores, recrutamento com 20 % de sabotadores, especialistas (cada dono conhece 2 dos 4 moderadores); traiu quem não a tinha traído (720 vezes); fica sem dinheiro mais vezes que a atual (79 contra 75).
