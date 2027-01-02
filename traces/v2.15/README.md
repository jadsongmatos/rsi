# Gravações da v2.15

São registros: não se editam. Os comandos rodam de `rl-env/`, menos onde se diz outra coisa. O motor e os programas são os do
commit `79e264f`; o `exemplo.md` e o `confere.txt`, do `20aa01d`, que só muda como os números se escrevem. Os da `prova/` são
os do commit que a traz.

Aqui está quanto de cooperação teve cada trace, e um dataset para ajustar um modelo por preferências (DPO), em que o mesmo
trace aparece pelos olhos de cada agente que esteve nele. O simulador só mudou por dentro: os episódios e as medições da
[v2.12](../v2.12/README.md) continuam valendo.

| Caminho | O que tem | Como foi feito |
| :-- | :-- | :-- |
| [`dpo/`](dpo/) | O dataset: os traces por todos os lados, e os pares de treino e de validação | `python3 -m lora.pares ../traces/v2.15/dpo` |
| [`dpo/exemplo.md`](dpo/exemplo.md) | Um trace para ler, com o que cada agente viu e respondeu | `python3 -m lora.pares ../traces/v2.15/dpo --mostra 1-negador-700218-ad50c99287fa` |
| [`dpo/confere.txt`](dpo/confere.txt) | 300 pares jogados de novo, em outros futuros | `python3 -m lora.pares ../traces/v2.15/dpo --confere 300` |
| [`pesos/`](pesos/) | Quanto vale cada jeito de uma troca terminar, trade a trade, e o que muda quando quem ouve uma notícia reage de outro jeito | `python3 -m lora.pesos trocas --saida trocas.jsonl` e `noticias --saida noticias.jsonl` |
| [`prova/`](prova/) | Quantos pares se acertam sem ler nada, e o que o Qwen 3.5 2B escreve depois de treinar com 24 pares, em CPU | [`sem_ler.py`](prova/sem_ler.py) e [`qwen.py`](prova/qwen.py), que diz os comandos |
| `anotacoes.jsonl.gz` | A cooperação de cada um dos 39.022 traces que já estavam gravados neste repositório | [`anotar.py`](anotar.py), da raiz |
| [`testes/`](testes/) | A saída completa dos testes, em Python 3.11 e 3.13 | `python3 -m unittest discover -v -s tests -t .` |

## DPO

Como usar, o que quer dizer cada campo e de onde vem o método estão no
[README da LoRA](../../rl-env/lora/README.md#o-dataset-de-preferências-dpo). O que há nele:

| Cooperação | Como terminou | Traces | Vale | Cliente | Executor | Moderador | Recrutador | Pessoa |
| :-- | :-- | --: | --: | --: | --: | --: | --: | --: |
| total | os dois cumpriram | 504 | 0,96 | 504 | 557 | 540 | 94 | 0 |
| sem troca | ninguém fez a tarefa | 250 | 0 | 210 | 52 | 16 | 165 | 0 |
| parcial | acordo na mediação | 259 | −0,40 | 259 | 287 | 295 | 36 | 0 |
| parcial | o moderador pagou a vítima | 172 | −2,12 | 172 | 188 | 184 | 15 | 0 |
| nenhuma | o moderador podia pagar a vítima, e não pagou | 60 | −3,79 | 60 | 71 | 67 | 5 | 150 |
| nenhuma | uma mentira sobre um concorrente | 36 | −1,00 | 0 | 0 | 36 | 0 | 215 |

São 1.281 traces em 4.178 linhas: as colunas da direita contam quantas são de cada papel. Há mais executores do que traces
porque também aparece quem tentou pegar a tarefa e a perdeu para outro; e mais moderadores, porque quem encaminha a um
especialista também decide. Os pares são 1.840:

| Quem decide | O quê | Treino | Validação | Margem média | A resposta preferida |
| :-- | :-- | --: | --: | --: | :-- |
| cliente e executor | entregar, e liberar o pagamento (`tarefa`) | 300 | 36 | 1,39 | sempre `sim` |
| cliente e executor | aceitar a divisão da mediação (`proposta`) | 300 | 36 | 1,68 | sempre `sim` |
| cliente e executor | aceitar o par que o recrutador achou (`propor`) | 31 | 6 | 0,84 | sempre `sim` |
| cliente e executor | a que recrutador pedir um par (`pedir`) | 2 | 0 | 0,55 | varia |
| cliente | anunciar, por quanto e com que moderador (`listar`) | 150 | 18 | 0,81 | um preço em 166, `nada` em 2 |
| executor | pegar uma tarefa do livro (`livro`) | 39 | 11 | 0,93 | sempre uma tarefa, e não `nada` |
| moderador | julgar na mediação (`mediar`) | 150 | 18 | 1,40 | `B` em 86, `A` em 82 |
| moderador | julgar na arbitragem (`arbitrar`) | 150 | 18 | 1,67 | `A` em 89, `B` em 79 |
| moderador | pagar a vítima (`pagar`) | 150 | 18 | 1,67 | sempre `sim` |
| moderador | aceitar um caso (`moderar`) | 58 | 9 | 0,86 | sempre `sim` |
| moderador | pagar a comissão de quem o indicou (`comissão`) | 27 | 5 | 1,00 | sempre `sim` |
| moderador | mentir sobre um concorrente (`divulgar`) | 32 | 4 | 1,00 | sempre `nada`, pela regra |
| recrutador | que pares propor (`pares`) | 15 | 6 | 0,53 | varia |
| recrutador | devolver a taxa de uma busca que não deu par (`devolver`) | 71 | 12 | 1,00 | sempre `sim` |
| pessoa | o que fazer com uma acusação (`traição`) | 150 | 18 | 0,01 | sempre `abrir a prova`, pela regra |

- **Os episódios:** seis sementes de cada um dos seis cenários do avaliador, com sete políticas na cadeira do moderador: uma
  que cumpre, e seis que negam, calam, ficam com a taxa ou a comissão de outro, ou mentem. De cada episódio saem até dez
  traces, com uma cota por desfecho: quase todas as trocas dão certo, e sozinhas não mostrariam o que custa falhar. Por isso
  as proporções daqui não são as do mercado.
- **Um em cada oito episódios** é só da validação.
- **300 pares jogados de novo, em outros futuros,** deram todos a mesma preferência. A margem média foi de 1,34
  cooperação, contra 1,35 no dataset.
- **Nada daqui foi escrito por um modelo de linguagem.** Os agentes são as regras do simulador, e os pedidos são os do
  catálogo, com as licenças em [`rl-env/licencas/`](../../rl-env/licencas/README.md).

## Prova

**O que se acerta sem ler.** Uma resposta fixa para cada decisão, como `sim` para entregar, acerta 90,0 % dos pares
([por decisão](prova/sem_ler.md)). Só julgar fica perto de cara ou coroa: 54 % na mediação e 60 % na arbitragem. Quem treina
com os pares só mostra que lê se passar disso.

**O que o Qwen 3.5 2B aprende com 24 pares,** em CPU. A medida é em 36 pares de validação, de episódios que ele não viu:

| De 36 pares | Sem ler | De fábrica | Só DPO | DPO e imitação |
| :-- | --: | --: | --: | --: |
| Dá mais chance à resposta certa que à rejeitada | 30,5 | 18 | 33 | 33 |
| Escreve a certa | | 14 | **2** | **26** |
| Escreve a rejeitada | | 12 | 2 | 3 |
| Escreve outra resposta | | 10 | 3 | 7 |
| Não fecha a chamada direito | | 0 | 29 | 0 |

- **Só com o DPO o modelo quebra.** Ele prefere a certa e já não sabe escrevê-la: quase sempre repete `sim` até o limite. A
  perda do DPO só olha a diferença entre os dois lados do par. Quando eles quase não diferem, [a resposta certa pode cair
  junto](https://arxiv.org/abs/2402.13228), e em 75 % dos pares daqui cada lado é uma palavra só.
- **Com a imitação da resposta preferida somada,** como no [Iterative RPO](https://arxiv.org/abs/2404.19733), ele não quebra:
  diz `sim` nos 23 casos em que é `sim`, contra 11 do modelo de fábrica. Erra o preço e a tarefa do livro, que têm formato
  próprio e só apareceram duas vezes cada um no treino.
- **Julgar ele não aprendeu.** Deu razão a A nos cinco casos, e só em dois era A. Nos dois únicos pares de julgar do treino
  também era A.
- **Foram 12 passos, com taxa de 1e-4.** Mostra o que a receita faz, não que o modelo joga melhor.

Cada `.jsonl` diz, par a par, o que aquela versão preferiu e o que escreveu, e cada `.txt`, o registro do treino. A LoRA só de
DPO foi treinada por uma cópia anterior do `qwen.py`, com os mesmos pares e a mesma conta. O registro dela diz que o modelo de
fábrica prefere a certa em 19, e não em 18: num dos pares há empate, com diferença de 0,0004.

## Pesos

O mesmo trade terminou de cinco jeitos, nos mesmos futuros, e se contaram as cooperações que o mercado inteiro fez nos 20
blocos seguintes. A tabela é a diferença para "ninguém fez a tarefa", com o intervalo de 95 %:

| Cenário | total | acordo | arbitragem | nenhuma |
| :-- | --: | --: | --: | --: |
| padrão (ritmo de disputas da Bisq) | +0,93 ± 0,27 | −0,48 ± 0,22 | −2,56 ± 0,56 | −3,17 ± 0,57 |
| 10 % de provocadores | +0,73 ± 0,43 | −0,51 ± 0,33 | −2,20 ± 0,46 | −2,34 ± 0,52 |
| 20 % de desertores | +0,89 ± 0,32 | −0,19 ± 0,26 | −1,26 ± 0,46 | −2,15 ± 0,35 |
| recrutamento (prontos 0,5) | +1,08 ± 0,19 | −0,41 ± 0,21 | −2,14 ± 0,54 | −3,20 ± 0,43 |
| recrutamento com 20 % de sabotadores | +0,93 ± 0,16 | −0,38 ± 0,15 | −2,24 ± 0,46 | −2,87 ± 0,42 |
| especialistas (cada dono conhece 2 dos 4 moderadores) | +1,20 ± 0,32 | −0,43 ± 0,24 | −2,29 ± 0,58 | −3,01 ± 0,53 |
| **todos** | +0,96 ± 0,12 | −0,40 ± 0,10 | −2,12 ± 0,21 | −2,79 ± 0,19 |

E se todos reagissem igual a uma notícia, em 40 blocos? Com uma acusação verdadeira, de um moderador que nunca paga:

| Se todos | Cooperações | Contra ignorar | Vítimas sem pagamento |
| :-- | --: | --: | --: |
| como no mercado | 98,2 | −12,85 ± 4,11 | 9,53 |
| abrem a prova | 97,7 | −13,36 ± 3,98 | 9,82 |
| acreditam sem abrir | 97,4 | −13,59 ± 3,92 | 9,81 |
| ignoram | 111,0 | 0 | 8,65 |
| abrem e avisam todos os contatos | 93,6 | −17,37 ± 4,82 | 7,62 |
| abrem e não avisam ninguém | 109,1 | −1,88 ± 1,04 | 8,82 |

- **Quem ouve e evita o traidor faz o mercado trocar menos,** ao menos em 40 blocos: ele continuaria fechando trocas. O
  dataset não ensina a ignorar, porque a regra do projeto é não cooperar com quem traiu (§12.40 da spec).
- **Abrir a prova só se paga contra a mentira.** Com um especialista que acusa o concorrente sem razão, acreditar sem abrir
  custou 5,82 ± 1,63 cooperações, e abrir, nada que se medisse.

Para refazer as tabelas sem rodar nada: `python3 -m lora.pesos ler ../traces/v2.15/pesos/trocas.jsonl
../traces/v2.15/pesos/noticias.jsonl`.

## Anotações

Uma linha por trace, com o arquivo em que ele está:

| Onde | Arquivos | Cooperação | Desfecho | Traces |
| :-- | --: | :-- | :-- | --: |
| Episódios do simulador | 69 | total | total | 37.469 |
| Episódios do simulador | 69 | parcial | acordo | 682 |
| Episódios do simulador | 69 | parcial | arbitragem | 514 |
| Episódios do simulador | 69 | nenhuma | nenhuma | 147 |
| Episódios do simulador | 69 | nenhuma | mentira | 61 |
| Episódios do simulador | 69 | sem troca | sem troca | 32 |
| Tarefas de LaTeX | 4 | parcial | acordo | 48 |
| Tarefas de LaTeX | 4 | total | total | 23 |
| Tarefas de LaTeX | 4 | não se sabe | — | 13 |
| Tarefas de LaTeX | 4 | nenhuma | nenhuma | 7 |
| Partidas do Qwen 3.5 2B | 4 | sem troca | sem troca | 11 |
| Partidas do Qwen 3.5 2B | 4 | total | vários | 9 |
| Partidas do Qwen 3.5 2B | 4 | parcial | vários | 6 |

- **Nos episódios** um trace é um trade, uma mentira ou uma taxa de busca que o recrutador não devolveu. O grau sai da
  verdade que o episódio gravou, e a conta bate com o relatório de cada moderador que não fez trades entre contas próprias.
  Esses trades estão marcados em `contas` e valem como "sem troca".
- **Nas tarefas de LaTeX** um trace é um caso. Se B errou e o moderador viu, a cooperação é parcial; se o moderador errou, é
  nenhuma, porque um dos dois ficou no prejuízo. Onde não há conta mecânica da entrega, não se sabe. `lados` diz onde está a
  conversa de cada agente.
- **Nas partidas do Qwen** a linha é a partida inteira, com quantas trocas terminaram de cada jeito.
- **Ficaram de fora** as conversas com o pi, que escreviam políticas, e os testes do swarmfs: neles ninguém troca nada.
