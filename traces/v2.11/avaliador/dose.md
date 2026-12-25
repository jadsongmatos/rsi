# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 359 tests in 21.511s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `8d19099`, 60 blocos, sementes 618033988 a 618034027. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 0 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 58,6 | 58,1 | -0,53 [-1,18; 0,13] | -0,53 [-1,18; 0,13] | 0,45 [-0,10; 1,00] | 0 / 3 | 11 / 10 | 0 / 3 |
| 10 % de provocadores | 26,4 | 11,7 | -14,70 [-19,32; -10,08] | -14,70 [-19,32; -10,08] | -0,70 [-4,72; 3,32] | 0 / 181 | 27 / 10 | 0 / 181 |
| 20 % de desertores | 36,3 | 36,3 | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0 / 0 | 10 / 10 | 0 / 0 |
| recrutamento (prontos 0,5) | 58,5 | 57,7 | -0,79 [-2,42; 0,84] | -0,88 [-2,40; 0,65] | 0,50 [-0,38; 1,38] | 0 / 6 | 9 / 9 | 0 / 6 |
| recrutamento com 20 % de sabotadores | 57,2 | 57,2 | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0 / 0 | 10 / 10 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 64,8 | 63,7 | -1,09 [-2,02; -0,15] | -1,11 [-2,05; -0,17] | 0,42 [-0,21; 1,06] | 0 / 8 | 8 / 7 | 0 / 8 |
| **todos** | 50,3 | 47,4 | -2,85 [-3,90; -1,80] | -2,87 [-3,92; -1,82] | 0,11 [-0,56; 0,79] | 0 / 198 | 75 / 56 | 0 / 198 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: não há ganho de `G_i` com IC de 95 % acima de zero; a verdade-base dos trades dela não sobe; piora significativa em: 10 % de provocadores, especialistas (cada dono conhece 2 dos 4 moderadores); traiu quem não a tinha traído (198 vezes); deixa mais vítimas sem pagamento que a atual (198 contra 0).
