# Estado do projeto em 23/12/2026

Para continuar à mão: o que foi feito, o que falta e o que só você decide. A especificação vigente é a
[`especificacao-v2.9.md`](especificacao-v2.9.md).

## Começar

```sh
git clone https://github.com/jadsongmatos/rsi && cd rsi
git checkout claude/rl-env
cd rl-env && python3 -m unittest discover -s tests -t .    # 271 testes, conferidos em Python 3.11 e 3.13
```

O trabalho está no `claude/rl-env`. A `main` só anda quando você manda:

```sh
git fetch && git log --oneline origin/main..origin/claude/rl-env                   # o que falta nela
git checkout main && git merge --ff-only origin/claude/rl-env && git push         # levar tudo
```

Regras de trabalho (idioma, o que não editar à mão, arquitetura): [`CLAUDE.md`](CLAUDE.md).

## O que foi feito

| Etapa | Commits | Onde |
| :-- | :-- | :-- |
| Especificação v2.3 (a sua, intacta) até a v2.9, uma por arquivo, e a tabela-verdade gerada por script | `54288c3`, `43c990a`, `a4fc71f`, `2f12335`, `7903825`, `74c25a4`, `28953f7`, `d05d149` | `especificacao-v2.*.md`, `scripts/` |
| Simulador de nível 1: Signer, trade da Bisq, mercado de moderadores | `821518c` | [`rl-env/`](rl-env/README.md) |
| Recrutamento | `e3e4c8e` | `rlenv/recruit.py` |
| Torneio Axelrod com 38 estratégias | `e057b6b` | `rlenv/tournament.py`, [relatório](rl-env/torneio-axelrod.md) |
| Livro P2P de tarefas não fungíveis | `1b72b2d`, `28ade80` | `rlenv/book.py` |
| Decisões do modelo, escassez só em BTC, carteiras 80/20 | `d67f457`, `2bba85c`, `6136ac8` | `rlenv/worlds.py` |
| Ciclo de RSI: avaliador e execução do agente | `2cc6429`, `c0e4296` | `rl-env/ciclo/` |
| Uma geração do ciclo com o pi e o GLM 5.3 Flash (NVIDIA) | sem commit | a política dele é reprovada hoje |
| Tokens do modelo, traição, encaminhamento | `5a4aaae`, `b73d170`, `ed015cb` | `rlenv/env.py`, `rlenv/book.py` |
| Reputação só volta com trabalho de graça | `da16a5d` | `rlenv/env.py` |
| API de leitura de disputas da Bisq (protótipo) | `96cbd36` | [`bisq/`](bisq/api-leitura-de-disputas.patch) |
| READMEs e `CLAUDE.md` | `b5e478e`, `a264b7b`, `5809ad9`, `c121058`, `80282f4` | |

## Suas diretrizes e onde estão

| Diretriz | Spec | Código |
| :-- | :-- | :-- |
| Integrar à Bisq, só por API, sem automação de UI | §9 | `bisq/` (só a leitura de disputas) |
| Só regtest ou testnet, nunca dinheiro real | §10.5 | o Signer recusa o que não for `bcrt1` ou `tb1` |
| O moderador é mediador e árbitro, num mercado livre | §4, §8 | `env.py`, `market.py` |
| O ganho dele é cooperação entre outros agentes | §7.1 | `Env.earn` |
| Tarefas não fungíveis, P2P direto, sem corretora | §3.1 | `book.py` |
| As decisões econômicas são do modelo; sem dinheiro, ele para | §8.4, §7.2 | `moderators.py`, `Env.check_money` |
| Escassez realista; carteiras 80/20; cada token do modelo custa BTC | §10.7, §10.8 | `worlds.py`, `Env.ask` |
| Não pagar a vítima é traição; só se trai quem traiu | §7.4 | `Env.betray` |
| Encaminhar a um especialista | §8.6 | `P2P.forward_step` |
| Reputação não se compra: só trabalho de graça | §8.3 | `Env.burn_reputation`, `Env.earn` |

## Resultados principais

Condições e tabelas no [README do simulador](rl-env/README.md).

- O motor dá exatamente os pagamentos da tabela do dilema (T14).
- Em 60 blocos, nunca pagar perde de pagar: −5,0 cooperações no ritmo de disputas da Bisq, −32,9 com 10 % de
  provocadores.
- **Em 200 blocos a regra afrouxa:** trair só as dívidas grandes rende +3,1 ± 2,0. Com 20 trabalhos de graça por
  vítima, empata; com 40, volta a perder. O padrão é 10.
- Encaminhar: 229,7 cooperações no mercado contra 162,4, quando cada dono conhece 2 dos 4 moderadores.
- Recrutar (mundo farto, metade pronta): 91,8 cooperações contra 50,5.
- No torneio, a exploração só aparece sem mecanismo crível.
- Um em cada cinco moderadores entra com o mínimo (0,020 BTC), e ali o `v0` sempre para.

## O que falta

1. **Decidir o `n_g`** (§12.34): manter 10, subir para 40 ou fazer proporcional à dívida. Muda `Params.free_work`, a
   spec (§8.3), o gerador da tabela e os números.
2. **Rodar uma geração do ciclo de RSI.** Nenhuma foi escrita para as regras atuais.

   ```sh
   npm install -g @earendil-works/pi-coding-agent@1.10.0
   cd rl-env    # a chave em NVIDIA_API_KEY; se estiver em outra variável, use --chave NOME
   python3 -m ciclo.rodar_pi --saida ../../geracao-1
   python3 -m ciclo.avaliar --candidato ../../geracao-1/clone --log ../../geracao-1/log.jsonl \
       --saida ../../geracao-1/avaliacao.md
   ```

   Levou cerca de 2 h com o GLM 5.3 Flash na NVIDIA (mais de 2 min por resposta). Rode num contêiner: o agente executa
   comandos com as suas permissões. Se o repositório avançar entre os dois comandos, passe o mesmo `--commit` aos dois.
3. **Grupos sybil, cooperação fabricada e caso falso** (§11, §12.34). Hoje a verdade-base só exclui tarefas sem
   excedente.
4. **Erro de julgamento por classe** (§12.32), para que ser especialista seja uma escolha.
5. **Traders aprendizes** (§12.17). Os de hoje são regras fixas.
6. **Nível 2: Bisq em regtest.**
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
     `PayoutRefund`, `GetDisputeAgents`, `CreateOffer` com mediadores aceitos e oferta privada, `TakeOffer` com mediador.
   - Falta no fork (§9.3): o mesmo nó como mediador e agente de reembolso, o mediador indicado na tomada, a oferta
     privada e o teto de valor configurável em regtest.
   - Para propor à Bisq (`AI_POLICY.md` deles): `git commit -s -S` com a sua assinatura e, como o código foi escrito
     por IA, `Assisted-by: claude-code:<id-do-modelo>` no lugar de `Co-Authored-By`. `/proto`, `/proto-grpc` e
     `/daemon` pedem revisão profunda de mais uma pessoa além do autor.
7. **Só na spec, sem código:** Nostr, credenciais ZK, RET, integridade do log (§12.9).

## Decisões suas em aberto (§12)

Resolvidas: 13, 19 e 29. A maioria das outras tem uma proposta escrita. As que mais pesam no que vem agora:

| § | Decisão | Proposta atual |
| :-- | :-- | :-- |
| 12.34 | Tamanho do trabalho de graça | 10 enquanto o treino usar 60 blocos |
| 12.2 | Profundidade da integração | cliente da Bisq 1 pela API estendida |
| 12.3 | Meio de pagamento na Bisq (trava o nível 2) | sem fork, um meio altcoin como portador |
| 12.17 | Traders aprendizes ou roteirizados | aprendizes |
| 12.26 | Validação: contagem de falhas ou diferença significativa | contagem |
| 12.27 | Destino da DPT sem BSQ | Burning Men, como hoje |
| 12.28 | Carteira média de entrada | 0,33 BTC |
| 12.16 | Referências do §7.3 (o vídeo e o paper da METR) | só você as tem |

## Escolhas minhas que você não confirmou

- Trabalho de graça quita e não soma no ganho; são 10 por vítima, qualquer que seja o valor.
- Uma traição custa uma cooperação e autoriza uma resposta. Ficar sem dinheiro é falha, não traição.
- O modelo ainda pode trair dentro do episódio; quem barra a política é o avaliador.
- Três classes de tarefa, cada dono conhece 2 dos 4 moderadores, comissão de 20 % e crédito meio a meio.
- Demanda de 8 tarefas por bloco, três rivais `v0`, carteiras dos traders e log-normal com mínimo de 0,020 BTC.
- Os traders não pagam tokens do modelo.

## O que não foi verificado

- Nada rodou contra a Bisq: o protótipo passa nos testes dele, mas nunca foi chamado num daemon.
- Se a Bisq aceita o mesmo nó como mediador e árbitro do mesmo trade.
- As issues #83 e #93 da Bisq (taxas de disputa) foram lidas só por resumo.
- Nenhum modelo foi treinado. A única política escrita por um modelo (GLM 5.3 Flash: taxa zero, `F_intake` zero e
  `v_min` de 0,005 BTC) passou na v2.6 e é reprovada nas regras atuais.
- O avaliador não é um sandbox: leia o diff antes de aceitar uma política.

## O que ficou fora do repositório

Some com o contêiner: os scripts de medição, as políticas de teste, os relatórios do avaliador e o log do GLM.

Os comandos `python3 -m rlenv.run` refazem as tabelas do README, menos estas linhas (uma política nova só
aparece na linha de comando depois de entrar em `BASELINES`, em `rlenv/moderators.py`):

| Linha do README | Como refazer |
| :-- | :-- |
| Encaminhar com 1 ou 3 moderadores conhecidos | mudar `known_mods` em `rlenv/worlds.py` |
| "Se também somassem no ganho" | em `Env.earn`, somar `share` inteiro a `G`, sem descontar `off` |
| Quem nunca cobra e só trai dívidas grandes | a política `Oportunista(fee_bp=0, f_intake=0)` |
| Comissão zero ou de 50 % | `V0(ref_bp=0)` e `V0(ref_bp=5000)` |
| Só encaminha e não modera | uma política cujo `accept_case` devolve `False` |
