# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 369 tests in 31.179s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `86e83bc`, 60 blocos, sementes 618033988 a 618034027. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 0 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 58,6 | 60,9 | 2,20 [-1,56; 5,96] | 2,20 [-1,56; 5,96] | -0,57 [-1,89; 0,74] | 0 / 0 | 11 / 11 | 0 / 0 |
| 10 % de provocadores | 26,4 | 26,6 | 0,17 [-3,70; 4,05] | 0,17 [-3,70; 4,05] | -2,95 [-7,03; 1,13] | 0 / 0 | 27 / 27 | 0 / 0 |
| 20 % de desertores | 36,3 | 39,2 | 2,92 [-0,06; 5,91] | 2,90 [-0,08; 5,88] | 0,17 [-0,47; 0,82] | 0 / 0 | 10 / 10 | 0 / 0 |
| recrutamento (prontos 0,5) | 58,5 | 65,8 | 7,35 [0,86; 13,84] | 4,88 [-0,02; 9,77] | -0,25 [-1,48; 0,98] | 0 / 0 | 9 / 9 | 0 / 0 |
| recrutamento com 20 % de sabotadores | 57,2 | 63,8 | 6,59 [1,14; 12,04] | 5,08 [0,85; 9,30] | 0,12 [-0,95; 1,20] | 0 / 0 | 10 / 10 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 64,8 | 65,9 | 1,14 [-0,57; 2,85] | 1,14 [-0,57; 2,85] | -0,50 [-2,14; 1,14] | 0 / 0 | 8 / 8 | 0 / 0 |
| **todos** | 50,3 | 53,7 | 3,40 [1,66; 5,13] | 2,73 [1,25; 4,20] | -0,66 [-1,46; 0,14] | 0 / 0 | 75 / 75 | 0 / 0 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**ACEITA**
