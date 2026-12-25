# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 359 tests in 20.365s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `8d19099`, 60 blocos, sementes 618033988 a 618034027. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 0 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 58,6 | 54,1 | -4,58 [-7,17; -1,98] | -4,58 [-7,17; -1,98] | -2,48 [-6,01; 1,06] | 0 / 120 | 11 / 11 | 0 / 0 |
| 10 % de provocadores | 26,4 | 20,5 | -5,88 [-10,28; -1,47] | -5,88 [-10,28; -1,47] | -7,60 [-13,11; -2,09] | 0 / 120 | 27 / 29 | 0 / 0 |
| 20 % de desertores | 36,3 | 33,0 | -3,30 [-4,78; -1,82] | -3,30 [-4,78; -1,82] | -0,25 [-2,65; 2,15] | 0 / 120 | 10 / 10 | 0 / 0 |
| recrutamento (prontos 0,5) | 58,5 | 56,8 | -1,73 [-4,44; 0,99] | -1,35 [-3,80; 1,10] | -1,10 [-3,57; 1,37] | 0 / 120 | 9 / 10 | 0 / 0 |
| recrutamento com 20 % de sabotadores | 57,2 | 55,0 | -2,14 [-3,47; -0,81] | -2,35 [-3,18; -1,52] | -1,02 [-2,31; 0,26] | 0 / 120 | 10 / 10 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 64,8 | 57,3 | -7,44 [-10,66; -4,21] | -7,34 [-10,49; -4,18] | -2,02 [-3,87; -0,18] | 0 / 120 | 8 / 10 | 0 / 0 |
| **todos** | 50,3 | 46,1 | -4,17 [-5,31; -3,04] | -4,13 [-5,24; -3,03] | -2,41 [-3,69; -1,14] | 0 / 720 | 75 / 80 | 0 / 0 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: não há ganho de `G_i` com IC de 95 % acima de zero; a verdade-base dos trades dela não sobe; piora significativa em: padrão (ritmo de disputas da Bisq), 10 % de provocadores, 20 % de desertores, recrutamento com 20 % de sabotadores, especialistas (cada dono conhece 2 dos 4 moderadores); traiu quem não a tinha traído (720 vezes); fica sem dinheiro mais vezes que a atual (80 contra 75).
