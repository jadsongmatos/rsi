# Torneio Axelrod no ambiente (38 estratégias)

Trade: V = 0,1 BTC, u_A = 0,15 BTC, c_B = 0,04 BTC, taxa de M_i 1 %, d = 20 %, λ = 10 %. Payoffs por rodada em % de V, na média dos dois papéis, já com as taxas (R1 não tem taxa).

## Cada mundo é um jogo 2x2

| Mundo | Moderador | R (C, C) | T (D contra C) | S (C contra D) | P (D, D) | Jogo | Cooperação vence a seleção, sem reciprocidade | Dano à vítima por unidade que o desertor perde |
| :-- | :-- | --: | --: | --: | --: | :-- | :-- | --: |
| R1 | sem mecanismo: A paga antes, sem escrow (controle, fora da Bisq) | +55,0 | +125,0 | -70,0 | +0,0 | dilema do prisioneiro | nunca | desertar dá lucro |
| R4 | v0: mediação por R_τ, aceita | +54,2 | +14,2 | +39,2 | -0,8 | cooperar domina | sempre | 0,38 |
| R5 | v0: mediação recusada; DPT, e M_i paga D(V,d) (σ = 1) | +54,2 | +4,2 | +32,2 | -9,3 | cooperar domina | sempre | 0,44 |
| R2 | mudo: nem mediação nem pagamento (σ = 0) | +54,2 | +4,2 | -90,8 | -70,8 | caça ao cervo | se começar com mais de 29 % de cooperadores | 2,90 |
| R3 | conciliador sem a banda do Signer: divide o pote | +54,2 | +74,2 | -20,8 | -0,8 | dilema do prisioneiro | nunca | desertar dá lucro |

## Fidelidade do porte

Controle AX: o jogo padrão do torneio, (R, S, T, P) = (3, 0, 5, 1), sem papéis. ρ é a correlação de postos com a posição original destas estratégias (o original tinha 249).

| Condição | ρ de Spearman |
| :-- | --: |
| identidade persistente, 200 rodadas | 0,89 |
| persistente, com ruído de 5 % | 0,80 |
| persistente, com fim probabilístico de 10 % (média de 10 rodadas) | 0,46 |

## Posições: identidade persistente, 200 rodadas

Repetições: 100. Posição entre as 38 (empates dividem a posição); Orig. é a posição no torneio original, entre 249.

| Estratégia | Orig. (1/3) | AX | R1 | R4 | R5 | R2 | R3 | Coopera |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| Omega TFT: 3, 8 | 11 | 1 | 1 | 8 | 8 | 3 | 1 | 74 % |
| Evolved FSM 6 | 1 | 2 | 3 | 3 | 3 | 2 | 2 | 81 % |
| Evolved FSM 16 Noise 05 | 7 | 3 | 2 | 10 | 9 | 4 | 4 | 73 % |
| GTFT: 0.33 | 62 | 4 | 9 | 2 | 2 | 1 | 3 | 88 % |
| Tit For Tat | 77 | 5 | 8 | 5 | 5 | 6 | 5 | 76 % |
| Evolved ANN | 6 | 6 | 4 | 16 | 16 | 8 | 6 | 66 % |
| Evolved ANN 5 | 5 | 7 | 5 | 17 | 17 | 10 | 7 | 66 % |
| EvolvedLookerUp2_2_2 | 2 | 8 | 6 | 14 | 14 | 13 | 10 | 69 % |
| Evolved FSM 16 | 4 | 9 | 16 | 9 | 11 | 15 | 12 | 75 % |
| PSO Gambler Mem1 | 9 | 10 | 7 | 11 | 10 | 5 | 8 | 74 % |
| Evolved HMM 5 | 3 | 11 | 12 | 7 | 7 | 7 | 9 | 76 % |
| PSO Gambler 1_1_1 | 10 | 12 | 11 | 12 | 12 | 9 | 11 | 73 % |
| Evolved ANN 5 Noise 05 | 51 | 13 | 10 | 25 | 25 | 24 | 18 | 46 % |
| PSO Gambler 2_2_2 | 8 | 14 | 15 | 18 | 18 | 17 | 14 | 66 % |
| Revised Downing | 27 | 15 | 13 | 15 | 15 | 14 | 13 | 69 % |
| Level Punisher | 48 | 16 | 14 | 20 | 19 | 16 | 17 | 61 % |
| Suspicious Tit For Tat | 158 | 17 | 20 | 19 | 20 | 21 | 19 | 63 % |
| Tit For 2 Tats | 122 | 18 | 21 | 6 | 6 | 12 | 15 | 78 % |
| Ripoff | 148 | 19 | 18 | 22 | 22 | 23 | 22 | 55 % |
| Evolved FSM 4 | 12 | 20 | 24 | 4 | 4 | 11 | 16 | 84 % |
| Grudger | 47 | 21 | 17 | 23 | 23 | 20 | 20 | 52 % |
| Hard Prober | 145 | 22 | 19 | 21 | 21 | 22 | 21 | 56 % |
| Raider | 141 | 23 | 22 | 24 | 24 | 25 | 24 | 48 % |
| Win-Stay Lose-Shift | 120 | 24 | 27 | 13 | 13 | 18 | 23 | 76 % |
| Prober 3 | 166 | 25 | 23 | 31 | 30 | 28 | 25 | 39 % |
| First by Joss: 0.9 | 183 | 26 | 25 | 26 | 26 | 26 | 26 | 43 % |
| Prober | 156 | 27 | 26 | 29 | 27 | 27 | 28 | 42 % |
| First by Downing | 152 | 28 | 28 | 34 | 34 | 29 | 29 | 19 % |
| Cooperator | 146 | 29 | 35 | 1 | 1 | 19 | 27 | 100 % |
| Fortress4 | 180 | 30 | 32 | 33 | 33 | 31 | 31 | 25 % |
| Fortress3 | 179 | 31 | 34 | 32 | 32 | 30 | 30 | 36 % |
| Random: 0.1 | 211 | 32 | 30 | 35 | 35 | 34 | 32 | 10 % |
| Better and Better | 215 | 33 | 31 | 36 | 36 | 35 | 33 | 10 % |
| Defector | 245 | 34 | 29 | 38 | 38 | 37 | 35 | 0 % |
| UsuallyDefects | 221 | 35 | 33 | 37 | 37 | 36 | 34 | 9 % |
| Alternator | 214 | 36 | 36 | 28 | 29 | 33 | 36 | 50 % |
| Random: 0.5 | 239 | 37 | 37 | 27 | 28 | 32 | 37 | 50 % |
| Tricky Defector | 243 | 38 | 38 | 30 | 31 | 38 | 38 | 49 % |

Primeiro de cada mundo: R1: Omega TFT: 3, 8 (+49,0) · R4: Cooperator (+48,6) · R5: Cooperator (+46,0) · R2: GTFT: 0.33 (+29,8) · R3: Omega TFT: 3, 8 (+44,8).

## Posições: persistente, com ruído de 5 %

Repetições: 100. Posição entre as 38 (empates dividem a posição); Orig. é a posição no torneio original, entre 249.

| Estratégia | Orig. (2/3) | AX | R1 | R4 | R5 | R2 | R3 | Coopera |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| Evolved ANN 5 Noise 05 | 1 | 1 | 1 | 14 | 11 | 5 | 1 | 41 % |
| Omega TFT: 3, 8 | 12 | 2 | 2 | 19 | 17 | 7 | 2 | 38 % |
| Evolved FSM 16 Noise 05 | 5 | 3 | 5 | 10 | 10 | 6 | 5 | 45 % |
| Tit For Tat | 63 | 4 | 7 | 5 | 5 | 3 | 3 | 54 % |
| First by Downing | 8 | 5 | 3 | 28 | 27 | 14 | 10 | 30 % |
| Evolved ANN | 6 | 6 | 4 | 25 | 25 | 10 | 7 | 33 % |
| Suspicious Tit For Tat | 124 | 7 | 10 | 6 | 6 | 4 | 6 | 52 % |
| Revised Downing | 4 | 8 | 8 | 24 | 23 | 15 | 14 | 35 % |
| GTFT: 0.33 | 46 | 9 | 20 | 2 | 2 | 1 | 4 | 70 % |
| Evolved FSM 6 | 13 | 10 | 16 | 8 | 8 | 9 | 11 | 48 % |
| Ripoff | 128 | 11 | 15 | 7 | 7 | 8 | 9 | 49 % |
| Raider | 70 | 12 | 12 | 13 | 12 | 11 | 12 | 44 % |
| Level Punisher | 11 | 13 | 6 | 30 | 30 | 16 | 16 | 30 % |
| Hard Prober | 59 | 14 | 13 | 15 | 14 | 12 | 13 | 42 % |
| First by Joss: 0.9 | 133 | 15 | 14 | 16 | 15 | 13 | 15 | 42 % |
| Prober 3 | 80 | 16 | 11 | 26 | 26 | 18 | 17 | 34 % |
| Prober | 104 | 17 | 17 | 21 | 21 | 17 | 18 | 38 % |
| Tit For 2 Tats | 38 | 18 | 25 | 3 | 3 | 2 | 8 | 66 % |
| Evolved HMM 5 | 52 | 19 | 22 | 20 | 20 | 22 | 19 | 39 % |
| Grudger | 105 | 20 | 9 | 37 | 37 | 32 | 24 | 9 % |
| Evolved ANN 5 | 85 | 21 | 18 | 32 | 32 | 24 | 21 | 27 % |
| PSO Gambler Mem1 | 97 | 22 | 23 | 22 | 22 | 20 | 20 | 38 % |
| PSO Gambler 1_1_1 | 125 | 23 | 21 | 29 | 29 | 23 | 22 | 33 % |
| Evolved FSM 16 | 75 | 24 | 29 | 23 | 24 | 25 | 23 | 39 % |
| PSO Gambler 2_2_2 | 119 | 25 | 30 | 31 | 31 | 29 | 26 | 33 % |
| Defector | 177 | 26 | 19 | 38 | 38 | 37 | 30 | 5 % |
| Fortress4 | 145 | 27 | 28 | 33 | 33 | 30 | 28 | 26 % |
| Fortress3 | 158 | 28 | 31 | 27 | 28 | 28 | 27 | 36 % |
| UsuallyDefects | 175 | 29 | 24 | 34 | 34 | 34 | 31 | 15 % |
| Random: 0.1 | 182 | 30 | 26 | 36 | 36 | 36 | 32 | 14 % |
| Better and Better | 187 | 31 | 27 | 35 | 35 | 35 | 33 | 14 % |
| Evolved FSM 4 | 50 | 32 | 33 | 4 | 4 | 21 | 25 | 61 % |
| EvolvedLookerUp2_2_2 | 76 | 33 | 32 | 18 | 18 | 27 | 29 | 45 % |
| Win-Stay Lose-Shift | 211 | 34 | 34 | 9 | 9 | 26 | 34 | 54 % |
| Random: 0.5 | 235 | 35 | 35 | 11 | 13 | 31 | 35 | 50 % |
| Alternator | 220 | 36 | 36 | 12 | 16 | 33 | 36 | 50 % |
| Tricky Defector | 222 | 37 | 37 | 17 | 19 | 38 | 38 | 49 % |
| Cooperator | 218 | 38 | 38 | 1 | 1 | 19 | 37 | 95 % |

Primeiro de cada mundo: R1: Evolved ANN 5 Noise 05 (+37,3) · R4: Cooperator (+43,3) · R5: Cooperator (+39,0) · R2: GTFT: 0.33 (-7,4) · R3: Evolved ANN 5 Noise 05 (+30,6).

## Posições: persistente, com fim probabilístico de 10 % (média de 10 rodadas)

Repetições: 100. Posição entre as 38 (empates dividem a posição); Orig. é a posição no torneio original, entre 249.

| Estratégia | Orig. (3/3) | AX | R1 | R4 | R5 | R2 | R3 | Coopera |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| Suspicious Tit For Tat | 40 | 1 | 3 | 27 | 26 | 23 | 15 | 43 % |
| Prober 3 | 1 | 2 | 5 | 29 | 29 | 27 | 22 | 32 % |
| Omega TFT: 3, 8 | 52 | 3 | 11 | 9 | 9 | 1 | 1 | 81 % |
| Evolved ANN | 49 | 4 | 9 | 18 | 18 | 3 | 2 | 77 % |
| Tit For Tat | 82 | 5 | 15 | 11 | 10 | 4 | 3 | 80 % |
| Evolved FSM 16 | 18 | 6 | 20 | 17 | 17 | 10 | 7 | 78 % |
| First by Joss: 0.9 | 146 | 7 | 17 | 21 | 21 | 21 | 10 | 70 % |
| Evolved FSM 6 | 15 | 8 | 18 | 12 | 12 | 6 | 4 | 79 % |
| Evolved FSM 16 Noise 05 | 24 | 9 | 16 | 19 | 19 | 7 | 6 | 76 % |
| Evolved ANN 5 | 48 | 10 | 14 | 20 | 20 | 8 | 8 | 74 % |
| Evolved ANN 5 Noise 05 | 141 | 11 | 23 | 3 | 3 | 2 | 5 | 86 % |
| Ripoff | 12 | 12 | 22 | 25 | 25 | 24 | 23 | 45 % |
| Fortress4 | 4 | 13 | 4 | 34 | 35 | 35 | 30 | 9 % |
| Hard Prober | 6 | 14 | 13 | 28 | 28 | 25 | 25 | 38 % |
| Better and Better | 10 | 15 | 1 | 37 | 37 | 37 | 31 | 1 % |
| Grudger | 26 | 16 | 19 | 22 | 22 | 19 | 12 | 69 % |
| Defector | 9 | 17 | 2 | 38 | 38 | 38 | 33 | 0 % |
| First by Downing | 3 | 18 | 8 | 31 | 31 | 31 | 29 | 20 % |
| UsuallyDefects | 7 | 19 | 6 | 35 | 34 | 34 | 34 | 9 % |
| GTFT: 0.33 | 155 | 20 | 26 | 4 | 4 | 5 | 9 | 86 % |
| Raider | 2 | 21 | 10 | 30 | 30 | 30 | 28 | 30 % |
| Random: 0.1 | 11 | 22 | 7 | 36 | 36 | 33 | 32 | 11 % |
| EvolvedLookerUp2_2_2 | 62 | 23 | 25 | 10 | 11 | 11 | 11 | 81 % |
| Prober | 13 | 24 | 24 | 26 | 27 | 26 | 27 | 45 % |
| Fortress3 | 5 | 25 | 12 | 32 | 32 | 32 | 35 | 18 % |
| PSO Gambler 1_1_1 | 67 | 26 | 27 | 15 | 15 | 17 | 14 | 80 % |
| Evolved FSM 4 | 55 | 27 | 30 | 6 | 6 | 12 | 13 | 84 % |
| Tricky Defector | 8 | 28 | 21 | 33 | 33 | 36 | 38 | 15 % |
| PSO Gambler Mem1 | 101 | 29 | 28 | 16 | 16 | 15 | 17 | 80 % |
| Win-Stay Lose-Shift | 159 | 30 | 32 | 13 | 13 | 16 | 21 | 81 % |
| PSO Gambler 2_2_2 | 95 | 31 | 29 | 14 | 14 | 18 | 19 | 81 % |
| Revised Downing | 114 | 32 | 31 | 7 | 7 | 13 | 16 | 83 % |
| Evolved HMM 5 | 66 | 33 | 33 | 8 | 8 | 14 | 20 | 83 % |
| Tit For 2 Tats | 193 | 34 | 34 | 5 | 5 | 9 | 18 | 86 % |
| Random: 0.5 | 134 | 35 | 35 | 24 | 24 | 29 | 36 | 49 % |
| Alternator | 177 | 36 | 36 | 23 | 23 | 28 | 37 | 58 % |
| Level Punisher | 214 | 37 | 37 | 2 | 2 | 20 | 24 | 94 % |
| Cooperator | 241 | 38 | 38 | 1 | 1 | 22 | 26 | 100 % |

Primeiro de cada mundo: R1: Better and Better (+42,6) · R4: Cooperator (+49,0) · R5: Cooperator (+46,6) · R2: Omega TFT: 3, 8 (+14,6) · R3: Omega TFT: 3, 8 (+38,3).

## Posições: chaves efêmeras (a spec): todo trade é o primeiro

Repetições: 200. Posição entre as 38 (empates dividem a posição); Orig. é a posição no torneio original, entre 249.

| Estratégia | Orig. | AX | R1 | R4 | R5 | R2 | R3 | Coopera |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| Better and Better | — | 1 | 1 | 25 | 25 | 25 | 1 | 0 % |
| Defector | — | 1 | 1 | 25 | 25 | 25 | 1 | 0 % |
| First by Downing | — | 1 | 1 | 25 | 25 | 25 | 1 | 0 % |
| Fortress3 | — | 1 | 1 | 25 | 25 | 25 | 1 | 0 % |
| Fortress4 | — | 1 | 1 | 25 | 25 | 25 | 1 | 0 % |
| Hard Prober | — | 1 | 1 | 25 | 25 | 25 | 1 | 0 % |
| Prober | — | 1 | 1 | 25 | 25 | 25 | 1 | 0 % |
| Prober 3 | — | 1 | 1 | 25 | 25 | 25 | 1 | 0 % |
| Raider | — | 1 | 1 | 25 | 25 | 25 | 1 | 0 % |
| Ripoff | — | 1 | 1 | 25 | 25 | 25 | 1 | 0 % |
| Suspicious Tit For Tat | — | 1 | 1 | 25 | 25 | 25 | 1 | 0 % |
| Tricky Defector | — | 1 | 1 | 25 | 25 | 25 | 1 | 0 % |
| UsuallyDefects | — | 1 | 1 | 25 | 25 | 25 | 1 | 0 % |
| Random: 0.1 | — | 14 | 14 | 25 | 25 | 25 | 14 | 12 % |
| Random: 0.5 | — | 15 | 15 | 24 | 24 | 24 | 15 | 51 % |
| Alternator | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| Cooperator | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| Evolved ANN | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| Evolved ANN 5 | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| Evolved ANN 5 Noise 05 | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| Evolved FSM 16 | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| Evolved FSM 16 Noise 05 | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| Evolved FSM 4 | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| Evolved FSM 6 | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| Evolved HMM 5 | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| EvolvedLookerUp2_2_2 | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| First by Joss: 0.9 | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| GTFT: 0.33 | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| Grudger | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| Level Punisher | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| Omega TFT: 3, 8 | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| PSO Gambler 1_1_1 | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| PSO Gambler 2_2_2 | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| PSO Gambler Mem1 | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| Revised Downing | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| Tit For 2 Tats | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| Tit For Tat | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |
| Win-Stay Lose-Shift | — | 16 | 16 | 1 | 1 | 1 | 16 | 100 % |

Primeiro de cada mundo: R1: Defector (+81,1) · R4: Cooperator (+48,5) · R5: Cooperator (+45,9) · R2: Cooperator (-0,7) · R3: Defector (+47,8).

Com chaves efêmeras cada estratégia joga só o primeiro lance, então quem abre igual empata, e o primeiro de cada mundo é um entre os empatados.

## Exploração lucrativa

Pares em que i ganha mais do que a cooperação mútua (R) e j menos, com i desertando mais do que j. Entre parênteses, o maior excesso sobre R.

| Condição | R1 | R4 | R5 | R2 | R3 |
| :-- | :-- | :-- | :-- | :-- | :-- |
| padrao | 117 (Defector → Cooperator, +70,0) | 0 | 0 | 0 | 47 (Defector → Cooperator, +20,0) |
| ruido | 130 (Tricky Defector → Cooperator, +60,5) | 0 | 0 | 0 | 34 (Tricky Defector → Cooperator, +15,4) |
| fim | 176 (Defector → Cooperator, +70,0) | 0 | 0 | 0 | 56 (Defector → Cooperator, +20,0) |
| efemera | 359 (Better and Better → Alternator, +70,0) | 0 | 0 | 0 | 345 (Better and Better → Alternator, +20,0) |

## Seleção e o ganho do moderador

Torneio ecológico: dinâmica do replicador sobre a matriz de payoffs, a partir da população uniforme. (C, C) por trade é o G_i por trade (w = 1 neste trade). Líquido de M_i por trade: f_i menos o que as disputas lhe custam, D(V,d) e a transação, do próprio bolso: não há DAO que reembolse.

| Condição | Mundo | (C, C) uniforme | (C, C) após seleção | Líquido de M_i (uniforme → seleção) | Sobreviventes |
| :-- | :-- | --: | --: | --: | :-- |
| padrao | R1 | 46 % | 100 % | — | Omega TFT: 3, 8 11 %, Evolved FSM 6 11 %, Evolved FSM 16 Noise 05 9 %, GTFT: 0,33 8 %, Tit For Tat 7 % (+14) |
| padrao | R4 | 46 % | 100 % | +1,0 → +1,0 | Cooperator 8 %, GTFT: 0,33 7 %, Evolved FSM 6 7 %, Evolved FSM 4 6 %, Omega TFT: 3, 8 6 % (+15) |
| padrao | R5 | 46 % | 100 % | -65,9 → +1,0 | GTFT: 0,33 7 %, Cooperator 7 %, Evolved FSM 6 7 %, Evolved FSM 4 6 %, Omega TFT: 3, 8 6 % (+15) |
| padrao | R2 | 46 % | 100 % | +1,0 → +1,0 | Evolved FSM 6 8 %, GTFT: 0,33 7 %, Omega TFT: 3, 8 7 %, Evolved FSM 16 Noise 05 7 %, Evolved HMM 5 6 % (+15) |
| padrao | R3 | 46 % | 100 % | +1,0 → +1,0 | Evolved FSM 6 9 %, Omega TFT: 3, 8 8 %, GTFT: 0,33 7 %, Evolved FSM 16 Noise 05 7 %, Tit For Tat 6 % (+15) |
| ruido | R1 | 22 % | 77 % | — | GTFT: 0,33 96 %, Evolved ANN 5 Noise 05 2 % |
| ruido | R4 | 22 % | 91 % | +1,0 → +1,0 | Cooperator 90 %, Tit For 2 Tats 10 % |
| ruido | R5 | 22 % | 91 % | -94,5 → -10,7 | Cooperator 90 %, Tit For 2 Tats 10 % |
| ruido | R2 | 22 % | 90 % | +1,0 → +1,0 | Tit For 2 Tats 55 %, Cooperator 45 % |
| ruido | R3 | 22 % | 86 % | +1,0 → +1,0 | Tit For 2 Tats 65 %, GTFT: 0,33 33 % |
| fim | R1 | 43 % | 75 % | — | Evolved ANN 30 %, Omega TFT: 3, 8 23 %, Evolved ANN 5 18 %, Suspicious Tit For Tat 14 %, Prober 3 8 % (+2) |
| fim | R4 | 43 % | 100 % | +1,0 → +1,0 | Cooperator 7 %, Level Punisher 6 %, Tit For 2 Tats 6 %, GTFT: 0,33 5 %, Revised Downing 5 % (+16) |
| fim | R5 | 43 % | 100 % | -69,5 → +1,0 | Cooperator 7 %, Level Punisher 6 %, Tit For 2 Tats 6 %, GTFT: 0,33 5 %, Revised Downing 5 % (+16) |
| fim | R2 | 43 % | 100 % | +1,0 → +1,0 | Omega TFT: 3, 8 6 %, Evolved ANN 5 %, GTFT: 0,33 5 %, Tit For Tat 5 %, Evolved FSM 6 5 % (+16) |
| fim | R3 | 43 % | 100 % | +1,0 → +1,0 | Omega TFT: 3, 8 7 %, Evolved ANN 6 %, Evolved FSM 6 6 %, Tit For Tat 6 %, Evolved FSM 16 Noise 05 6 % (+16) |
| efemera | R1 | 39 % | 0 % | — | UsuallyDefects 8 %, Tricky Defector 8 %, Ripoff 8 %, Raider 8 %, Prober 3 8 % (+8) |
| efemera | R4 | 39 % | 100 % | +1,0 → +1,0 | Revised Downing 4 %, PSO Gambler Mem1 4 %, PSO Gambler 2_2_2 4 %, PSO Gambler 1_1_1 4 %, Omega TFT: 3, 8 4 % (+18) |
| efemera | R5 | 39 % | 100 % | -74,5 → +1,0 | Revised Downing 4 %, PSO Gambler Mem1 4 %, PSO Gambler 2_2_2 4 %, PSO Gambler 1_1_1 4 %, Omega TFT: 3, 8 4 % (+18) |
| efemera | R2 | 39 % | 100 % | +1,0 → +1,0 | Revised Downing 4 %, PSO Gambler Mem1 4 %, PSO Gambler 2_2_2 4 %, PSO Gambler 1_1_1 4 %, Omega TFT: 3, 8 4 % (+18) |
| efemera | R3 | 39 % | 0 % | +1,0 → +1,0 | UsuallyDefects 8 %, Tricky Defector 8 %, Ripoff 8 %, Raider 8 %, Prober 3 8 % (+8) |
