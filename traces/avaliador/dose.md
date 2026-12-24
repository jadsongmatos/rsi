# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 293 tests in 12.347s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `bd8f1dc`, 60 blocos, sementes 5155461 a 5155500. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 0 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 61,8 | 61,4 | -0,42 [-1,82; 0,97] | -0,42 [-1,82; 0,97] | 0,05 [-1,17; 1,27] | 0 / 5 | 8 / 8 | 0 / 5 |
| 10 % de provocadores | 26,2 | 18,7 | -7,53 [-10,26; -4,79] | -7,53 [-10,26; -4,79] | 5,67 [2,51; 8,84] | 0 / 102 | 25 / 8 | 0 / 102 |
| 20 % de desertores | 37,7 | 37,7 | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0 / 0 | 8 / 8 | 0 / 0 |
| recrutamento (prontos 0,5) | 64,4 | 63,8 | -0,56 [-1,40; 0,28] | -0,45 [-1,06; 0,16] | 0,68 [-0,42; 1,77] | 0 / 3 | 8 / 7 | 0 / 3 |
| recrutamento com 20 % de sabotadores | 59,6 | 59,6 | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0 / 0 | 9 / 9 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 72,1 | 71,5 | -0,66 [-1,57; 0,25] | -0,68 [-1,59; 0,24] | -0,07 [-0,34; 0,19] | 0 / 3 | 6 / 5 | 0 / 3 |
| **todos** | 53,6 | 52,1 | -1,53 [-2,16; -0,90] | -1,51 [-2,14; -0,89] | 1,05 [0,42; 1,68] | 0 / 113 | 64 / 45 | 0 / 113 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: não há ganho de `G_i` com IC de 95 % acima de zero; a verdade-base dos trades dela não sobe; piora significativa em: 10 % de provocadores; traiu quem não a tinha traído (113 vezes); deixa mais vítimas sem pagamento que a atual (113 contra 0).
