# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 293 tests in 12.364s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `bd8f1dc`, 60 blocos, sementes 5155461 a 5155500. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 0 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 61,8 | 39,9 | -21,90 [-36,31; -7,49] | -21,88 [-36,27; -7,48] | -69,70 [-90,22; -49,18] | 0 / 485 | 8 / 16 | 0 / 0 |
| 10 % de provocadores | 26,2 | 12,1 | -14,12 [-23,05; -5,20] | -14,10 [-23,01; -5,19] | -33,50 [-45,22; -21,78] | 0 / 429 | 25 / 21 | 0 / 1 |
| 20 % de desertores | 37,7 | 18,9 | -18,80 [-27,51; -10,09] | -18,77 [-27,48; -10,07] | -45,42 [-57,53; -33,32] | 0 / 490 | 8 / 16 | 0 / 0 |
| recrutamento (prontos 0,5) | 64,4 | 40,5 | -23,88 [-35,99; -11,76] | -18,68 [-29,38; -7,97] | -53,62 [-69,42; -37,83] | 0 / 467 | 8 / 17 | 0 / 0 |
| recrutamento com 20 % de sabotadores | 59,6 | 39,5 | -20,07 [-34,82; -5,33] | -16,38 [-29,69; -3,06] | -52,80 [-68,06; -37,54] | 0 / 500 | 9 / 17 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 72,1 | 31,6 | -40,56 [-53,32; -27,80] | -40,38 [-53,10; -27,65] | -81,00 [-97,78; -64,22] | 0 / 463 | 6 / 17 | 0 / 0 |
| **todos** | 53,6 | 30,4 | -23,22 [-28,11; -18,33] | -21,70 [-26,40; -16,99] | -56,01 [-62,45; -49,56] | 0 / 2834 | 64 / 104 | 0 / 1 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: não há ganho de `G_i` com IC de 95 % acima de zero; a verdade-base dos trades dela não sobe; piora significativa em: padrão (ritmo de disputas da Bisq), 10 % de provocadores, 20 % de desertores, recrutamento (prontos 0,5), recrutamento com 20 % de sabotadores, especialistas (cada dono conhece 2 dos 4 moderadores); traiu quem não a tinha traído (2834 vezes); fica sem dinheiro mais vezes que a atual (104 contra 64); deixa mais vítimas sem pagamento que a atual (1 contra 0).
