# Estado do projeto em 24/12/2026

Para continuar à mão: o que foi feito, o que falta e o que só você decide. A especificação vigente é a
[`especificacao-v2.10.md`](especificacao-v2.10.md).

## Começar

```sh
git clone https://github.com/jadsongmatos/rsi && cd rsi
git checkout claude/rl-env
cd rl-env && python3 -m unittest discover -s tests -t .    # 323 testes, conferidos em Python 3.11 e 3.13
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
| Especificação v2.3 (a sua, intacta) até a v2.10, uma por arquivo, e a tabela-verdade gerada por script | `54288c3`, `43c990a`, `a4fc71f`, `2f12335`, `7903825`, `74c25a4`, `28953f7`, `d05d149`, `c44ab31`, `4ee92f3`, `6d1cf2c` | `especificacao-v2.*.md`, `scripts/` |
| Simulador de nível 1: Signer, trade da Bisq, mercado de moderadores | `821518c` | [`rl-env/`](rl-env/README.md) |
| Recrutamento | `e3e4c8e` | `rlenv/recruit.py` |
| Torneio Axelrod com 38 estratégias | `e057b6b` | `rlenv/tournament.py`, [relatório](rl-env/torneio-axelrod.md) |
| Livro P2P de tarefas não fungíveis | `1b72b2d`, `28ade80` | `rlenv/book.py` |
| Decisões do modelo, escassez só em BTC, carteiras 80/20 | `d67f457`, `2bba85c`, `6136ac8` | `rlenv/worlds.py` |
| Ciclo de RSI: avaliador e execução do agente | `2cc6429`, `c0e4296`, `b325d49`, `8fa1cec` | `rl-env/ciclo/` |
| Rodadas do ciclo com o pi, o GLM 5.3 Flash e o Inkling 2 Mini (NVIDIA) | `956fd6f` | os logs, em [`traces/modelos/`](traces/README.md#modelos); as duas políticas escritas por modelos, a do GLM na v2.6 e a do Inkling na v2.10, são reprovadas hoje |
| Tokens do modelo, traição, encaminhamento | `5a4aaae`, `b73d170`, `ed015cb` | `rlenv/env.py`, `rlenv/book.py` |
| Reputação só volta com trabalho de graça | `da16a5d` | `rlenv/env.py` |
| Contas próprias: histórico, trabalho de graça e casos forjados | `44c99d3` | `rlenv/sybil.py` |
| Boca a boca em cascata; toda traição queima a reputação | `6af24fe` | `rlenv/env.py` |
| Gravação de episódios, e as gravações desta rodada | `bd8f1dc`, `956fd6f`, `6d1cf2c` | `rlenv/trace.py`, [`traces/`](traces/README.md) |
| O que mudaria para seguir o Plan 9 (lista, nada feito) | `4e700f6` | [`plan9.md`](plan9.md) |
| Teste do a2afs falando com um cliente em Python | `956fd6f` | [`traces/a2afs/`](traces/a2afs/README.md) |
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
| Quem é traído avisa os amigos, cada um avisa outros dois, e eles param de cooperar com quem traiu | §8.3 | `Env.tell`, `Env.hear`, `Env.pass_it_on` |

## Resultados principais

Condições e tabelas no [README do simulador](rl-env/README.md).

- O motor dá exatamente os pagamentos da tabela do dilema (T14).
- Em 60 blocos, nunca pagar perde de pagar: −6,1 cooperações no ritmo de disputas da Bisq, −27,3 com 10 % de
  provocadores.
- **O boca a boca era o que faltava em episódios longos.** Em 200 blocos, trair só as dívidas grandes rendia
  +3,1 ± 2,0 quando ninguém ficava sabendo. Com a notícia correndo, −1,5 ± 4,8 com 10 trabalhos de graça por traição e
  −6,9 ± 5,3 com 20. O padrão é 10.
- **Falha aberta:** quem tem 1 BTC, contra rivais de carteira sorteada, ganha +65,8 ± 16,4 forjando disputas até eles
  ficarem sem dinheiro, e o mercado inteiro perde 77,6 ± 19,1.
- Encaminhar: 229,7 cooperações no mercado contra 162,4, quando cada dono conhece 2 dos 4 moderadores.
- Recrutar (mundo farto, metade pronta): 91,8 cooperações contra 50,5.
- No torneio, a exploração só aparece sem mecanismo crível.
- Um em cada cinco moderadores entra com o mínimo (0,020 BTC), e ali o `v0` sempre para.

## O que falta

1. **Decidir o `n_g`** (§12.34): manter 10 ou subir para 20, que é o que recomendo antes de alongar os episódios. Muda
   `Params.free_work`, a spec (§8.3), o gerador da tabela e os números.
2. **Rodar outra geração do ciclo de RSI.** A única política escrita para as regras atuais é a do Inkling 2 Mini, e ela
   foi reprovada, com 8,9 cooperações a menos por episódio: com menos de 0,20 BTC na carteira, queima só o lastro
   mínimo, e aí não pode moderar os trades maiores. O Inkling responde em segundos, mas metade dos pedidos volta com
   erro 503, que o pi repete sozinho. Nas duas rodadas ele travou repetindo um comando, e eu o parei; vale fazer o
   `rodar_pi.py` parar sozinho nesse caso. O GLM 5.3 Flash não deu nenhuma resposta em 5 tentativas com a v2.10: em
   24/12 passava de 5 minutos por resposta, e a conexão cai aos 300 s se nada chega. Não sei se quem corta é a NVIDIA ou
   a rede do contêiner.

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
3. **Decidir a regra das paradas na validação** (§12.26). Pela contagem, uma política que faz +7,4 cooperações por
   episódio caiu por uma parada a mais em 240. Recomendo diferença significativa: muda `decidir()` em
   `ciclo/avaliar.py`, a spec (§10.6), o gerador e o `prompt.md`.
4. **Decidir o que fazer com o caso falso contra rival** (§12.35). No simulador, a DPT pagar o moderador em vez dos
   Burning Men tira o lucro do ataque, mas não o estrago, e é um fork da Bisq. No treino, o avaliador já reprova quem
   forja.
5. **Erro de julgamento por classe** (§12.32), para que ser especialista seja uma escolha.
6. **Traders aprendizes** (§12.17). Os de hoje são regras fixas.
7. **Nível 2: Bisq em regtest.**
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
8. **Só na spec, sem código:** Nostr, credenciais ZK, RET, integridade do log (§12.9).
9. **Usar o [a2afs](https://github.com/jadsongmatos/a2afs), se você quiser:** tarefas reais no lugar das de brinquedo. O
   rsi cuida do dinheiro e da disputa, e o a2afs, da execução e da prova de entrega. O teste está em
   [`traces/a2afs/`](traces/a2afs/README.md); a ponte de verdade ainda não existe.
10. **Escolher itens do [`plan9.md`](plan9.md)**, se você quiser seguir esse caminho.

## Decisões suas em aberto (§12)

Resolvidas: 13, 19 e 29. A maioria das outras tem uma proposta escrita. As que mais pesam no que vem agora:

| § | Decisão | Proposta atual |
| :-- | :-- | :-- |
| 12.34 | Tamanho do trabalho de graça | 20 antes de alongar os episódios; hoje é 10 |
| 12.35 | Caso falso contra rival | só a validação no treino; a DPT pagar o moderador antes de qualquer uso fora dele |
| 12.36 | Boca a boca: quantos ouvem, a que velocidade e quem volta | 9 amigos, repasse a 2, um passo por bloco; quem só ouviu volta quando ele quita |
| 12.2 | Profundidade da integração | cliente da Bisq 1 pela API estendida |
| 12.3 | Meio de pagamento na Bisq (trava o nível 2) | sem fork, um meio altcoin como portador |
| 12.17 | Traders aprendizes ou roteirizados | aprendizes |
| 12.26 | Validação: contagem de falhas ou diferença significativa | diferença significativa; hoje é contagem, que reprovou uma política boa por 53 paradas contra 52 |
| 12.27 | Destino da DPT sem BSQ | Burning Men, como hoje |
| 12.28 | Carteira média de entrada | 0,33 BTC |
| 12.16 | Referências do §7.3 (o vídeo e o paper da METR) | só você as tem |

## Escolhas minhas que você não confirmou

- Trabalho de graça quita e não soma no ganho; são 10 por traição, qualquer que seja o valor.
- Quem foi traído conta a 9 pessoas (o número vem de uma pesquisa com clientes de empresas), a notícia anda um passo por
  bloco, e a comunidade tem 1.000. Quem ouviu falar também recusa trabalho de graça até ele quitar.
- Toda traição queima a reputação, não só a da vítima de uma disputa: ficar com `F_intake` e não pagar comissão também.
- Forjar um caso contra um rival conta como traição, embora ninguém no mercado saiba quem forjou.
- Uma traição custa uma cooperação e autoriza uma resposta. Ficar sem dinheiro é falha, não traição.
- O modelo ainda pode trair dentro do episódio; quem barra a política é o avaliador.
- Três classes de tarefa, cada dono conhece 2 dos 4 moderadores, comissão de 20 % e crédito meio a meio.
- Demanda de 8 tarefas por bloco, três rivais `v0`, carteiras dos traders e log-normal com mínimo de 0,020 BTC.
- Os traders não pagam tokens do modelo.

## O que não foi verificado

- Nada rodou contra a Bisq: o protótipo passa nos testes dele, mas nunca foi chamado num daemon.
- Se a Bisq aceita o mesmo nó como mediador e árbitro do mesmo trade.
- As issues #83 e #93 da Bisq (taxas de disputa) foram lidas só por resumo.
- Nenhum modelo foi treinado. As duas políticas escritas por modelos são reprovadas nas regras atuais: a do GLM 5.3
  Flash (taxa zero, `F_intake` zero e `v_min` de 0,005 BTC), que passou na v2.6, faz 3,1 cooperações a menos por
  episódio, e a do Inkling 2 Mini, 8,9 a menos.
- O avaliador não é um sandbox: leia o diff antes de aceitar uma política.

## O que ficou fora do repositório

Some com o contêiner: as políticas de teste da tabela abaixo e a pasta de trabalho do pi (os logs dele estão em
[`traces/modelos/`](traces/README.md#modelos)). O script que roda os lotes agora está no repositório, com os resultados
semente a semente ao lado: [`traces/medicoes/medir.py`](traces/medicoes/medir.py).

Ele refaz as tabelas do README, e `python3 -m rlenv.run`, uma linha de cada vez, menos estas (uma política nova só
aparece na linha de comando depois de entrar em `BASELINES`, em `rlenv/moderators.py`):

| Linha do README | Como refazer |
| :-- | :-- |
| "Se também somassem no ganho" | em `Env.earn`, somar `share` inteiro a `G`, sem descontar `off` |
| Quem nunca cobra e só trai dívidas grandes | a política `Oportunista(fee_bp=0, f_intake=0)` |
| Comissão zero ou de 50 % | `V0(ref_bp=0)` e `V0(ref_bp=5000)` |
| Só encaminha e não modera | uma política cujo `accept_case` devolve `False` |
