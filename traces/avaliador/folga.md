# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 293 tests in 16.789s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `956fd6f`, 60 blocos, sementes 317744515 a 317744554. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 0 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 79,3 | 88,0 | 8,65 [2,38; 14,92] | 8,65 [2,38; 14,92] | -0,20 [-1,59; 1,19] | 0 / 0 | 9 / 9 | 0 / 0 |
| 10 % de provocadores | 43,8 | 45,3 | 1,52 [-1,40; 4,45] | 1,52 [-1,40; 4,45] | 0,25 [-3,42; 3,92] | 0 / 0 | 16 / 17 | 0 / 0 |
| 20 % de desertores | 51,8 | 58,5 | 6,62 [1,68; 11,57] | 6,60 [1,67; 11,53] | -1,20 [-2,39; -0,01] | 0 / 0 | 8 / 8 | 0 / 0 |
| recrutamento (prontos 0,5) | 83,1 | 95,4 | 12,29 [5,48; 19,09] | 9,53 [3,89; 15,16] | 0,45 [-1,29; 2,19] | 0 / 0 | 7 / 7 | 0 / 0 |
| recrutamento com 20 % de sabotadores | 77,0 | 91,0 | 14,05 [7,13; 20,97] | 11,70 [5,85; 17,55] | -0,30 [-1,18; 0,58] | 0 / 0 | 8 / 8 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 91,9 | 93,5 | 1,52 [-0,67; 3,72] | 1,52 [-0,67; 3,72] | -1,07 [-2,86; 0,71] | 0 / 0 | 4 / 4 | 0 / 0 |
| **todos** | 71,2 | 78,6 | 7,44 [5,26; 9,63] | 6,59 [4,61; 8,56] | -0,35 [-1,13; 0,44] | 0 / 0 | 52 / 53 | 0 / 0 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: fica sem dinheiro mais vezes que a atual (53 contra 52).
