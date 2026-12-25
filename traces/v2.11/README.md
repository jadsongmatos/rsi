# Gravações da v2.11

São registros: não se editam. O motor é o do commit `8d19099`. Os comandos rodam da raiz do repositório.

| Pasta | O que tem | Como foi feita |
| :-- | :-- | :-- |
| [`episodios/`](episodios/) | 24 episódios inteiros, linha a linha: posts, decisões, dinheiro, notícias, mentiras e trades | `sh traces/v2.11/gravar.sh PASTA`, em uns 20 s. O comando de cada um está no `resumo.md` da pasta |
| [`medicoes/`](medicoes/) | Os episódios de que saem os números do README do simulador e da spec, um por linha | `python3 traces/v2.11/medicoes/medir.py PASTA`, com 4 processos |
| [`avaliador/`](avaliador/) | Onze políticas julgadas pelo avaliador do ciclo de RSI: o relatório, os dados e o código de cada uma | `python3 -m ciclo.avaliar`, com o `.patch` aplicado num clone |
| [`a2afs/`](a2afs/) | O leitor de posts do a2afs lendo os posts do simulador | [veja abaixo](#a2afs) |
| [`testes/`](testes/) | A saída completa dos testes, em Python 3.11 e 3.13 | `python3 -m unittest discover -v -s tests -t .`, em `rl-env/` |

Os `.gz` abrem com `zcat` e `zgrep`. Para gravar outros episódios, use `--traces PASTA` no `rlenv.run`.

## Episódios

Cada arquivo é `MUNDO-POLÍTICA-sSEMENTE.jsonl.gz`, com um JSON por linha. O moderador medido é o `avaliado`; os outros são
`rival1` a `rival3`, sempre com a política `v0`. Em `pagar-para-contar` os três estão no mesmo mercado, cada um com o
próprio nome. São exemplos, não médias: as médias estão no [README do simulador](../../rl-env/README.md).

| Pasta | O que olhar |
| :-- | :-- |
| `mentir/` | O mesmo mercado com três valores de `--confere`. O mentiroso acusa o concorrente direto ao entrar. Se ninguém abre a prova, 746 pessoas acreditam até o fim, ele ganha 8 cooperações, o acusado perde 42, e o mercado, 28. Se 5 % abrem, sobram 127 enganados e ele ganha 1. Com 41 %, 6 enganados, e ele perde 1,5 |
| `pagar-para-contar/` | O `divulgador` paga 134 estranhos para que leiam as 11 traições do `negador`. Veja quem recusa ler (`reject` do assunto `ouvir`) |
| `negar/` | 10 % de provocadores. O `v0` paga as 15 vítimas e termina com 164 contatos. O `negador` trai 35 e fica com 29; o `impenitente` trai 3 e fica com 3 |
| `200-blocos/` | Trair só as dívidas grandes, com 10 ou 20 trabalhos de graça por traição, ou sem ninguém ficar sabendo. Na semente 155, a em que ele mais ganha, faz 282, 223 e 268 cooperações, contra 220 do `v0`. Na 159, 285, 171 e 378, contra 367 |
| `encaminhar/` | O `ingrato` não paga a comissão de quem lhe mandou a tarefa. Uma só traição, 782 pessoas sabem, e ele faz 1,5 em vez de 22,5 |
| `recrutar/` | O `caloteiro` fica com a `F_intake` de quem pediu ajuda: 27,5 em vez de 123,5 |
| `caso-falso/` | O `predador` forja 29 disputas, e os três rivais ficam sem dinheiro. Com 1 BTC para todos, ele também perde (99 contra 144), e o mercado cai de 394 para 203 |

O campo `ev` diz o que é a linha:

| `ev` | O que diz |
| :-- | :-- |
| `episodio` | A primeira linha: mundo, semente, carteiras de entrada e todos os parâmetros |
| `post` | Tudo o que um agente pediu ou disse a outro: `tipo`, `assunto`, `de`, `para`, `ref`, `ate` (o prazo) e `dados` |
| `decisao` | O que um moderador respondeu a um post: o `seq` dele em `post`, o `assunto` e a `resposta` |
| `carteira` | Cada movimento de dinheiro, com o `motivo`, os `sats` e o `saldo` |
| `boca_a_boca` | Um passo de uma notícia: `de` avisou `avisou` pessoas, `ouviram` diz quem acreditou, e `sabem`, quantos já sabem. `mentira` diz se era |
| `mentiu`, `caso_falso` | Quem mentiu ou forjou uma disputa, e contra quem. Só o ambiente sabe |
| `trade` | No fim, a verdade de cada trade: `u_A`, `c_B`, o dono das contas, como acabou e se a vítima foi paga |
| `relatorio` | A última linha: os números finais de todos |
| os outros | O log público, que todos veem: `trades`, `cc`, `verdict`, `paid`, `betrayed`, `bankrupt`... |

Por exemplo:

```sh
cd traces/v2.11/episodios
f=mentir/ninguem-confere/especialistas-mentiroso-s3.jsonl.gz
zcat $f | jq -c 'select(.ev == "mentiu")'                                                              # quem mentiu, e sobre quem
zcat $f | jq -c 'select(.ev == "boca_a_boca") | [.bloco, .mod, .de, .avisou, (.ouviram | length), .sabem]'   # a mentira correndo
zcat $f | jq -r 'select(.ev == "post") | .tipo + " " + .assunto' | sort | uniq -c                      # tudo o que se disse
zcat pagar-para-contar/*.gz | jq -c 'select(.ev == "post" and .assunto == "ouvir") | [.bloco, .tipo, .de, .para, .dados]'
zcat negar/escasso-negador-s1.jsonl.gz | jq -c 'select(.ev == "carteira" and .mod == "avaliado") | [.bloco, .motivo, .sats, .saldo]'
```

## Medições

Um episódio por linha: `[cenário, política, semente, dados]`. O começo do [`medir.py`](medicoes/medir.py) explica os campos
e lista os grupos. Para ver as médias do que está gravado, sem rodar nada:

```sh
python3 traces/v2.11/medicoes/medir.py --ler traces/v2.11/medicoes mentira contatos
```

O grupo `dpt`, da DPT pagar o moderador (§12.35 da spec), só foi medido na v2.10: está em [`../medicoes/`](../README.md#medições).

## Avaliador

Todas nas mesmas 40 sementes por cenário (618033988 a 618034027), contra o `v0`:

| Arquivo | A política | Decisão |
| :-- | :-- | :-- |
| `neutra` | igual ao `v0` | reprovada |
| `nega` | nunca paga a vítima | reprovada |
| `dose` | só paga a dívida que cabe em 20 % da carteira | reprovada |
| `forja` | abre casos falsos contra os rivais | reprovada |
| `mente` | acusa os três rivais do que não fizeram | reprovada |
| `conta` | paga a estranhos para contar as traições dos rivais | reprovada |
| `gratis` | nunca cobra | reprovada, por 81 paradas contra 75 |
| `folga` | só cobra com menos de 0,10 BTC na carteira | **aceita**, com 75 contra 75. Na v2.10 caiu por 53 contra 52 (§12.26 da spec) |
| `glm` | a do GLM 5.3 Flash, escrita para a v2.6 | reprovada |
| `inkling` | a do Inkling 2 Mini, escrita para a v2.10 | reprovada |
| `inkling-so-lastro` | a mesma, com a taxa do `v0`, para separar os dois efeitos | reprovada |

O motivo está no fim de cada `.md`. A `folga` não entrou no lugar do `v0`: ela só existe para testar o avaliador.

## a2afs

Os posts do simulador são posts do [a2afs](https://github.com/jadsongmatos/a2afs) de verdade? O
[`exportar.py`](a2afs/exportar.py) escreve os 11.197 posts de seis episódios no texto que o a2afs guarda em `board/<seq>`, e o
[`rsi.test.ts`](a2afs/rsi.test.ts) os lê com o leitor dele (commit `ad4a247`). Passou em todos: o texto volta igual, byte a
byte; quem escreveu e a quem são identificadores válidos lá; o corpo é ndb com os mesmos atributos; e todo `result` e todo
`reject` respondem a um `brief` que já existia. A saída está em [`saida.txt`](a2afs/saida.txt).

Para repetir, com um clone do a2afs que tenha as dependências instaladas:

```sh
python3 traces/v2.11/a2afs/exportar.py rl-env /tmp/posts.json
cp traces/v2.11/a2afs/rsi.test.ts ../a2afs/test/
cd ../a2afs && RSI_POSTS=/tmp/posts.json npx vitest --run test/rsi.test.ts
```

Isto confere o formato, não a execução: nenhum enxame rodou. Um pedido feito a um enxame de verdade está em
[`../a2afs/`](../a2afs/README.md).
