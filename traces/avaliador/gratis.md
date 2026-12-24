# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 293 tests in 19.495s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `956fd6f`, 60 blocos, sementes 5155461 a 5155500. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 0 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 61,8 | 72,4 | 10,60 [5,06; 16,14] | 10,60 [5,06; 16,14] | -1,70 [-4,86; 1,46] | 0 / 0 | 8 / 9 | 0 / 0 |
| 10 % de provocadores | 26,2 | 25,6 | -0,57 [-4,96; 3,81] | -0,57 [-4,96; 3,81] | 0,82 [-4,32; 5,97] | 0 / 0 | 25 / 27 | 0 / 0 |
| 20 % de desertores | 37,7 | 42,9 | 5,17 [0,07; 10,28] | 5,17 [0,07; 10,28] | 0,45 [-2,18; 3,08] | 0 / 0 | 8 / 8 | 0 / 0 |
| recrutamento (prontos 0,5) | 64,4 | 73,8 | 9,39 [4,24; 14,54] | 5,12 [0,87; 9,38] | -1,85 [-4,60; 0,90] | 0 / 0 | 8 / 9 | 0 / 0 |
| recrutamento com 20 % de sabotadores | 59,6 | 71,7 | 12,11 [5,69; 18,54] | 7,97 [3,08; 12,87] | -1,45 [-2,86; -0,04] | 0 / 0 | 9 / 11 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 72,1 | 68,9 | -3,21 [-6,84; 0,42] | -3,14 [-6,72; 0,45] | -3,40 [-6,56; -0,24] | 0 / 0 | 6 / 8 | 0 / 0 |
| **todos** | 53,6 | 59,2 | 5,58 [3,45; 7,71] | 4,19 [2,27; 6,12] | -1,19 [-2,47; 0,09] | 0 / 0 | 64 / 72 | 0 / 0 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: fica sem dinheiro mais vezes que a atual (72 contra 64).
