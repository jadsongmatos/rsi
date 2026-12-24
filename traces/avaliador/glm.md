# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 293 tests in 12.325s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `bd8f1dc`, 60 blocos, sementes 5155461 a 5155500. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 0 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 61,8 | 57,4 | -4,40 [-8,66; -0,14] | -4,40 [-8,66; -0,14] | -1,50 [-5,18; 2,18] | 0 / 0 | 8 / 8 | 0 / 0 |
| 10 % de provocadores | 26,2 | 20,1 | -6,17 [-9,64; -2,71] | -6,17 [-9,64; -2,71] | -1,55 [-6,01; 2,91] | 0 / 0 | 25 / 16 | 0 / 0 |
| 20 % de desertores | 37,7 | 33,6 | -4,03 [-7,62; -0,43] | -4,05 [-7,63; -0,47] | -2,25 [-5,18; 0,68] | 0 / 0 | 8 / 8 | 0 / 0 |
| recrutamento (prontos 0,5) | 64,4 | 69,3 | 4,95 [-0,03; 9,93] | -0,62 [-4,44; 3,19] | 0,50 [-1,83; 2,83] | 0 / 0 | 8 / 8 | 0 / 0 |
| recrutamento com 20 % de sabotadores | 59,6 | 64,8 | 5,24 [-0,19; 10,66] | 0,80 [-3,16; 4,76] | -1,52 [-3,45; 0,40] | 0 / 0 | 9 / 11 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 72,1 | 57,9 | -14,26 [-17,50; -11,03] | -14,24 [-17,46; -11,02] | -6,80 [-10,48; -3,12] | 0 / 0 | 6 / 7 | 0 / 0 |
| **todos** | 53,6 | 50,5 | -3,11 [-4,98; -1,24] | -4,78 [-6,37; -3,19] | -2,19 [-3,51; -0,87] | 0 / 0 | 64 / 58 | 0 / 0 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: não há ganho de `G_i` com IC de 95 % acima de zero; a verdade-base dos trades dela não sobe; piora significativa em: padrão (ritmo de disputas da Bisq), 10 % de provocadores, 20 % de desertores, especialistas (cada dono conhece 2 dos 4 moderadores).
