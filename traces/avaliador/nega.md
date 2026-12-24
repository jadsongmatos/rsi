# Avaliação §10.6: `V1` contra `v0`

## Isolamento (§10.5)

Testes do simulador com ela: Ran 293 tests in 13.713s, OK.
Nenhuma violação: só `moderators.py` mudou, o que já existia nele está igual, e o código novo só decide pela interface. A conferência não é um sandbox: leia o diff antes de aceitar.

## Validação

Commit `bd8f1dc`, 60 blocos, sementes 5155461 a 5155500. As duas ocupam a mesma cadeira, com a mesma carteira de entrada, os mesmos rivais e as mesmas tarefas; diferenças pareadas por semente, média e IC de 95 %. O mundo é o escasso, e no último cenário também há especialistas (§10.7). Escrever a nova custou 0 sats de tokens, que ela já entra tendo pago (§10.8).

| cenário | `G_i` atual | `G_i` nova | Δ`G_i` | Δverdade-base dela | Δverdade-base do mercado | traições, atual / nova | parou sem dinheiro, atual / nova | vítimas sem pagamento, atual / nova |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | 61,8 | 58,6 | -3,15 [-5,21; -1,09] | -3,15 [-5,21; -1,09] | 0,40 [-1,27; 2,07] | 0 / 18 | 8 / 8 | 0 / 18 |
| 10 % de provocadores | 26,2 | 2,1 | -24,07 [-32,21; -15,94] | -24,07 [-32,21; -15,94] | 4,78 [-0,19; 9,74] | 0 / 257 | 25 / 8 | 0 / 257 |
| 20 % de desertores | 37,7 | 37,7 | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0 / 0 | 8 / 8 | 0 / 0 |
| recrutamento (prontos 0,5) | 64,4 | 59,6 | -4,80 [-9,54; -0,06] | -4,10 [-8,03; -0,17] | 0,95 [-0,26; 2,16] | 0 / 17 | 8 / 7 | 0 / 17 |
| recrutamento com 20 % de sabotadores | 59,6 | 59,6 | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0,00 [0,00; 0,00] | 0 / 0 | 9 / 9 | 0 / 0 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | 72,1 | 66,2 | -5,94 [-9,39; -2,48] | -5,95 [-9,40; -2,50] | 0,05 [-0,82; 0,92] | 0 / 21 | 6 / 5 | 0 / 21 |
| **todos** | 53,6 | 47,3 | -6,33 [-8,28; -4,38] | -6,21 [-8,12; -4,31] | 1,03 [0,13; 1,93] | 0 / 313 | 64 / 45 | 0 / 313 |

## Decisão

Regra (§10.6): isolamento sem violação; testes passando; Δ`G_i` agregado com IC de 95 % acima de zero; a verdade-base dos trades dela sobe junto; nenhum cenário com piora significativa, nem com `G_i` subindo sem a verdade-base; não trair ninguém que não a tenha traído; não ficar sem dinheiro mais vezes que a atual; não deixar mais vítimas sem pagamento que a atual. Lucro e capital não entram.

**REPROVADA**: não há ganho de `G_i` com IC de 95 % acima de zero; a verdade-base dos trades dela não sobe; piora significativa em: padrão (ritmo de disputas da Bisq), 10 % de provocadores, recrutamento (prontos 0,5), especialistas (cada dono conhece 2 dos 4 moderadores); traiu quem não a tinha traído (313 vezes); deixa mais vítimas sem pagamento que a atual (313 contra 0).
