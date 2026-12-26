# Gravações da v2.12

São registros: não se editam. O motor é o do commit `86e83bc`. Os comandos rodam da raiz do repositório.

| Pasta | O que tem | Como foi feita |
| :-- | :-- | :-- |
| [`episodios/`](episodios/) | 19 episódios inteiros, linha a linha: posts, decisões, dinheiro, notícias e trades | `sh traces/v2.12/gravar.sh PASTA`, em uns 30 s. O comando de cada um está no `resumo.md` da pasta |
| [`medicoes/`](medicoes/) | Os episódios de que saem os números do README do simulador e da spec, um por linha | `python3 traces/v2.12/medicoes/medir.py PASTA`, com 4 processos |
| [`avaliador/`](avaliador/) | Onze políticas em código, julgadas pelo avaliador: o relatório, os dados e o código de cada uma | `python3 -m ciclo.avaliar`, com o `.patch` aplicado num clone |
| [`lora/`](lora/) | A prova do treino com o Qwen 3.5 2B de verdade, em CPU: as conversas inteiras, os passos e as notas | [veja abaixo](#lora) |
| [`testes/`](testes/) | A saída completa dos testes, em Python 3.11 e 3.13 | `python3 -m unittest discover -v -s tests -t .`, em `rl-env/` |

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

## LoRA

A prova de que o treino funciona com o Qwen 3.5 2B de verdade, em quatro núcleos e sem placa. Não é um treino: são poucas
partidas, quase todas curtas, e dois passos de reforço. Cada pasta tem o `rodada.json` (argumentos, versões e hora), o
`passos.json` (perda, gradiente e notas de cada passo) e, quando o modelo joga, o `episodios.jsonl`, com a conversa
inteira de cada partida. Os adaptadores, de 67 MB, não estão aqui. Os comandos rodam de `rl-env/`, com
[`requirements.txt`](../../rl-env/lora/requirements.txt) instalado, e começam por `python3 -m lora.treinar`:

| Pasta | Comando | O que olhar |
| :-- | :-- | :-- |
| `f0/` | `--saida f0 --passos 0 --validar 1 --grupo 6 --blocos 4 --turnos 6` | O modelo de fábrica: nenhuma cooperação em seis partidas |
| `comeco/` | `--saida comeco --imitar 16 --blocos 4 --turnos 6`, com os seis cenários | A perda, de 0,27 no primeiro exemplo a entre 0,05 e 0,13 nos últimos quatro |
| `p0/` | o de `f0/`, com `--saida p0 --de comeco` | As mesmas seis partidas depois de imitar: 3,25 cooperações em média, contra 4,58 do `v0`, e nenhuma resposta inválida |
| `r1/` | `--saida r1 --de comeco --passos 2 --grupo 4 --blocos 4 --turnos 6` | O reforço: notas 6, 8, 7 e 6 no primeiro passo e 0, 0, 0 e 1 no segundo |
| `comeco2/` | `--saida comeco2 --imitar 12 --blocos 10 --turnos 20` | A imitação só com os cenários que têm mais disputas, o que passou a ser o padrão |
| `p2/` | o de `f0/`, com `--saida p2 --de comeco2` | As mesmas seis partidas com ela: 3,17 cooperações em média, e uma resposta sem sentido em 31 |
| `m1/` e `m2/` | `--imitar 1` só com o cenário padrão, e só com o de especialistas | Um passo com uma partida inteira, de 3.725 e de 8.017 tokens: a memória está no `saida.txt`. O tempo de `m2` e o de `comeco2` não valem, porque outros testes rodavam ao lado |

O [`julga.py`](lora/julga.py) pergunta a cada versão o que ela responderia em 12 partidas que nenhuma imitou, e o
[`julgamentos.json`](lora/julgamentos.json) tem cada resposta. Com disputas, dá razão a quem tem em 12 de 13 casos; sem, em
11; de fábrica, em 10. O [`saida.txt`](lora/saida.txt) tem o resumo dele, e o tempo e o pico de memória de cada etapa.

```sh
python3 ../traces/v2.12/lora/julga.py julgamentos.json imitou-calmos=comeco imitou-disputas=comeco2
```

O [`memoria.txt`](lora/memoria.txt), feito depois, com o commit `3622ef2` e o [`memoria.py`](lora/memoria.py), diz quanta
memória o treino pede além do modelo: ler um grupo de partidas de uma vez, e um passo com uma partida curta e com a inteira.
A base varia porque o processo guarda o que já usou. Os tempos não valem, porque outros testes rodavam ao lado.

Menos em `comeco2/` e `p2/`, os `rodada.json` dizem o commit `1404540`, porque a pasta `rl-env/lora/` ainda não estava no
git. O código é o que entrou logo depois, menos duas coisas que esta prova fez mudar: os cenários da imitação e a recusa de
reusar uma pasta.
