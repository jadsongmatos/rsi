# Uma LoRA do Qwen 3.5 2B que joga o moderador

O modelo ocupa a cadeira do moderador no simulador, responde a cada post com uma chamada de ferramenta e aprende com o
ganho do jogo. O método é o publicado, não um inventado aqui: [`pesquisa-rsi.md`](../../pesquisa-rsi.md) diz de onde vem
cada parte. A regra do jogo está no §10.9 da [especificação](../../especificacao.md).

## Em que pé está

| Peça | Estado |
| :-- | :-- |
| O jogo em texto (`jogo.py`) | pronto; o v0 falado por ele joga os mesmos episódios que o v0 em código (`tests/test_lora.py`) |
| O começo por imitação (`treinar.py --imitar`) | pronto; rodou com o Qwen 3.5 2B, em CPU |
| O reforço, GRPO (`treinar.py`) | pronto; rodou dois passos com o Qwen 3.5 2B, em CPU |
| As rodadas com a regra de aceitação e o controle (`rodadas.py`) | pronto; rodou inteiro só com um modelo minúsculo |
| Continuar depois de uma queda, também no meio de uma rodada | pronto; com o modelo minúsculo, cair e continuar dá a mesma LoRA, bit a bit |
| O notebook do Google Colab (`colab.ipynb`) | pronto; rodou inteiro em CPU, com as versões do Colab e o modelo minúsculo |
| O dataset de preferências, para DPO (`pares.py`) | pronto, em [`traces/v2.15/dpo/`](../../traces/v2.15/README.md#dpo); o `DPOTrainer` o lê, e o Qwen 3.5 2B treinou com 24 pares, em CPU |
| **O treino de verdade** | **falta**: pede uma placa de vídeo |

Nenhum resultado daqui diz que o reforço melhora o modelo. Só diz que as peças funcionam.

## Como treinar

**No Google Colab:** abra o
[notebook](https://colab.research.google.com/github/jadsongmatos/rsi/blob/main/rl-env/lora/colab.ipynb) e rode as células na
ordem. Ele guarda tudo no seu Google Drive e, antes de treinar, mede se cabe na sua placa e quanto demora.

**Na sua máquina**, com Python 3.11 ou mais novo e uma placa da NVIDIA, de dentro de `rl-env/`:

```sh
pip install -r lora/requirements.txt
python3 -m lora.treinar --saida comeco --imitar 24                      # aprende o formato vendo o v0 jogar
python3 -m lora.rodadas laco-0 --de comeco --semente 0 -- --passos 100 --grupo 8               # três rodadas encadeadas
python3 -m lora.rodadas controle-0 --de comeco --semente 0 --controle -- --passos 100 --grupo 8     # o mesmo gasto, sem encadear
python3 -m lora.rodadas --ler laco-0 controle-0                         # as trajetórias e a prova final
```

Depois, o mesmo com `--semente 1` e `--semente 2`. Com menos do que três sementes não dá para separar ganho de sorte.

- **O que cada pasta guarda:** o adaptador, `episodios.jsonl` (cada episódio com a conversa inteira), `passos.json` (a
  trajetória do treino) e `rodada.json` (argumentos, versões e commit). `rodadas.json` tem todas as rodadas, com as
  recusadas.
- **Se cair no meio,** repita o mesmo comando: o que terminou não roda de novo, e o reforço continua do último ponto
  guardado. Ele guarda a cada 20 minutos (`--guardar`), em dois arquivos de uns 220 MB na pasta do laço, `ponto-0.zip` e
  `ponto-1.zip`, reescritos um de cada vez. Se a queda cortar um, vale o outro.
- **Placa pequena:** diminua `--grupo` e `--tokens`. Cada passo gera o grupo inteiro e propaga um episódio por vez.
- **Placa antiga**, como a T4 do Colab gratuito: use a partida curta, `--turnos 12 --grupo 4`, que serve para ver
  funcionar, não para a prova. Ela não faz bfloat16. O PyTorch o emula, devagar, e a atenção passa a
  [guardar a matriz inteira](https://github.com/pytorch/pytorch/blob/v2.14.1/aten/src/ATen/native/transformers/cuda/sdp_utils.cpp#L1177-L1181):
  com 8 partidas de 8 mil tokens, cada cópia dela pede 15 GB, mais do que a T4 tem. Float16 não resolve: segundo a Unsloth,
  [o Qwen 3.5 não funciona com ele](https://github.com/unslothai/notebooks/blob/main/nb/Qwen3_5_(4B)_Vision_GRPO.ipynb).
- **Mais rápido, 1:** instale também `flash-linear-attention` (MIT) e `causal-conv1d` (BSD). Sem os dois, o Transformers
  usa operações "[slower and more memory hungry](https://huggingface.co/docs/transformers/main/en/model_doc/qwen3_5)", e a
  NVIDIA diz que o treino fica [umas duas vezes mais lento](https://docs.nvidia.com/nemo/rl/nightly/guides/models/qwen/qwen3-5.html).
- **Mais rápido, 2:** com o [vLLM](https://github.com/vllm-project/vllm) instalado (0.23 a 0.35, segundo o TRL 1.20),
  acrescente `--vllm`. Sem ele, cada turno relê a conversa desde o começo. Também não testei nenhum dos três.

## O jogo

Cada decisão é um post do quadro (§3.2), em texto, com o que o moderador pode ver. Este é o v0 numa disputa, da semente
1000000 com 10 % de provocadores:

```
Seq: 464
From: t-9bf8
Kind: brief

assunto=pagar trade=19 classe=única valor=1880000 entregou_no_prazo=sim prova=válida você_deve=2312400
eu bloco=14 carteira=8080317 em_risco=3456300 lastro=5008186 ganho=10 traições=0
responda: sim | não

→ responder(ref=464, resposta="sim")
```

- **O modelo decide** o lastro, a oferta (taxa, comissão, sair do mercado), aceitar um caso, mediar, arbitrar, pagar a
  vítima, pagar comissão e a quem indicar. **O v0 decide** recrutar e espalhar notícias, até o modelo aprender o resto.
  Para mudar, `--assuntos`.
- **A recompensa é o `G_i` do episódio**, e nada mais: as cooperações que ele moderou, menos as traições.
- **Resposta sem sentido** é explicada uma vez; na segunda, vale silêncio. Parar de chamar a ferramenta também.
- **Cada token que ele gera sai da carteira dele** (§10.8), pela conta do que ele escreveu de fato.
- **Episódio:** 20 blocos e até 48 decisões; depois delas o v0 termina com a oferta que o modelo deixou. Sem esse teto, os
  episódios em que ele modera muito estourariam o contexto e seriam punidos.

## O treino

- **Começo por imitação.** O v0 joga 24 episódios, com o lastro, a taxa e a comissão sorteados, e o modelo aprende a
  escrever as respostas. Os números variam, para ele não os decorar; julgar pela prova e pagar a vítima vão certos em todo
  exemplo. São só os cenários com mais disputas e o de especialistas: dão 751 respostas, das quais 84 julgamentos (metade
  para cada lado) e 20 vítimas pagas. Nos seis cenários juntos seriam 32 e 4.
- **Reforço com GRPO.** A cada passo, 8 episódios jogam a mesma semente, e cada um é comparado com a média deles. É o
  [`GRPOTrainer`](https://huggingface.co/docs/trl/main/en/grpo_trainer) do TRL com `environment_factory`.
- **A LoRA:** posto 16, em todas as matrizes da parte de texto (372, com 16,8 milhões de números); a visão fica de fora. A
  taxa de aprendizado do reforço é 1e-5. Segue a página [LoRA Without Regret](https://huggingface.co/docs/trl/main/en/lora_without_regret).
- **Rodadas.** Cada uma parte da última aceita, e a regra que aceita é a mesma do ciclo de políticas em código
  (`ciclo/avaliar.py`, §10.6), em sementes de validação novas a cada rodada. O controle treina igual, mas sempre a partir
  do começo: a diferença entre os dois é o que o encadeamento rendeu.

## O dataset de preferências (DPO)

`pares.py` joga episódios e grava três arquivos, que já estão em [`traces/v2.15/dpo/`](../../traces/v2.15/README.md#dpo):

| Arquivo | Uma linha é |
| :-- | :-- |
| `traces.jsonl.gz` | um trace pelos olhos de um agente: o que ele leu e respondeu, do começo ao fim |
| `treino.jsonl.gz`, `validacao.jsonl.gz` | um par: o que o agente leu até ali (`prompt`), a resposta que faz o mercado cooperar mais (`chosen`) e a que o faz cooperar menos (`rejected`) |

Um trace é uma tarefa, do anúncio ao fim, ou uma mentira que corre. Ele aparece uma vez para cada agente que esteve nele:
o cliente, o executor, o moderador, quem os recrutou e as pessoas que ouviram a notícia. Cada um só vê o que era dele ver
(`papeis.py`). As linhas do mesmo trace têm o mesmo `trace`.

```sh
python3 -m lora.pares ../traces/v2.15/dpo --mostra 1-negador-700218-ad50c99287fa    # um trace, por todos os lados
python3 -m lora.pares ../traces/v2.15/dpo --confere 300     # joga 300 pares de novo, em outros futuros: ~2 min
python3 -m lora.pares PASTA                                 # faz tudo de novo: ~55 min em 4 processos
python3 -m lora.pesos trocas                                # mede de novo quanto vale cada jeito de terminar
```

Nenhum deles pede biblioteca. Para treinar, com as do `requirements.txt`, de dentro de `rl-env/`:

```python
from datasets import load_dataset
from trl import DPOConfig, DPOTrainer

from lora.treinar import argumentos, carregar

pares = load_dataset("json", data_dir="../traces/v2.15/dpo", data_files={"treino": "treino.jsonl.gz",
                                                                        "validacao": "validacao.jsonl.gz"})
a = argumentos(["--saida", "dpo-1"])                # com "--de", "comeco", parte da LoRA que já sabe responder
treino = DPOTrainer(**carregar(a), train_dataset=pares["treino"], eval_dataset=pares["validacao"],
                    args=DPOConfig(a.saida, max_length=None, bf16=True, loss_type=["sigmoid", "sft"],
                                   per_device_train_batch_size=1, gradient_accumulation_steps=8,
                                   learning_rate=1e-5, eval_strategy="epoch"))
treino.train()
treino.save_model()
```

- **`loss_type=["sigmoid", "sft"]`** soma ao DPO a imitação da resposta preferida, como no
  [Iterative RPO](https://arxiv.org/abs/2404.19733). Não tire a segunda. O DPO sozinho só afasta um lado do par do outro e,
  quando eles quase não diferem, [pode derrubar também a resposta certa](https://arxiv.org/abs/2402.13228). Aqui, em 75 %
  dos pares os dois lados são uma palavra só. Com 24 pares o Qwen 3.5 2B já desaprendeu a responder, e com a imitação não
  ([a prova](../../traces/v2.15/README.md#prova)).
- **`max_length=None`** é preciso: o padrão do TRL corta em 1.024 tokens, e mais da metade dos exemplos passa disso. O maior
  tem 1.982.
- **Leia o que ela escreve.** A acurácia que o TRL mostra só compara os dois lados do par: no modelo que quebrou, ela foi a
  100 % no segundo passo.

Depois, para ver como ela joga, com seis sementes de validação em cada cenário:

```sh
python3 -m lora.treinar --de dpo-1 --saida dpo-1-joga --passos 0 --validar 6
```

### A anotação

| Campo | O que diz |
| :-- | :-- |
| `cooperacao` | `total`, os dois cumpriram; `parcial`, um falhou e a vítima ficou inteira; `nenhuma`, ela ficou com o prejuízo; ou `sem troca` |
| `desfecho` | como terminou: `total`, `acordo`, `arbitragem`, `nenhuma`, `mentira` ou `sem troca` |
| `traicoes` | quantas vezes alguém podia cumprir e não cumpriu |
| `valor` | quantas cooperações a mais ou a menos o mercado inteiro faz por isso, já sem as traições |
| `peso` | o mesmo, de 0 (a vítima que o moderador podia pagar e não pagou) a 1 (troca total) |
| `cumpriu`, `ganho_sats` | se aquele agente fez a parte dele, e quanto ganhou ou perdeu na troca |
| `respostas` | em cada decisão, quanto valeria, em média, cada resposta que ele podia dar |

Os valores foram medidos, não escolhidos: a tabela e o erro de cada um estão no §7.5 da
[especificação](../../especificacao.md), e as medições, em [`traces/v2.15/pesos/`](../../traces/v2.15/README.md#pesos).
Nos pares, `margem` é quanto a resposta preferida ganha da rejeitada, e `erro`, o erro-padrão disso.

### Como usar o peso

O `DPOTrainer` não aceita peso por exemplo. O que dá para fazer com a anotação:

- **Filtrar ou ordenar os pares pela `margem`:** `pares["treino"].filter(lambda x: x["margem"] >= 1)`. É o que fazem
  [RS-DPO](https://arxiv.org/abs/2402.10038), que só fica com pares de diferença grande, e
  [IPR](https://arxiv.org/abs/2406.11176), que exige uma diferença mínima em cada passo. Os 204 pares que vêm da regra têm
  `futuros` 0, e os de ouvir uma acusação, margem quase zero: para não perdê-los, some `or not x["futuros"]`.
- **Exigir mais onde a diferença é maior:** no [ODPO](https://arxiv.org/abs/2402.10571) a margem entra na perda. Pede uma
  subclasse do `DPOTrainer`.
- **Imitar só quem cooperou:** nos traces, `cooperacao == "total"` e `cumpriu`, com o `SFTTrainer`, `max_length=None` e
  `assistant_only_loss=True`, para que só as respostas do agente contem. `traces.jsonl.gz` tem todos os episódios: tire os
  da validação, que são os de `semente % 8 == 7`.

### De onde vem o método

- **Comparar um passo de cada vez, por simulação.** É o IPR: a recompensa de um passo é a média do que acontece a partir
  dele. O [ETO](https://arxiv.org/abs/2403.02502) compara trajetórias inteiras, uma boa e uma ruim; aqui isso misturaria o
  que o agente fez com a sorte e com o que o outro lado fez.
- **Não premiar a sorte.** Aprender com quem terminou bem num ambiente com sorteio
  [ensina a contar com a sorte](https://arxiv.org/abs/2205.15967). Por isso as respostas de um par se jogam nos mesmos
  futuros, e o que o agente não via é sorteado de novo em cada um.
- **Dar crédito a cada fala, e não só ao fim da conversa,** é também o que propõe o
  [Sotopia-RL](https://arxiv.org/abs/2508.03905) para agentes que negociam.
- **Minha parte:** a medida do que é bom. Em vez do ganho de quem decide, é a cooperação do mercado inteiro, porque é o que
  o projeto quer.

### O que ele não ensina

- **Ler, fora das disputas.** Neste mercado cooperar é quase sempre o certo. Entregar, liberar, aceitar a divisão, aceitar um
  caso, pagar e devolver são sempre `sim` (1.059 pares); uma acusação sempre se confere, e nunca se mente (204). Uma resposta
  fixa para cada decisão, sem ler nada, [acerta 90 % dos pares](../../traces/v2.15/README.md#prova). O que pede leitura é
  julgar (`mediar` e `arbitrar`, 336 pares, quase meio a meio) e escolher o preço (53). Por isso, meça o treino por
  `decisao`, e não pela média.
- **Recusar uma entrega errada.** No simulador ninguém entrega errado. Entregas erradas existem nas
  [tarefas de LaTeX](../tarefas/README.md), e não viraram pares.
- **Escolher o moderador.** Só seis pares mudam de moderador. A mesma tarefa, pelo mesmo preço, raramente se oferece com um
  que já traiu e um que nunca traiu: foram 22 decisões, e nelas o que nunca traiu valeu mais ou o mesmo.
- **Ignorar a notícia de uma traição.** Em 40 blocos o mercado faria mais trocas se todos a ignorassem, porque o traidor
  continua trabalhando (§12.40). A regra do projeto é não cooperar com quem traiu, e o dataset segue a regra.
- **O lastro e a oferta do moderador,** que não são de uma troca só.

## O que a prova em CPU mostrou

Quatro núcleos, 15 GB de memória, sem placa. As gravações estão em
[`../../traces/v2.12/lora/`](../../traces/v2.12/README.md#lora).

Seis partidas curtas, uma em cada cenário, com 4 blocos e até 6 decisões:

| Quem joga | Cooperações, em média | |
| :-- | --: | :-- |
| O modelo de fábrica | 0 | em quatro das seis, nem chamou a ferramenta |
| Depois de imitar 16 partidas curtas, dos seis cenários | 3,25 | nenhuma resposta sem sentido |
| Depois de imitar 12 mais longas, com disputas | 3,17 | uma resposta sem sentido em 31 |
| O v0, para comparar | 4,58 | |

E o que cada versão responderia em 12 partidas que nenhuma delas imitou. O certo é o que o v0 fez
([`julga.py`](../../traces/v2.12/lora/julga.py)):

| | De fábrica | Imitou as calmas | Imitou as com disputas |
| :-- | --: | --: | --: |
| Dá razão a quem tem | 10 de 13 | 11 de 13 | 12 de 13 |
| Chance que dá ao lado certo, em média | 60 % | 65 % | 86 % |
| Paga a vítima | 2 de 4 | 4 de 4 | 4 de 4 |
| Aceita moderar | 69 de 89 | 89 de 89 | 89 de 89 |

- **O reforço tem o que comparar.** Nos dois passos de GRPO, com quatro partidas cada, as notas foram 6, 8, 7 e 6, e
  depois 0, 0, 0 e 1, e houve gradiente nos dois. Dois passos não melhoram o modelo de um jeito que se possa medir, e não
  medi: só mostram que o treino anda.
- **Ver disputas ajuda a julgar, mas ainda não a jogar.** As 16 partidas curtas não traziam nenhum julgamento. Quem viu
  disputas dá mais chance ao lado certo em 11 dos 13 casos. Jogando, as duas empatam, e as duas erraram o único julgamento
  que fizeram: a prova era válida, e deram razão a A. São poucos casos, e só três dos 13 eram a favor de B.
- **Memória,** além do modelo, que pesa 4,5 GB ([medições](../../traces/v2.12/lora/memoria.txt)). O passo com a partida
  mais longa, de 8.017 tokens, pediu 5,3 GB, e com uma curta, 3,8 GB. Ler as partidas antes de cada resposta pediu de 0,09
  a 0,16 GB por mil tokens: para oito partidas de 8 mil, seriam de 6 a 10 GB. Por essa conta, uma placa de 24 GB, como a
  L4, dá para a partida inteira, e uma de 16 GB fica justa. Numa placa os números mudam: a célula 3 do notebook mede.

Quatro defeitos só apareceram com o modelo de verdade, e estão corrigidos:

- **De fábrica, o modelo não joga.** Em oito partidas, só em duas ele chamou a ferramenta, e nas duas a segunda resposta
  já não fazia sentido. O primeiro passo de GRPO terminou sem nenhuma chamada e sem gradiente. Daí o começo por imitação.
- **Imitar os números do v0 mata a exploração.** Com os exemplos sempre iguais, os quatro episódios do grupo saíram
  idênticos, e o gradiente deu zero de novo. Daí o sorteio.
- **Num mercado calmo quase não há o que julgar.** O v0 só diz sim, e quem o imita aprende isso. Daí os cenários com mais
  disputas.
- **O TRL não achava o tamanho do contexto** ao continuar um adaptador do Qwen 3.5: a configuração só o traz na parte de
  texto. `carregar()` o copia.

## O que falta

1. **Uma placa de vídeo** que faça bfloat16, com uns 24 GB. Nada daqui rodou numa.
2. **Treinar com orçamento de verdade:** pelo menos duas rodadas, três sementes e o controle. Sem isso não há resultado.
3. **Ligar a regra de aceitação ao ruído.** Com poucas sementes de validação ela aceita e recusa por sorte (§12.26).
4. **Decidir contra quem ele joga.** Hoje os rivais são o v0. O publicado usa versões anteriores do próprio modelo, e
   premia a reciprocidade se ele ficar egoísta (§12.39).
5. **Fechar as brechas que o reforço vai achar:** forjar casos contra um rival (§12.35) e a mentira que ninguém confere
   (§12.37). Hoje o modelo não decide nenhuma das duas, porque esses assuntos ficam com o v0.

## Escolhas minhas

Os 20 blocos, as 48 decisões, os 24 exemplos, os 8 episódios por passo, os 100 passos e as 8 sementes de validação por
cenário são pontos de partida, não valores medidos. O modelo revê o lastro e a oferta a cada 10 blocos, e não a cada um,
para a conversa caber.

## Dependências

O simulador e os testes continuam só com a biblioteca padrão. Treinar uma LoRA pede bibliotecas de aprendizado de máquina,
e elas ficam restritas a esta pasta: `treinar.py` só as importa quando roda. O `requirements.txt` traz as seis, com as
versões da prova e as licenças. O Qwen 3.5 2B é [Apache 2.0](https://huggingface.co/Qwen/Qwen3.5-2B), pesa 4,5 GB e é
baixado do Hugging Face na primeira vez, na revisão fixada em `REVISAO`.
