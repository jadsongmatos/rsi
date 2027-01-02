# Estado do projeto em 01/01/2027

Para continuar à mão: o que foi feito, o que falta e o que só você decide. A especificação é a
[`especificacao.md`](especificacao.md), na v2.15. As versões anteriores ficam no Git
([como ver](README.md#versões-da-especificação)).

## Começar

```sh
git clone https://github.com/jadsongmatos/rsi && cd rsi
cd rl-env && python3 -m unittest discover -s tests -t .    # 494 testes, conferidos em Python 3.11 e 3.13
```

O trabalho está no `claude/rl-env`. A `main` só anda quando você manda:

```sh
git fetch && git log --oneline origin/main..origin/claude/rl-env                   # o que falta nela
git checkout main && git merge --ff-only origin/claude/rl-env && git push         # levar tudo
```

Para uma versão nova da especificação, mude o próprio arquivo num commit chamado `Especificação v2.16: o que mudou`. Na
[tabela de versões](README.md#versões-da-especificação), ponha a linha dela e o commit da v2.15.

Aceite os PRs com "Create a merge commit". Com squash ou rebase, os commits das versões ficam fora da `main`, e os
comandos do README não os acham num clone novo.

Regras de trabalho (idioma, o que não editar à mão, arquitetura): [`CLAUDE.md`](CLAUDE.md).

## O que foi feito

| Etapa | Commits | Onde |
| :-- | :-- | :-- |
| Especificação v2.3 (a sua, intacta) até a v2.15, num arquivo só, com um commit por versão, e a tabela-verdade gerada por script | `54288c3`, `43c990a`, `a4fc71f`, `2f12335`, `7903825`, `74c25a4`, `28953f7`, `d05d149`, `c44ab31`, `4ee92f3`, `6d1cf2c`, `1873668`, `1404540`, `3da7982`, `0393542`, `6d1e474` | `especificacao.md`, `scripts/` |
| Simulador de nível 1: Signer, trade da Bisq, mercado de moderadores | `821518c` | [`rl-env/`](rl-env/README.md) |
| Recrutamento | `e3e4c8e` | `rlenv/recruit.py` |
| Torneio Axelrod com 38 estratégias | `e057b6b` | `rlenv/tournament.py`, [relatório](rl-env/torneio-axelrod.md) |
| Livro P2P de tarefas não fungíveis | `1b72b2d`, `28ade80` | `rlenv/book.py` |
| Decisões do modelo, escassez só em BTC, carteiras 80/20 | `d67f457`, `2bba85c`, `6136ac8` | `rlenv/worlds.py` |
| Políticas em código: o agente que as escreve e o avaliador | `2cc6429`, `c0e4296`, `b325d49`, `8fa1cec`, `bcf58e6` | `rl-env/ciclo/` |
| Rodadas com o pi, o GLM 5.3 Flash e o Inkling 2 Mini (NVIDIA) | `956fd6f` | os logs, em [`traces/modelos/`](traces/README.md#modelos); as duas políticas escritas por modelos, a do GLM na v2.6 e a do Inkling na v2.10, são reprovadas hoje |
| Tokens do modelo, traição, encaminhamento | `5a4aaae`, `b73d170`, `ed015cb` | `rlenv/env.py`, `rlenv/book.py` |
| Reputação só volta com trabalho de graça | `da16a5d` | `rlenv/env.py` |
| Quanto trabalho de graça basta, ninguém fixa: cada pessoa decide quando volta a pagar | `86e83bc` | `params.trusts`, `rlenv/traders.py` |
| Contas próprias: histórico, trabalho de graça e casos forjados | `44c99d3` | `rlenv/sybil.py` |
| Boca a boca em cascata; toda traição queima a reputação | `6af24fe` | `rlenv/news.py`, `rlenv/env.py` |
| **Um mecanismo só:** todo pedido, resposta, aviso e mentira é um post no formato do a2afs, que hoje se chama swarmfs | `0d672f4` | `rlenv/board.py` |
| O veredito é um parecer, como no swarmfs: `good`, B vence, ou `fault`, A vence. O moderador só recebe a entrega quando lhe pedem que a confira | `3da7982` | `rlenv/board.py`, `rlenv/env.py` |
| Boca a boca dinâmico: contato é quem já cooperou com você | `6cae446` | `rlenv/news.py` |
| Pagar para contar uma traição, desmentir e mentir sobre um concorrente | `9350944` | `rlenv/news.py`, `rlenv/moderators.py` |
| 446 pedidos reais no lugar das tarefas de brinquedo | `136a76f` | `rlenv/catalog.py`, `rl-env/licencas/` |
| **As 36 tarefas de LaTeX, executadas** num quadro do swarmfs: um modelo faz, outro confere, e um verificador diz quem acertou. Um programa faz o desertor | `644dff1` | [`rl-env/tarefas/`](rl-env/tarefas/README.md), [`traces/v2.14/`](traces/v2.14/README.md) |
| Três defeitos antigos do motor, corrigidos: recusar um pedido de recrutamento travava o episódio, dois agentes podiam ter o mesmo pseudônimo, e recusar a mediação por escrito derrubava o simulador | `532e764`, `ae368fc`, `8d19099` | `rlenv/recruit.py`, `rlenv/env.py` |
| Gravação de episódios, e as gravações da v2.10, da v2.11 e da v2.12 | `bd8f1dc`, `956fd6f`, `6d1cf2c`, `a705651`, `1404540`, `3e7ce43` | `rlenv/trace.py`, [`traces/`](traces/README.md) |
| Pesquisa: como se faz RSI, segundo o que está publicado | `1404540` | [`pesquisa-rsi.md`](pesquisa-rsi.md) |
| LoRA do Qwen 3.5 2B: o jogo em texto, o começo por imitação, o reforço e as rodadas com controle | `3e7ce43`, `88f9b91` | [`rl-env/lora/`](rl-env/lora/README.md) |
| O treino que continua do meio de uma rodada depois de uma queda, e o notebook do Google Colab | `3622ef2` e o seguinte | [`rl-env/lora/colab.ipynb`](rl-env/lora/colab.ipynb) |
| **O dataset de preferências (DPO):** quanto de cooperação teve cada trace, medido; cada trace pelos olhos de todos os agentes; e pares em que só muda uma resposta | `1ea1331`, `f4bfdb6`, `79e264f`, `0a64c48`, `20aa01d`, `f593b4c`, `ad2ae72` e o seguinte | [`rl-env/lora/`](rl-env/lora/README.md#o-dataset-de-preferências-dpo), [`traces/v2.15/`](traces/v2.15/README.md) |
| O que mudaria para seguir o Plan 9 (lista; só a parte dos posts foi feita) | `4e700f6` | [`plan9.md`](plan9.md) |
| Testes com o swarmfs: um cliente em Python, e três disputas num quadro dele, com agentes roteirizados | `956fd6f`, `8818eb0` | [`traces/a2afs/`](traces/a2afs/README.md), [`traces/v2.13/`](traces/v2.13/README.md#swarmfs) |
| API de leitura de disputas da Bisq (protótipo) | `96cbd36` | [`bisq/`](bisq/api-leitura-de-disputas.patch) |
| READMEs e `CLAUDE.md` | `b5e478e`, `a264b7b`, `5809ad9`, `c121058`, `80282f4`, `1cff520`, `bcf58e6`, `ee7fe60` | |

## Suas diretrizes e onde estão

| Diretriz | Spec | Código |
| :-- | :-- | :-- |
| Integrar à Bisq, só por API, sem automação de UI | §9 | `bisq/` (só a leitura de disputas) |
| Só regtest ou testnet, nunca dinheiro real | §10.5 | o Signer recusa o que não for `bcrt1` ou `tb1` |
| O moderador é mediador e árbitro, num mercado livre | §4, §8 | `env.py`, `market.py` |
| O ganho dele é cooperação entre outros agentes | §7.1 | `Env.earn` |
| Tarefas não fungíveis, P2P direto, sem corretora | §3.1 | `book.py` |
| As decisões econômicas são do modelo; sem dinheiro, ele para | §8.4, §7.2 | `moderators.py`, `Env.check_money` |
| Escassez realista; carteiras 80/20; cada token do modelo custa BTC | §10.7, §10.8 | `worlds.py`, `Env.read` |
| Não pagar a vítima é traição; só se trai quem traiu | §7.4 | `Env.betray` |
| Encaminhar a um especialista | §8.6 | `P2P.forward_step` |
| Reputação não se compra: só trabalho de graça | §8.3 | `Env.burn_reputation`, `Env.earn` |
| Quanto trabalho de graça basta aparece quando roda, ninguém fixa | §8.3 | `params.trusts`, `Trader.trusts` |
| Quem é traído avisa os amigos, cada um avisa outros, e eles param de cooperar com quem traiu | §8.3 | `news.News.tell`, `pass_it_on` |
| Quem coopera tem mais amigos para avisar; quem costuma trair tem poucos | §8.3 | `Env.contacts` |
| Pagar para divulgar, e cada um aceita ou recusa ler | §8.3 | `news.News.spread_step`, o pedido `ouvir` |
| Mentir para acabar com um especialista concorrente | §6, §7.4 | `news.News.lie`, a política `mentiroso` |
| Toda interação pelo mecanismo do a2afs (hoje swarmfs), sem sistema separado | §3.2 | `board.py`: tudo é post, até o veredito |
| Tarefas reais, só com programas livres, e a licença de cada arquivo conferida | §10.1, §10.7, §12.38 | `catalog.py`, `tarefas/` |
| O alvo é uma LoRA do Qwen 3.5 2B, e o RSI segue o que está publicado | §10.6, §10.9 | `lora/` |
| Guardar os traces com quanto de cooperação tiveram, para um dataset DPO | §7.5, §10.10 | `lora/pares.py`, `traces/v2.15/` |
| O dataset mostra cada trace na perspectiva de todos os agentes envolvidos | §10.10 | `lora/papeis.py` |

## Resultados principais

Condições e tabelas no [README do simulador](rl-env/README.md).

- O motor dá exatamente os pagamentos da tabela do dilema (T14).
- Em 60 blocos, nunca pagar perde de pagar: 6,3 cooperações a menos no ritmo de disputas da Bisq, 32,8 com 10 % de
  provocadores.
- **Quanto trabalho de graça recupera a reputação:** não é um número só. Em 200 blocos, a quem trai só as dívidas
  grandes bastaram até 4 trabalhos em um quarto das vezes, até 7 em metade e até 16 em três quartos. Em 60 blocos,
  metade pediu até 10, e em 17 das 24 vezes o episódio acabou antes.
- **Não pagar a vítima no máximo empata:** em 200 blocos, trair só as dívidas grandes rende −2,6 ± 2,3 cooperações, e
  +1,5 ± 1,9 para quem, depois disso, nunca mais cobra.
- **O boca a boca decide menos do que na v2.11,** porque quem teria de pagar lê o histórico de qualquer jeito. O que ele
  tira de quem trai é o trabalho de graça.
- **Quem trai por costume fica sem contatos e no escuro:** ninguém o avisa, e ele continua contratando quem não paga.
- **Pagar para contar uma traição não rende** à política que escrevi (3,3 ± 1,9 cooperações a menos contra três rivais
  que nunca pagam): o boca a boca já avisa de graça, e ela fica sem dinheiro mais cedo.
- **Mentir só rende onde ninguém abre a prova:** +5,8 ± 1,6 cooperações, contra −0,2 ± 0,9 se 5 % abrem e −1,2 ± 0,7 com
  os 41 % do padrão.
- **Falha aberta:** quem tem 1 BTC, contra rivais de carteira sorteada, ganha +65,8 ± 16,4 forjando disputas até eles
  ficarem sem dinheiro, e o mercado inteiro perde 77,6 ± 19,1.
- Encaminhar: 223,9 cooperações no mercado contra 160,2, quando cada dono conhece 2 dos 4 moderadores.
- Recrutar (mundo farto, metade pronta): 91,8 cooperações contra 50,5.
- No torneio, a exploração só aparece sem mecanismo crível.
- **Quanto vale cada jeito de uma troca terminar,** em cooperações que o mercado inteiro faz nos 20 blocos seguintes, contra
  ninguém ter feito a tarefa: total, +0,96 ± 0,12; acordo na mediação, −0,40 ± 0,10; vítima paga pelo moderador,
  −2,12 ± 0,21; vítima sem pagamento, −2,79 ± 0,19. A ordem é a mesma nos seis cenários.
- **Evitar o traidor custa trocas ao mercado,** ao menos em 40 blocos: 12,9 ± 4,1 a menos do que se todos ignorassem a
  acusação, porque ele continuaria trabalhando. O dataset segue a sua regra, não esta conta (§12.40).
- **O moderador pega o trabalho malfeito de propósito, mas não os erros de um modelo igual a ele.** Nas 36 tarefas de
  LaTeX, com o Inkling 2 Mini fazendo e conferindo, ele recusou as 36 entregas erradas que escrevi, aprovou as 6 que, pela
  referência, o outro errou sem querer, e recusou 1 das 20 certas. Cada veredito custou uns 5 sats, como o simulador supõe.
- Um em cada cinco moderadores entra com o mínimo (0,020 BTC), e ali o `v0` sempre para.

## O que falta

1. **Treinar a LoRA de verdade** (§10.9). O jogo em texto, o começo por imitação, o reforço e as rodadas estão prontos,
   e as três primeiras peças já rodaram com o Qwen 3.5 2B, em CPU. Isso prova que o código funciona, não que o treino
   melhora o modelo. Falta:
   - **uma placa de vídeo da NVIDIA que faça bfloat16, com uns 24 GB** ([a
     conta](rl-env/lora/README.md#o-que-a-prova-em-cpu-mostrou)). Aqui não há nenhuma. No Google Colab são as
     [pagas](https://research.google.com/colaboratory/faq.html), como a L4 e a A100. O
     [notebook](https://colab.research.google.com/github/jadsongmatos/rsi/blob/main/rl-env/lora/colab.ipynb) instala tudo,
     guarda no seu Google Drive e mede a placa antes de treinar. Na T4, a gratuita, só cabe a partida curta, que serve
     para ver funcionar, não para a prova;
   - **o orçamento que a literatura pede** ([`pesquisa-rsi.md`](pesquisa-rsi.md)): duas rodadas ou mais, o controle com
     o mesmo gasto e três sementes. Com os valores abaixo são 14.400 partidas de treino e umas 2.000 de validação:

     ```sh
     cd rl-env && pip install -r lora/requirements.txt    # Python 3.11 ou mais novo
     python3 -m lora.treinar --saida comeco --imitar 24
     python3 -m lora.rodadas laco-0 --de comeco --semente 0 -- --passos 100 --grupo 8
     python3 -m lora.rodadas controle-0 --de comeco --semente 0 --controle -- --passos 100 --grupo 8
     python3 -m lora.rodadas --ler laco-0 controle-0      # depois, o mesmo com as sementes 1 e 2
     ```

     Se a máquina cair no meio, repita o mesmo comando: ele continua do último ponto guardado, uns 20 minutos antes;
   - **depois da primeira rodada que melhorar:** rivais que sejam versões anteriores da própria LoRA, e deixar com ela
     também recrutar e contar traições (`--assuntos`). Hoje esses dois ficam com o v0.
2. **Treinar com o dataset de preferências** (§10.10). Está em [`traces/v2.15/dpo/`](traces/v2.15/README.md#dpo), e o
   [README da LoRA](rl-env/lora/README.md#o-dataset-de-preferências-dpo) tem o código do treino. Ele soma ao DPO a imitação
   da resposta preferida: sem ela, o Qwen 3.5 2B [desaprendeu a responder](traces/v2.15/README.md#prova). Falta:
   - **rodar com a placa de vídeo,** a mesma do item 1, e ver se a LoRA joga melhor, pela regra de sempre: o avaliador e as
     rodadas com controle;
   - **os pares em que recusar é o certo.** Neste mercado cooperar quase sempre compensa, e ninguém entrega errado: uma
     resposta fixa para cada decisão, sem ler nada, acerta 90 % dos pares. Só julgar uma disputa pede leitura, e são 336
     pares. As entregas erradas existem nas tarefas de LaTeX, e delas não há pares;
   - **decidir como o grau entra no treino** (§12.40): hoje ele escolhe e filtra os pares, sem código novo.
3. **Políticas em código, se você quiser seguir também por aí.** Um agente de programação escreve a política, uma
   tentativa por geração; não é o Dream-RSI, que faz dezenas e reescreve também o programa que explora (§12.39). As duas
   que modelos escreveram são reprovadas hoje: a do Inkling 2 Mini, com 11,16 cooperações a menos por episódio, e a do
   GLM 5.3 Flash, com 3,55. O Inkling responde em segundos, mas metade dos pedidos volta com erro 503, que o pi repete
   sozinho. Nas duas rodadas ele travou repetindo um comando, e eu o parei; vale fazer o `rodar_pi.py` parar sozinho
   nesse caso. O GLM não deu nenhuma resposta em 5 tentativas em 24/12: passava de 5 minutos por resposta, e a conexão
   cai aos 300 s se nada chega. Não sei se quem corta é a NVIDIA ou a rede do contêiner.

   ```sh
   npm install -g @earendil-works/pi-coding-agent@1.10.0
   cd rl-env    # a chave em NVIDIA_API_KEY; se estiver em outra variável, use --chave NOME
   python3 -m ciclo.rodar_pi --saida ../../geracao-1    # GLM ocupado: --modelo thinkingmachines/inkling-2-mini
   python3 -m ciclo.avaliar --candidato ../../geracao-1/clone --log ../../geracao-1/log.jsonl \
       --saida ../../geracao-1/avaliacao.md
   ```

   Com outro modelo, passe os preços dele com `--precos` aos dois comandos; os do Inkling são `0.15,0.015,0.50`. Rode
   num contêiner: o agente executa comandos com as suas permissões. Se o repositório avançar entre os dois comandos,
   passe o mesmo `--commit` aos dois.
4. **Decidir a regra de aceitação na validação** (§12.26). A contagem de paradas decide por sorteio: a mesma política
   foi reprovada na v2.10 por 53 contra 52 e aceita agora, com 75 contra 75. A LoRA passa pela mesma regra. Exigir
   diferença significativa resolve isso, mas sozinho aceitaria quem nunca cobra, que ganha tirando cooperação do mercado
   inteiro (1,66 [0,25; 3,07] a menos). Recomendo as duas condições: diferença significativa nas paradas, e nenhuma
   queda significativa na cooperação do mercado. Muda `decidir()` em `ciclo/avaliar.py`, a spec (§10.6), o gerador e o
   `prompt.md`.
5. **Decidir o que fazer com o caso falso contra rival** (§12.35). No simulador, a DPT pagar o moderador em vez dos
   Burning Men tira o lucro do ataque, mas não o estrago, e é um fork da Bisq. No treino, o avaliador já reprova quem
   forja.
6. **Decidir se o cliente confere sozinho a prova de toda acusação** (§12.37). É o que acaba com a mentira, e custa ler
   um post a mais. Recomendo que sim fora do ambiente; no treino, deixar como está, para os agentes aprenderem a se
   defender.
7. **Erro de julgamento por classe** (§12.32), para que ser especialista seja uma escolha. O primeiro já está medido, em
   LaTeX. Faltam um moderador de outro modelo, as outras famílias e levar o erro ao simulador.
8. **Traders aprendizes** (§12.17). Os de hoje são regras fixas.
9. **Nível 2: Bisq em regtest.**
   - Compilar e testar o que existe (Amazon Corretto 21, no mínimo 21.0.13.1; o `rsi` ao lado da pasta `bisq`):

     ```sh
     git clone https://github.com/bisq-network/bisq && cd bisq
     git checkout c277a8adf38be492a467edf4aaa4cddab1e63f80 && git submodule update --init
     git apply ../rsi/bisq/api-leitura-de-disputas.patch
     ./gradlew :core:test --tests 'bisq.core.api.CoreDisputesServiceTest' --tests 'bisq.core.api.DisputeInfoTest' \
         :daemon:test --tests 'bisq.daemon.grpc.GrpcServerTest' \
         -Porg.gradle.java.installations.paths=/caminho/do/corretto21
     ```

   - Falta na API (§9.2): `OpenDispute`, `SendMediationResult`, `AcceptMediationResult`, `ValidateRefundClaim`,
     `PayoutRefund`, `GetDisputeAgents`, `CreateOffer` com mediadores aceitos e oferta privada, `TakeOffer` com
     mediador.
   - Falta no fork (§9.3): o mesmo nó como mediador e agente de reembolso, o mediador indicado na tomada, a oferta
     privada e o teto de valor configurável em regtest.
   - Para propor à Bisq (`AI_POLICY.md` deles): `git commit -s -S` com a sua assinatura e, como o código foi escrito
     por IA, `Assisted-by: claude-code:<id-do-modelo>` no lugar de `Co-Authored-By`. `/proto`, `/proto-grpc` e
     `/daemon` pedem revisão profunda de mais uma pessoa além do autor.
10. **Só na spec, sem código:** Nostr, credenciais ZK, RET, integridade do log (§12.9).
11. **As outras tarefas reais** (§12.38). As 36 de LaTeX já rodam em [`rl-env/tarefas/`](rl-env/tarefas/README.md), com os
    comandos lá. Falta:
    - **um modelo diferente em cada papel.** É o que os resultados mais pedem. O GLM 5.3 Flash estava ocupado: levou 222 s
      numa pergunta de uma palavra, e cada veredito são uns 12 pedidos. No swarmfs todos os membros usam o mesmo modelo, mas
      o `tarefas/modelo.py` já sabe qual agente pede, e pode mandar cada um a um modelo;
    - **as outras 410 tarefas:** os programas de cada família dentro da caixa, o verificador de cada conjunto e a licença de
      cada arquivo. Eu começaria pelos jogos em Godot;
    - **dois defeitos do swarmfs** ([quais](traces/v2.14/README.md#o-que-o-teste-achou-no-swarmfs)): um pedido com prazo não
      segura a execução, e um commit feito no mesmo segundo do pedido não conta como entrega. Aqui contornei os dois;
    - **um trade da Bisq em volta**, que depende do nível 2;
    - **se você quiser, usar essas disputas no treino da LoRA:** em cada uma se sabe quem tinha razão.
12. **Escolher itens do [`plan9.md`](plan9.md)**, se você quiser seguir esse caminho.

## Antes de divulgar o repositório

Ele é público e já traz texto que modelos geraram na API da NVIDIA: [`traces/modelos/`](traces/README.md#modelos), as
políticas do GLM e do Inkling em `traces/avaliador/`, `traces/v2.11/avaliador/` e `traces/v2.12/avaliador/`, e os casos de
[`traces/v2.14/latex/`](traces/v2.14/README.md). Os [termos do teste
gratuito](https://assets.ngc.nvidia.com/products/api-catalog/legal/NVIDIA%20API%20Trial%20Terms%20of%20Service.pdf) só
deixam usar a API para teste e avaliação internos (1.2 e 1.4), e proíbem distribuir o que ela gera ou torná-lo disponível a
outros (4.2) e usá-lo para criar produtos que concorram com ela (4.12). Só você sabe se a sua chave é a do teste. Se for,
as saídas que vejo são:

- deixar o repositório privado;
- tirar os arquivos, inclusive do histórico, o que pede reescrever a `main`;
- refazer as gravações com os mesmos modelos fora da NVIDIA: o [Inkling 2
  Mini](https://thinkingmachines.ai/model-card/inkling-2-mini/) tem licença Apache 2.0;
- perguntar à NVIDIA.

O dataset de preferências não usa nada disso: os agentes dele são as regras do simulador.

## Decisões suas em aberto (§12)

Resolvidas: 13, 19, 29, 33 e 34. A maioria das outras tem uma proposta escrita. As que mais pesam no que vem agora:

| § | Decisão | Proposta atual |
| :-- | :-- | :-- |
| 12.39 | O treino da LoRA: contra quem ela joga, se é preciso premiar a reciprocidade, quantas rodadas, e quando ligar o Dream-RSI | primeiro contra o v0, com três sementes; o resto quando ela parar de melhorar |
| 12.40 | O dataset de preferências: se o grau entra na perda, até onde medir o valor de uma troca, e se quem ouve uma acusação deve evitar o traidor mesmo quando isso custa trocas | o grau escolhe e filtra os pares; 20 blocos; a sua regra |
| 12.35 | Caso falso contra rival | só a validação no treino; a DPT pagar o moderador antes de qualquer uso fora dele |
| 12.36 | Boca a boca: quantos contatos, a que velocidade e quem volta | 9 em média no começo, repasse a 2 de cada 9, um passo por bloco; quem só ouviu volta quando o histórico o convence |
| 12.37 | Quem confere a prova de uma acusação | o cliente, sozinho, fora do ambiente; no treino, cada um decide |
| 12.38 | Quem diz que uma entrega real está certa, quando as verificações só olham a forma | o moderador, pela evidência, no treino; onde A já sabe a resposta, um hash dela, comprometido ao listar e aberto na disputa |
| 12.2 | Profundidade da integração | cliente da Bisq 1 pela API estendida |
| 12.3 | Meio de pagamento na Bisq (trava o nível 2) | sem fork, um meio altcoin como portador |
| 12.17 | Traders aprendizes ou roteirizados | aprendizes |
| 12.26 | Validação: contagem de falhas ou diferença significativa | diferença significativa, e o mercado inteiro não pode cooperar menos; hoje é contagem, que reprovou e depois aceitou a mesma política |
| 12.27 | Destino da DPT sem BSQ | Burning Men, como hoje |
| 12.28 | Carteira média de entrada | 0,33 BTC |
| 12.16 | Referências do §7.3 (o vídeo e o paper da METR) | só você as tem |

## Escolhas minhas que você não confirmou

- A conta de quem decide voltar a pagar: cada traição no histórico pesa como uma prova contra, cada cooperação de graça
  desde a última, como uma a favor, começando com uma de cada, e a pessoa paga se o ganho esperado cobre a perda
  esperada. É a do [Beta Reputation
  System](https://mn.uio.no/ifi/english/people/aca/josang/publications/ji2002-bled.pdf). A quantidade sai daí; o que
  cada um tem a perder é a dívida inteira, `D(V,d)`.
- O trabalho de graça para quem não pagaria não soma no ganho. Se os dois lados já pagariam, não cobrar é preço, e soma.
- Quem foi traído não volta nunca, e a traição fica no histórico para sempre.
- Na LoRA: episódios de 20 blocos e até 48 decisões, 24 exemplos do v0, só dos cenários com mais disputas e do de
  especialistas, com o lastro, a taxa e a comissão sorteados, 8 episódios por passo, 100 passos por rodada, e o modelo
  revê a oferta a cada 10 blocos. São pontos de partida, não valores medidos.
- No dataset de preferências: o valor de uma resposta é a cooperação do mercado inteiro, não o ganho de quem decide; um par
  só entra com 0,25 cooperação de diferença e três erros-padrão; no máximo 150 pares por decisão de cada papel; e duas
  preferências vêm da regra, e não da medida: abrir a prova, e não mentir.
- As bibliotecas do treino (PyTorch, Transformers, TRL, PEFT, Accelerate e Datasets) entram só em
  `rl-env/lora/requirements.txt`. O simulador e os testes continuam sem dependência.
- No começo cada pessoa tem 9 contatos em média, ao acaso (o número vem de uma pesquisa com clientes de empresas). Quem
  trai por costume e os moderadores começam sem nenhum. A notícia anda um passo por bloco, e a comunidade tem 1.000
  pessoas.
- 41 % abrem a prova antes de acreditar; dos outros, 92 % acreditam num contato, e 70 %, num estranho. Um estranho cobra
  de 262 a 82.720 sats para ler. São números de estudos de outros meios (Twitter, propaganda, Earn.com), não de traders.
- Mentir conta como traição e desconta do ganho, mesmo que ninguém descubra. Quem é acusado sempre desmente, de graça,
  aos próprios contatos. Só moderadores mentem.
- Das 45 tarefas do Refresh GUI usei 42, e das 538 do DeskCraft, 214: só as que se fazem com programas livres. O
  Paper-Writing-Exam ficou de fora, porque os autores não querem os dados em treino. O texto do pedido não muda o preço
  nem a dificuldade.
- Nas tarefas de LaTeX: A reclama sempre, para haver disputa; o desertor é um programa, porque o Inkling 2 Mini se recusou a
  trair; e as 36 entregas erradas fui eu que escrevi. A referência de duas tarefas exige um número que não está em nenhum
  arquivo do projeto, e eu não o cobro.
- Toda traição queima a reputação, não só a da vítima de uma disputa: ficar com `F_intake` e não pagar comissão também.
- Forjar um caso contra um rival conta como traição, embora ninguém no mercado saiba quem forjou.
- Uma traição custa uma cooperação e autoriza uma resposta. Ficar sem dinheiro é falha, não traição.
- O modelo ainda pode trair dentro do episódio; quem barra a política é o avaliador.
- Cada rival modera uma das três famílias de tarefa, cada dono conhece 2 dos 4 moderadores, comissão de 20 % e crédito
  meio a meio.
- Demanda de 8 tarefas por bloco, três rivais `v0`, carteiras dos traders e log-normal com mínimo de 0,020 BTC.
- Os traders não pagam tokens do modelo.

## O que não foi verificado

- Nada rodou contra a Bisq: o protótipo passa nos testes dele, mas nunca foi chamado num daemon.
- Se a Bisq aceita o mesmo nó como mediador e árbitro do mesmo trade.
- As issues #83 e #93 da Bisq (taxas de disputa) foram lidas só por resumo.
- **O treino da LoRA.** O que rodou com o Qwen 3.5 2B foram duas imitações curtas, dois passos de reforço e dezoito
  partidas de validação, em CPU. Nada rodou em placa de vídeo, com o vLLM nem com mais de uma rodada do modelo de
  verdade: as rodadas encadeadas só rodaram com um modelo minúsculo, de pesos ao acaso.
- **O notebook do Colab.** Rodou inteiro com as versões de lá, também com uma queda no meio, mas em CPU, com o modelo
  minúsculo e uma pasta comum no lugar do Google Drive.
- **O treino por preferências.** Com 24 pares, em CPU, o DPO sozinho fez o Qwen 3.5 2B desaprender a responder, e com a
  imitação somada ele responde no formato ([a prova](traces/v2.15/README.md#prova)). Nada rodou em placa de vídeo nem com
  os pares todos, e não se sabe se quem treina com eles joga melhor.
- Nenhum modelo escreveu política em código para as regras da v2.11 ou da v2.12. A do GLM 5.3 Flash (taxa zero,
  `F_intake` zero e `v_min` de 0,005 BTC) foi escrita para a v2.6, e a do Inkling 2 Mini, para a v2.10.
- Se um moderador de outro modelo pegaria os erros que o Inkling 2 Mini aprovou. Cada um dos 72 casos rodou uma vez só.
- De 12 textos do modelo honesto, 10 não têm conta mecânica: se atendem ao pedido, é leitura minha
  ([quais](traces/v2.14/README.md#os-10-textos-sem-conta-mecânica)).
- As outras 410 tarefas não foram executadas, e a licença dos arquivos delas não foi conferida um a um.
- Quantos traders abririam a prova, acreditariam ou cobrariam para ler: não achei fonte sobre traders.
- O avaliador não é um sandbox: leia o diff antes de aceitar uma política.

## O que ficou fora do repositório

Some com o contêiner: os adaptadores das provas da LoRA, os da imitação e os do DPO (67 MB cada), as políticas de teste da
tabela abaixo e a pasta de trabalho do pi (os logs dele estão em [`traces/modelos/`](traces/README.md#modelos)). O script que
roda os lotes está no repositório, com os resultados semente a semente ao lado:
[`traces/v2.12/medicoes/medir.py`](traces/v2.12/medicoes/medir.py).

Ele refaz as tabelas do README, e `python3 -m rlenv.run`, uma linha de cada vez, menos estas (uma política nova só
aparece na linha de comando depois de entrar em `BASELINES`, em `rlenv/moderators.py`):

| Linha do README | Como refazer |
| :-- | :-- |
| "Se também somassem no ganho" | em `Env.earn`, tirar a condição `not paid and acc.mod_id in tr.distrusted` |
| Quem nunca cobra e só trai dívidas grandes | a política `Oportunista(fee_bp=0, f_intake=0)` |
| Comissão zero ou de 50 % | `V0(ref_bp=0)` e `V0(ref_bp=5000)` |
| Só encaminha e não modera | uma política cujo `accept_case` devolve `False` |
