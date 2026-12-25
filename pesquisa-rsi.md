# Como se faz RSI, segundo o que está publicado

*Pesquisa de 25/12/2026, feita para o alvo deste projeto: uma LoRA do Qwen 3.5 2B que joga o simulador.*

## Em poucas linhas

- O RSI publicado vem em dois tipos. Um reescreve o **programa** em volta de um modelo que não muda, como o Dream-RSI, que a especificação cita desde a v2.3. O outro treina os **pesos** do modelo com o que ele próprio produziu.
- Uma LoRA é do segundo tipo: aprendizado por reforço em rodadas, em que a rodada 2 parte do modelo que a rodada 1 fez. Com uma rodada só, não é recursivo.
- O caso publicado mais perto do nosso é o de um modelo de 2 bilhões de parâmetros, com LoRA e reforço, no dilema do prisioneiro, numa placa de vídeo só.
- O ganho costuma ser pequeno e pode ser negativo. O controle com o mesmo gasto e as várias sementes são o que separa ganho de sorte.

## Os dois tipos, e quem junta os dois

| | O que muda | O laço | Exemplo |
| :-- | :-- | :-- | :-- |
| **Programa** | código em volta do modelo | tenta → um avaliador fixo dá nota → reescreve o programa que decide o que tentar | [Dream-RSI](https://arxiv.org/abs/2609.14858) |
| **Pesos** | o modelo, ou uma LoRA dele | o modelo joga → a recompensa separa o que foi bom → treina → o modelo novo joga | as rodadas da [meta-análise de 2026](https://arxiv.org/abs/2612.14864) |
| **Os dois** | primeiro o programa, depois os pesos | muda para os pesos quando o programa para de melhorar | [SIA](https://arxiv.org/abs/2605.27276) |

**Dream-RSI.** Um agente de programação tenta resolver a tarefa, e as tentativas formam uma árvore, com nota em cada nó. A árvore pronta vira um "mundo" onde dá para testar de graça outras políticas de exploração. Um segundo agente reescreve o código da política que escolhe por onde ramificar, e a melhor explora a rodada seguinte. Os pesos não mudam. O controle deles deixa a política de exploração parada da segunda rodada em diante, com o mesmo gasto: é o "proponente congelado em v0" do §7.3 da nossa especificação. O [código](https://github.com/google-research/dream-rsi) é Apache 2.0.

**SIA.** No LawBench, o programa inicial acertava 13,5 %; mudando só o programa, 50,0 %; mudando também os pesos, 70,1 %.

## O que a meta-análise dos pesos mediu

Ela juntou 55 estudos em que o modelo treina com as próprias respostas:

- **Quando é recursivo:** a partir de duas rodadas, "de modo que as respostas de toda rodada depois da primeira vêm de um modelo que o próprio laço produziu".
- **O que ajuda mais:** o reforço que joga e treina ao mesmo tempo (+0,63 na escala deles), depois várias rodadas de filtrar e treinar (+0,35), depois uma rodada só (+0,18). A diferença entre os tipos de laço é exploratória.
- **Quanto rende:** 3,8 pontos de acerto na mediana, com perdas dentro do intervalo previsto. Cada rodada soma menos que a anterior, e a média não mostra aceleração.
- **O que falta nos estudos:** só 3 dos 55 rodaram três sementes ou mais, e só 9 tinham um controle com o mesmo gasto.
- **O que ela pede de quem disser que melhorou:** várias sementes, com a dispersão; um controle que gasta o mesmo sem a estrutura de RSI; o número de rodadas fixado antes de ver o teste; e a trajetória inteira, com o que veio depois do pico.

## O caso mais perto do nosso

[Moral Alignment for LLM Agents](https://arxiv.org/abs/2410.01639) treinou o Gemma 2 de 2 bilhões, com LoRA de posto 64, no dilema do prisioneiro repetido. Foi reforço (PPO), em 4 bits, numa A100 ou V100 de até 40 GB, com cinco sementes.

- Uma das recompensas desconta quem trai um adversário que tinha cooperado. É a nossa regra de só trair quem traiu, e a mesma forma do nosso `G_i`, que desconta cada traição a quem não traiu.
- Em uma de cada seis das primeiras rodadas, o treino não andou, porque o modelo nunca deu uma resposta válida. Aqui acontece o mesmo com o Qwen de fábrica: ele chama a ferramenta certa em cerca de 72 % das vezes, e um episódio precisa de dezenas de chamadas seguidas.

O remédio publicado é um começo por imitação. O [DeepSeek-R1](https://arxiv.org/abs/2501.12948) ajusta o modelo com poucos exemplos antes do reforço, "para evitar a fase instável do começo a frio". Aqui o modelo imita o v0, e só para aprender o formato: o lastro, a taxa e a comissão dos exemplos são sorteados. Na primeira tentativa não eram. O modelo decorou os números do v0, os quatro episódios do grupo saíram iguais, e o reforço não teve o que comparar.

## Os dois riscos

- **Virar egoísta.** [Learning Robust Social Strategies with LLMs](https://arxiv.org/abs/2511.19405) treinou modelos uns contra os outros em dilemas sociais: o reforço comum "produz comportamento ganancioso de forma consistente em todos os ambientes". O que funcionou foi premiar também a reciprocidade (Advantage Alignment) e jogar contra versões antigas de si mesmo. Mesmo assim, 2 de 8 sementes acabaram egoístas. O nosso caso é mais simples no começo: os traders e os rivais são regras fixas, e trair já sai da recompensa. O risco volta quando os rivais também forem LoRAs.
- **Imitar demais.** Em [Co-Evolving Harnesses and Models](https://arxiv.org/abs/2609.09134), imitar um modelo mais forte piorou o mais fraco nas sete tarefas (de 4 a 30 pontos), porque ele copiou um plano que não sabia executar. Corrigir só a rodada em que ele errou rendeu +8,2 pontos. Por isso a imitação aqui é curta e o ganho vem do reforço. Copiar partidas inteiras do GLM não é um atalho.

## O que existia aqui e o que passa a existir

| | Publicado | Neste projeto |
| :-- | :-- | :-- |
| Programa | árvore de tentativas; o programa que explora também evolui | [`rl-env/ciclo/`](rl-env/README.md): um modelo escreve uma política por geração, e um avaliador fixo aceita ou recusa. É mais simples que o Dream-RSI, e eu o chamava de ciclo de RSI sem ser |
| Pesos | rodadas de reforço, cada uma a partir da anterior | [`rl-env/lora/`](rl-env/lora/README.md): imitação do v0, GRPO com o ganho do jogo, rodadas encadeadas, regra de aceitação |
| Controle | mesmo gasto, sem a estrutura de RSI | `--controle`: treina o mesmo tanto, mas toda rodada parte do começo |
| Várias sementes | pelo menos três | `--semente`: uma pasta para cada; falta rodar |
| Trajetória inteira | com o que veio depois do pico | `rodadas.json` guarda todas as rodadas, com as recusadas |

## O treino em si

- **GRPO** com ambiente é o caminho que a biblioteca [TRL](https://huggingface.co/docs/trl/main/en/grpo_trainer) documenta para agentes, e o `Qwen/Qwen3.5-2B` está na lista dos modelos que ela diz funcionar assim. Vários episódios jogam a mesma semente, e cada um é comparado com a média do grupo.
- **LoRA pequena basta** no reforço, segundo a página [LoRA Without Regret](https://huggingface.co/docs/trl/main/en/lora_without_regret) da TRL: posto de 1 a 32, em todas as matrizes, com taxa de 1e-5.
- **Memória:** o [guia da Unsloth](https://unsloth.ai/docs/models/qwen3.5/fine-tune) dá 5 GB de placa para o ajuste supervisionado do 2B. O reforço com conversas longas pede mais; quanto, só medindo.

## O que li e como

Li o texto inteiro ou os trechos citados de Dream-RSI, da meta-análise, do Moral Alignment, do Learning Robust Social Strategies, do SIA, do Co-Evolving e da seção de começo a frio do DeepSeek-R1. Dos seguintes, só o resumo: o [ErrorBook-RSI](https://arxiv.org/abs/2612.16674), que pede uma regra de aceitação calibrada pelo ruído, a pergunta que o nosso avaliador tem em aberto (§12.26); o [HarnessForge](https://arxiv.org/abs/2606.01779); e duas revisões da área ([1](https://arxiv.org/abs/2611.37168), [2](https://arxiv.org/abs/2607.07663)). São quase todos preprints de 2026, sem revisão por pares.
