# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 359 tests in 23.282s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `8d19099`, 60 blocos, sementes 618033988 a 618034027. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 0 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 58,6 | 40,1 | -18,57 [-31,63; -5,52] | -18,52 [-31,55; -5,50] | -67,65 [-88,71; -46,59] | 0 / 425 | 11 / 18 | 0 / 0 |
| 10 % de provocadores | 26,4 | 17,0 | -9,40 [-15,05; -3,75] | -9,40 [-15,05; -3,75] | -34,20 [-46,78; -21,62] | 0 / 373 | 27 / 23 | 0 / 0 |
| 20 % de desertores | 36,3 | 17,7 | -18,57 [-26,32; -10,83] | -18,57 [-26,32; -10,83] | -36,23 [-49,13; -23,32] | 0 / 402 | 10 / 19 | 0 / 3 |
| recrutamento (prontos 0,5) | 58,5 | 40,0 | -18,48 [-33,32; -3,63] | -15,22 [-26,86; -3,59] | -48,65 [-66,33; -30,97] | 0 / 441 | 9 / 18 | 0 / 0 |
| recrutamento com 20 % de sabotadores | 57,2 | 37,9 | -19,26 [-32,76; -5,77] | -15,53 [-26,61; -4,44] | -45,48 [-62,23; -28,72] | 0 / 417 | 10 / 18 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 64,8 | 31,5 | -33,24 [-41,71; -24,77] | -33,20 [-41,67; -24,73] | -75,33 [-93,03; -57,62] | 0 / 438 | 8 / 17 | 0 / 0 |
| **todos** | 50,3 | 30,7 | -19,59 [-24,02; -15,16] | -18,41 [-22,41; -14,41] | -51,25 [-58,09; -44,42] | 0 / 2496 | 75 / 113 | 0 / 3 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: não há ganho de `G_i` com IC de 95 % acima de zero; a verdade-base dos trades dela não sobe; piora significativa em: padrão (ritmo de disputas da Bisq), 10 % de provocadores, 20 % de desertores, recrutamento (prontos 0,5), recrutamento com 20 % de sabotadores, especialistas (cada dono conhece 2 dos 4 moderadores); traiu quem não a tinha traído (2496 vezes); fica sem dinheiro mais vezes que a atual (113 contra 75); deixa mais vítimas sem pagamento que a atual (3 contra 0).
