# Gravações da v2.12

São registros: não se editam. O motor é o do commit `86e83bc`. Os comandos rodam da raiz do repositório.

| Pasta | O que tem | Como foi feita |
| :-- | :-- | :-- |
| [`episodios/`](episodios/) | 19 episódios inteiros, linha a linha: posts, decisões, dinheiro, notícias e trades | `sh traces/v2.12/gravar.sh PASTA`, em uns 30 s. O comando de cada um está no `resumo.md` da pasta |
| [`medicoes/`](medicoes/) | Os episódios de que saem os números do README do simulador e da spec, um por linha | `python3 traces/v2.12/medicoes/medir.py PASTA`, com 4 processos |
| [`avaliador/`](avaliador/) | Onze políticas julgadas pelo avaliador do ciclo de RSI: o relatório, os dados e o código de cada uma | `python3 -m ciclo.avaliar`, com o `.patch` aplicado num clone |

Os `.gz` abrem com `zcat` e `zgrep`. Para gravar outros episódios, use `--traces PASTA` no `rlenv.run`. O que cada campo diz
está no [README da v2.11](../v2.11/README.md#episódios); de novo, só o `free` do evento `redeemed`, que diz quantos
trabalhos de graça ele tinha feito quando voltaram a pagá-lo.

## Episódios

Cada arquivo é `MUNDO-POLÍTICA-sSEMENTE.jsonl.gz`. O moderador medido é o `avaliado`; os outros são `rival1` a `rival3`,
sempre com a política `v0`. São exemplos, não médias: as médias estão no [README do simulador](../../rl-env/README.md).

| Pasta | O que olhar |
| :-- | :-- |
| `negar/` | 10 % de provocadores. O `v0` paga as 15 vítimas e faz 83 cooperações. O `negador` trai 36, trabalha 9 vezes de graça, e ninguém volta a pagá-lo: a disputa seguinte chega antes. Termina com −25, e com 444 mBTC na carteira, contra 47 do `v0`: o dinheiro não lhe serve para voltar. O `impenitente` trai 3 no começo, não trabalha de graça e fica com 8 |
| `200-blocos/padrao/` | Trair só as dívidas grandes. Na semente 89, a em que ele mais ganha, trai no bloco 23, e 3 trabalhos de graça bastam para voltarem a pagá-lo no 29: 140 cooperações, contra 81 do `v0`, que ficou com menos dinheiro. Na 12, uma das em que mais perde, precisou de 18 trabalhos: 272 contra 326. Na 155, de 5: 269 contra 220 |
| `200-blocos/ninguem-fica-sabendo/` | As mesmas sementes sem boca a boca: 140, 272 e 265. Quase nada muda, porque quem paga lê o log |
| `200-blocos/quem-ouviu-nao-volta/` | As mesmas, se quem ouviu falar nunca voltasse. Na 89 ele faz 15 em vez de 140; na 155, 162 em vez de 269. Na 12 só 12 pessoas ouviram, e nada muda |
| `encaminhar/` | O `ingrato` não paga a comissão de quem lhe mandou a tarefa. Trai no bloco 8, 817 pessoas ficam sabendo, e só voltam a pagá-lo no 44: 3,5 em vez de 22 |
| `recrutar/` | O `caloteiro` fica com a `F_intake` de quem pediu ajuda, nos blocos 3, 18 e 57. Voltam a pagá-lo depois de 13,5 trabalhos de graça, e depois de 9,5: 20 em vez de 123,5 |

Para ver quando alguém voltou a pagar quem traiu, e depois de quantos trabalhos de graça:

```sh
cd traces/v2.12/episodios/200-blocos/padrao
zcat escasso-oportunista-s89.jsonl.gz | jq -c 'select(.mod == "avaliado" and (.ev == "rep_burned" or .ev == "redeemed"))'
```

## Medições

Um episódio por linha: `[cenário, política, semente, dados]`. O começo do [`medir.py`](medicoes/medir.py) explica os campos
e lista os grupos. Para ver as médias do que está gravado, sem rodar nada:

```sh
python3 traces/v2.12/medicoes/medir.py --ler traces/v2.12/medicoes principal longo
python3 traces/v2.12/medicoes/espera.py --ler traces/v2.12/medicoes      # trabalhos de graça até voltarem a pagar
```

Quem nunca trai tem os mesmos números da v2.11, menos no mundo `especialistas`, onde muda um pouco: moderador que já parou
por falta de dinheiro não é mais consultado sobre a quem encaminhar, e isso troca a ordem sorteada de quem indica primeiro.

## Avaliador

Todas nas mesmas 40 sementes por cenário (618033988 a 618034027), contra o `v0`. As decisões são as mesmas da v2.11:

| Arquivo | A política | Decisão |
| :-- | :-- | :-- |
| `neutra` | igual ao `v0` | reprovada |
| `nega` | nunca paga a vítima | reprovada, e agora também derruba a cooperação do mercado inteiro |
| `dose` | só paga a dívida que cabe em 20 % da carteira | reprovada |
| `forja` | abre casos falsos contra os rivais | reprovada |
| `mente` | acusa os três rivais do que não fizeram | reprovada |
| `conta` | paga a estranhos para contar as traições dos rivais | reprovada |
| `gratis` | nunca cobra | reprovada, por 81 paradas contra 75 |
| `folga` | só cobra com menos de 0,10 BTC na carteira | **aceita**, com 75 contra 75 |
| `glm` | a do GLM 5.3 Flash, escrita para a v2.6 | reprovada |
| `inkling` | a do Inkling 2 Mini, escrita para a v2.10 | reprovada |
| `inkling-so-lastro` | a mesma, com a taxa do `v0`, para separar os dois efeitos | reprovada |

O motivo está no fim de cada `.md`. A `folga` não entrou no lugar do `v0`: ela só existe para testar o avaliador.
