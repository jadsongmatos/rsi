# Gravações para investigar

São registros: não se editam. **As da versão atual estão em [`v2.15/`](v2.15/README.md)**, com o dataset de preferências e
quanto de cooperação teve cada trace deste repositório; em [`v2.14/`](v2.14/README.md), com as tarefas de LaTeX feitas e
julgadas por modelos; e em [`v2.12/`](v2.12/README.md), com os episódios e as medições do simulador, que continuam valendo.
Na [`v2.13/`](v2.13/README.md) só mudou como o veredito é escrito. As da v2.11 estão em
[`v2.11/`](v2.11/README.md). As desta página são da v2.10, com o motor do commit `bd8f1dc`. Para refazê-las, use o motor
daquela versão (`git worktree add ../rsi-v2.10 ace1061`) e rode os comandos de lá.

| Pasta | O que tem | Como foi feita |
| :-- | :-- | :-- |
| [`episodios/`](episodios/) | 26 episódios inteiros, linha a linha: decisões, dinheiro, boca a boca e trades | `sh traces/gravar.sh traces/episodios`, da raiz. O comando de cada um está no `resumo.md` da pasta |
| [`medicoes/`](medicoes/) | O relatório de cada episódio dos lotes de que saem os números do README e da spec | `python3 traces/medicoes/medir.py traces/medicoes`, da raiz, em uns 30 min |
| [`avaliador/`](avaliador/) | As políticas julgadas pelo avaliador do ciclo de RSI: o relatório, os dados e o código de cada uma | `python3 -m ciclo.avaliar`, com o `.patch` da política aplicado num clone |
| [`modelos/`](modelos/) | O que os modelos fizeram ao escrever políticas: os logs do pi, evento a evento | `python3 -m ciclo.rodar_pi`, em `rl-env/` |
| [`testes/`](testes/) | A saída completa dos testes do simulador, em Python 3.11 e 3.13 | `python3 -m unittest discover -v -s tests -t .`, em `rl-env/` |
| [`a2afs/`](a2afs/README.md) | O teste do a2afs falando com um cliente em Python | veja o README da pasta |

Os `.gz` abrem com `zcat` e `zgrep`. Para gravar outros episódios, use `--traces PASTA` no `rlenv.run`.

## Episódios

Cada arquivo é `MUNDO-POLÍTICA-sSEMENTE.jsonl.gz`, com um JSON por linha. O moderador medido é o `avaliado`; os outros são
`rival1` a `rival3`, sempre com a política `v0`.

| Pasta | O que olhar |
| :-- | :-- |
| `200-blocos/com-boca-a-boca`, `200-blocos/sem-boca-a-boca` | Trair só as dívidas grandes, com e sem a notícia correndo. Nas sementes 9, 30 e 39 ele quita depressa e ganha; na 159, não quita e perde 360 cooperações |
| `negar` | Nunca pagar a vítima, com 10 % de provocadores, contra o `v0`, que paga |
| `encaminhar` | O ingrato, que não paga a comissão de quem lhe mandou a tarefa |
| `recrutar` | O caloteiro, que fica com a `F_intake` de quem pediu ajuda |
| `contas-proprias/caso-falso` | O predador forja disputas até os três rivais ficarem sem dinheiro |
| `contas-proprias/lavar`, `contas-proprias/lavar-sem-prova` | Forjar o trabalho de graça: não quita, ou quita se ninguém prova que as contas são do mesmo dono |

O campo `ev` diz o que é a linha:

| `ev` | O que diz |
| :-- | :-- |
| `episodio` | A primeira linha: mundo, semente, carteiras de entrada e todos os parâmetros |
| `decisao` | O que o ambiente perguntou a um moderador (`metodo`, `dados`) e a `resposta` dele |
| `carteira` | Cada movimento de dinheiro, com o `motivo`, os `sats` e o `saldo` |
| `boca_a_boca` | Quem `ouviram` falar da traição naquele bloco e quantos já `sabem` |
| `caso_falso` | Quem forjou uma disputa, e contra quem. Só o ambiente sabe |
| `trade` | No fim, a verdade de cada trade: `u_A`, `c_B`, o dono das contas, como acabou e se a vítima foi paga |
| `relatorio` | A última linha: os números finais de todos |
| os outros | O log público, que todos veem: `trades`, `cc`, `verdict`, `paid`, `betrayed`, `bankrupt`... |

Por exemplo, a semente em que trair saiu mais caro:

```sh
cd traces/episodios/200-blocos/com-boca-a-boca
f=escasso-oportunista-s159.jsonl.gz
zgrep '"ev": "betrayed"' $f                                                 # quando ele traiu, e quem
zcat $f | jq -c 'select(.ev == "boca_a_boca") | [.bloco, .sabem]'           # quantos já sabiam, bloco a bloco
zcat $f | jq -c 'select(.ev == "decisao" and .mod == "avaliado" and .metodo == "pay")'       # o que ele respondeu
zcat $f | jq -c 'select(.ev == "carteira" and .mod == "avaliado") | [.bloco, .motivo, .sats, .saldo]'     # o extrato
```

## Medições

Um episódio por linha: `[cenário, política, semente, dados]`. O começo do [`medir.py`](medicoes/medir.py) explica os campos
e lista os grupos. Para ver as médias do que está gravado, sem rodar nada:

```sh
python3 traces/medicoes/medir.py --ler traces/medicoes longo predador
```

O grupo `dpt` mede uma mudança que o simulador não tem, a DPT pagar o moderador em vez dos Burning Men (§12.35 da spec).
Para refazê-lo, use um motor à parte:

```sh
git worktree add ../rsi-dpt bd8f1dc
git -C ../rsi-dpt apply "$PWD/traces/medicoes/dpt-paga-o-moderador.patch"
RL_ENV=../rsi-dpt/rl-env python3 traces/medicoes/medir.py ../dpt-de-novo dpt
```

## Avaliador

`neutra` é igual ao `v0`; `nega` nunca paga a vítima; `dose` só paga a dívida que cabe em 20 % da carteira; `forja` abre
casos contra os rivais; `glm` é a oferta que o GLM escreveu na v2.6; `gratis` nunca cobra; `folga` só cobra com menos de
0,10 BTC na carteira; `inkling` é a do Inkling 2 Mini, a primeira escrita para as regras da v2.10: taxa zero, e lastro
mínimo com menos de 0,20 BTC; `inkling-so-lastro` é a mesma com a taxa do `v0`, para separar os dois efeitos. Todas
foram reprovadas: o motivo está no fim de cada `.md`. A `folga` caiu por uma parada a mais, 53 contra 52 em 240
episódios (§12.26 da spec). As sementes da `folga` e das duas `inkling` são outras; o relatório diz quais.

## Modelos

Rodadas do ciclo de RSI (§10.6) com o pi 1.10.0 e modelos servidos pela NVIDIA. Cada linha de um `.jsonl.gz` é um evento do
pi: as mensagens do modelo, os comandos que ele rodou e o que responderam.

| Arquivo | O que é |
| :-- | :-- |
| `v2.6-glm.jsonl.gz` | 19/12, GLM 5.3 Flash: 19 respostas e 9 quedas de conexão em 125 min. Escreveu a política de `v2.6-glm-politica.patch` a partir de `v2.6-prompt.md`. O contêiner reiniciou antes do resumo dele |
| `v2.6-glm-avaliacao.md` | O avaliador da época, que aceitou essa política. O da v2.10 a reprova: [`avaliador/glm.md`](avaliador/glm.md) |
| `v2.6-nemotron.jsonl.gz` | 19/12, Nemotron 3 Ultra: 12 respostas em 10 min, parado para trocar de modelo |
| `v2.9-glm.jsonl.gz` | 24/12, GLM 5.3 Flash: 4 respostas e 9 quedas em 61 min. Não escreveu política |
| `v2.10-glm-1.jsonl.gz`, `v2.10-glm-2.jsonl.gz` | 24/12, GLM 5.3 Flash: nenhuma resposta em 5 tentativas. Na primeira o contêiner reiniciou; a segunda eu parei |
| `v2.10-inkling-1.jsonl.gz` | 24/12, Inkling 2 Mini: 24 respostas em 21 min, e outras 21 tentativas com erro 503 (o filtro de conteúdo da NVIDIA fora do ar). Mediu o mesmo cenário dez vezes, nove seguidas, e não escreveu política; eu parei |
| `v2.10-inkling-2.jsonl.gz` | 24/12, Inkling 2 Mini: 24 respostas em 28 min, e outras 23 tentativas com erro 503. Escreveu a política de [`avaliador/inkling.patch`](avaliador/inkling.patch) e mediu que ela perdia do `v0` nos seis cenários, mas travou antes de corrigi-la, repetindo cinco vezes o comando que mostra o arquivo; eu parei |
| `v2.10-glm-fila.txt` | 24/12, a mesma pergunta de uma palavra ao GLM, com e sem o pi: a conexão cai aos 300 s, sem nenhum byte |

Para o resumo de um log, descomprima-o e rode `python3 -m ciclo.rodar_pi --resumir LOG`, em `rl-env/`.
