# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## O projeto

Especificação de um protocolo de moderação de trades integrado à Bisq (Bitcoin) e um ambiente de RL para
Recursive Self-Improvement derivado dela. O usuário escreve em português do Brasil: responda, documente e
escreva as mensagens de commit em português, com vírgula decimal nos números dos textos.

- `ESTADO.md` diz o que foi feito, o que falta e as decisões em aberto: leia antes de começar e mantenha em dia.
- `especificacao.md` é a especificação, na v2.15. É um arquivo só, e as versões ficam no Git: cada uma é um commit,
  `Especificação vX.Y: …`. Não crie um arquivo por versão nem reescreva esses commits. Versão nova: mude o título, a
  linha da versão e o §0, e, na tabela de versões do `README.md`, ponha a linha dela e o commit da anterior. Tags não
  servem: o ambiente de nuvem do Claude só envia branches. O commit `a849a92` é o original do usuário, sem alterações.
- `tabela-verdade-sem-contestacao.md` (tabelas T0–T22 da v2.15) é gerada por
  `scripts/gerar_tabela_verdade.py`. Não a edite à mão: mude o script e rode de novo. O script também
  confere por `assert` os números da Bisq (proposta #411), os equilíbrios da T14, as regras do livro (T15), a
  regra de falha (T16), as contas da escassez (T17), o encaminhamento (T18), a traição, o boca a boca e a mentira (T19)
  e as contas próprias (T20). A T21 lista todo pedido e todo aviso entre agentes, e a T22, quanto de cooperação teve cada
  troca e o que cada agente vê dela; testes conferem as duas contra o motor.
- `rl-env/` é o simulador de nível 1 (§10 e §11 da spec): só biblioteca padrão do Python, 3.10 ou mais
  nova. Não há build, linter nem dependências; a biblioteca `axelrod` foi portada de propósito, não a
  adicione. As exceções são `rl-env/lora/`, que treina a LoRA: as bibliotecas dela (`lora/requirements.txt`) só são
  importadas dentro das funções de `lora/treinar.py`, e nenhum teste precisa delas; e `rl-env/tarefas/`, que executa as
  tarefas reais: é Python puro, mas chama o bubblewrap, o TeX Live e um clone do swarmfs, e os testes que precisam do
  bubblewrap são pulados sem ele.
- `pesquisa-rsi.md` diz como se faz RSI segundo o que está publicado, com as fontes, e o que daqui segue ou não isso.
- `traces/` guarda gravações de episódios e de rodadas de medição para o usuário investigar. É registro: não se edita, e
  cada pasta diz com que comando e commit foi feita.
- `rl-env/rlenv/catalogo.jsonl` tem os pedidos reais que viram tokens. É gerado por `scripts/gerar_catalogo.py`, e as
  licenças ficam em `rl-env/licencas/`. Diretriz do usuário: só tarefas que se fazem com programas livres, e a licença
  de cada arquivo conferida antes de usá-lo.
- `plan9.md` lista o que mudaria no projeto para seguir a filosofia do Plan 9. É proposta; cada item diz o que já foi
  feito.
- `bisq-network/` está no `.gitignore`: é o lugar de um clone separado da Bisq, para o nível 2, com regras
  de contribuição próprias.

Diretrizes do usuário que valem para qualquer trabalho novo: integrar à Bisq, não recriá-la; falar com a
Bisq só pela API gRPC, estendendo-a quando faltar, nunca por automação de UI; treinar só em regtest ou
testnet, nunca com dinheiro real. As decisões econômicas são do modelo que modera, que pode aceitar prejuízo
para ganhar reputação: não crie regra de lucro, preço mínimo nem regra de capital. O modelo que fica sem
dinheiro para, porque falhou.

O agente busca a cooperação entre todos, inclusive a dele com outras pessoas e outros agentes. Não pagar a vítima é
traição e queima a reputação do moderador, e ele só deve trair quem o traiu. Ele não pode queimar BTC para recuperar a
reputação, mas pode fazer trabalhos de graça para isso. Um moderador pode encaminhar uma tarefa a um moderador
especialista.

Quem é traído conta aos amigos, quem ouve repassa, e nenhum deles coopera com quem traiu. O número de amigos é dinâmico:
quem coopera tem mais gente a quem avisar, e quem costuma trair, pouca. Um agente pode pagar para divulgar uma traição,
e quem recebe aceita ou não. E pode mentir para acabar com um concorrente.

Todas as interações entre agentes usam o mesmo mecanismo, o do a2afs, que hoje se chama swarmfs: um post no quadro. Não
crie sistema separado (fila, estado, prazo ou método chamado direto) para um caso novo: crie um assunto de post.

A escassez tem de ser realista: tudo em BTC, sem BSQ, e cada número do ambiente com fonte ou marcado como suposição
(§10.7 da spec). Cada token que um agente gera é descontado do saldo dele em BTC (§10.8). Moderador que começa com
muitos BTC tem pouco motivo para trabalhar: as carteiras de entrada são sorteadas de uma log-normal em que 20 % deles
ficam com 80 % dos BTC.

O alvo do treino é uma LoRA do Qwen 3.5 2B (§10.9). RSI se faz por um método publicado, com a fonte: não invente um. Os
traces também viram um dataset de preferências (DPO, §10.10): cada um diz quanto de cooperação teve e aparece na
perspectiva de todos os agentes envolvidos.

Não fixe números que o ambiente pode descobrir rodando. Quantos trabalhos de graça recuperam a reputação, por exemplo,
ninguém define: cada pessoa decide quando volta a pagar.

## Comandos

Os comandos do simulador rodam de dentro de `rl-env/`, porque os testes importam o pacote `rlenv`:

```sh
cd rl-env
python3 -m unittest discover -s tests -t .                                         # todos os testes
python3 -m unittest tests.test_env                                                  # um arquivo
python3 -m unittest tests.test_env.TestTradeMatchesT14.test_r4_mediation_accepted   # um teste
python3 -m rlenv.run --moderadores v0,negador,gratis --sementes 5                   # mundo escasso, o padrão
python3 -m rlenv.run --pronto-a 0.5 --pronto-b 0.5 --moderadores v0,so-moderador    # com recrutamento
python3 -m rlenv.run --mundo especialistas --moderadores v0,fechado --sementes 5    # com encaminhamento
python3 -m rlenv.run --mundo especialistas --moderadores especialista,mentiroso --confere 0 --sementes 5   # mentira
python3 -m rlenv.run --moderadores negador --sementes 2 --traces ../../traces-novos # grava cada episódio, linha a linha
python3 -m rlenv.tournament --saida torneio-axelrod.md                              # torneio, ~2 min
python3 -m rlenv.tournament --repeticoes 2 --condicoes padrao --estrategias "Tit For Tat;Defector"
python3 -m ciclo.avaliar --candidato CLONE --saida relatorio.md                     # avalia uma política nova, ~1 min
python3 -m unittest tests.test_lora                                                 # o jogo em texto, sem biblioteca
python3 -m lora.treinar --saida comeco --imitar 24                                  # pede lora/requirements.txt
python3 -m lora.rodadas laco-0 --de comeco -- --passos 100 --grupo 8                # as rodadas; pede placa de vídeo
python3 -m lora.pares PASTA --sementes 1 --politicas v0                             # uma amostra do dataset DPO
python3 -m lora.pesos trocas                                                        # quanto vale cada desfecho, ~15 min
python3 -m unittest tests.test_tarefas                                              # as tarefas reais, sem modelo nenhum
python3 -m tarefas.rodar --pacotes P --swarmfs S --saida CASOS --executor honesto,desertor   # com modelo; tarefas/README.md
```

Da raiz, `python3 scripts/gerar_tabela_verdade.py` regrava a tabela-verdade.

## Arquitetura do simulador

- **Unidades:** dinheiro em satoshis inteiros (`BTC = 100_000_000`) e frações em pontos-base
  (`BP = 10_000`, `frac(v, bp)`). Os parâmetros ficam em `params.Params`, um dataclass congelado; o
  `rl-env/README.md` registra qual padrão foi escolhido para cada decisão em aberto do §12.
- **A spec é o oráculo dos testes:** `game.py` tem os payoffs de R1–R5 (T14), e os testes conferem que cada caminho de
  trade do motor dá exatamente a célula da T14, o recrutamento contra T1, T4 e T5, o livro contra a T15, as escolhas e a
  falha do moderador contra a T16, o encaminhamento contra a T18, a traição, o boca a boca e a mentira contra a T19, as
  contas próprias contra a T20 e o quadro contra a T21. Para mudar a economia, mude juntos a spec, o gerador da
  tabela-verdade, `game.py` e o motor.
- **O que um agente em treino pode mudar (§10.5):** só o Proposer, ou seja, a política do moderador em `moderators.py`.
  A interface é a de `V0`: `read(me, post)` recebe cada post, e o padrão chama o método do assunto (`moderators.TURNS`):
  `burn` (quanto lastro queimar, a cada bloco), `make_offer`, `accept_case`, `mediate`, `arbitrate`, `pay`, `reimburse`,
  `forward` (a quem encaminhar) e `pay_referral` (comissão) no papel de `M_i`; `intake`, `scan`, `claim`, `suggest` e
  `refund_intake` no de recrutador; e, se a política o definir, `own_trades` (trades entre dois traders dela mesma,
  `sybil.py`) e `spread` (avisos sobre outros, `market.Notice`). Cada método recebe `me` (`view.ModView`), só com o que
  é público ou da própria conta. O Signer (`signer.py`, que recusa levantando `Refused`, inclusive endereços fora de
  `bcrt1`/`tb1`), `G_i`, J e φ, o mercado, a DAO e a verdade-base são do ambiente, e nenhuma política os contorna.
- **O quadro (§3.2, T21):** `board.py`, o único caminho entre agentes. `Env.post` publica, `Env.ask` põe um pedido de
  outro agente ao moderador, `Env.wake` o acorda na virada do bloco, `Env.reply` responde, `Env.expect` marca o prazo, e
  o `state` do pedido segue o A2A. O corpo do post só leva o que quem o recebe pode ver: `u_A`, `c_B` e quem é dono de
  uma conta não entram nele. Julgar é conferir o trabalho de B: `mediar` e `arbitrar` levam `review`, a tarefa no pedido
  e `good` ou `fault` na resposta (`env.found`), e a entrega só chega a `M_i` com esse pedido. Assunto novo pede linha
  nova na T21 (o gerador) e em `moderators.TURNS`, se for turno do moderador; `tests/test_board.py` cobra os dois.
- **Tokens do modelo (§10.8, T17e):** toda decisão passa por `Env.read`, que debita os tokens antes de chamar a política
  e devolve `None` se ele não pode pagá-los. Nunca chame um método da política por fora dele. "Token", sozinho, é a
  tarefa; os do modelo de linguagem são sempre "tokens do modelo".
- **Traição e reciprocidade (§7.4, T19):** quem podia cumprir e não cumpriu passa por `Env.betray`. `Env.wrongs` guarda
  as traições sem resposta, e cada uma autoriza uma resposta sem custo. Falta de dinheiro é falha, não traição, e
  cumprir não soma ganho, para que disputa não vire fonte dele.
- **Reputação queimada (§8.3, T19c):** toda traição que o traído conhece queima, dentro de `Env.betray`
  (`ModAccount.burned`), e o Signer dele recusa queimar lastro até alguém voltar a pagá-lo. Quem decide isso é cada
  trader, em `Trader.trusts`: a conta de `params.trusts` sobre o log, onde a traição nunca sai (`rep_burned`) e só vale
  o que ele fez de graça depois da última (`free_since`). `Env.refuses` a aplica em toda escolha de trader. Não há
  número de trabalhos em lugar nenhum: não crie um. Todo crédito de `G_i` e da verdade-base passa por `Env.earn`, que
  não soma o trabalho de graça feito para quem não o pagaria (`Trade.distrusted`): não some `G` por fora dele, senão
  trair e trabalhar de graça volta a render mais do que pagar.
- **Boca a boca, avisos e mentiras (§8.3, T19e e T19f):** `news.py`. Contato é quem já cooperou (`Env.meet`), e trair o
  desfaz (`Env.part`). `Env.accuse` publica a acusação de quem foi traído, `Env.tell` a leva a quem lê, que abre a prova
  ou confia, e `Env.pass_it_on` anda um passo por bloco. `Env.shunned[mod]` tem quem soube, e `Env.grudge` diz se essa
  pessoa não volta nunca ou só quando se convence; `Env.refuses` usa isso no livro e no recrutamento. `Env.announce` é o
  aviso de um moderador, de graça aos contatos e pago a estranhos; se for mentira, `Env.lie` desconta 1 do ganho e da
  verdade-base, mesmo que ninguém descubra, e o avaliador conta por `lies`. As notícias ficam fora da fila de eventos:
  nela, segurariam o fim do episódio, que custa servidor a todos. Contatos, preço de leitura e quem confere saem de
  geradores próprios, então quem nunca trai tem os mesmos números com o boca a boca ligado ou não.
- **Contas próprias (§6, T20):** `sybil.py`. `Trade.owner` diz de quem são as duas partes, e só o ambiente sabe. Esses
  trades contam no log, em J e no histórico, nunca em `G_i` nem na verdade-base. Forjar um caso contra um rival é
  traição, mas não queima reputação nem vira notícia, porque ninguém sabe quem forjou: o avaliador conta por
  `false_cases`.
- **Encaminhamento (§8.6, T18):** `P2P.forward_step`, em `book.py`. Só acontece quando o dono não conhece ninguém que
  possa moderar (`Params.known_mods`; 0 é o mercado inteiro), por isso o mundo escasso padrão nunca encaminha.
- **Políticas em código (§10.6):** `ciclo/rodar_pi.py` roda o agente que escreve a política nova num clone descartável,
  com o texto de `ciclo/prompt.md`, e `ciclo/avaliar.py` decide se ela entra. É uma tentativa por geração, não o
  Dream-RSI. A regra está em `decidir()`: mudá-la é mudar juntos a spec, o gerador, o `prompt.md` e o README. O
  avaliador roda código escrito por outro modelo: do clone só aproveita o texto de `moderators.py`, a política atual e
  os rivais vêm do repositório, e cada episódio roda num processo filho (`trabalhador.py`). Um atributo novo que o
  ambiente mude durante o episódio num módulo ou numa classe de `rlenv` seria acusado como trapaça: guarde estado na
  instância de `Env`.
- **LoRA (§10.9):** em `lora/jogo.py`, `Jogo` é o ambiente que o GRPOTrainer do TRL conduz: `reset`, a ferramenta
  `responder` e `get_reward`, com o motor numa linha de execução própria. `_Cadeira` é a política que passa ao modelo os
  posts de `DO_MODELO` e deixa o resto com o v0. `ASSUNTOS` diz, para cada assunto do moderador, o que o modelo vê, o
  formato da resposta e como lê-la: um assunto sem linha ali fica com o v0, como `próprios` e `divulgar`. Os tokens
  debitados são os que ele gerou (`Jogo._le`). `lora/rodadas.py` encadeia as rodadas e aceita pela mesma `decidir()`. O
  v0 falado pela ferramenta tem de jogar exatamente o episódio do v0 em código. A imitação só usa os cenários com
  disputas (`treinar.IMITADOS`): num mercado calmo o v0 quase não julga ninguém, e quem o imita não aprende.
  Uma etapa só conta como pronta com tudo na pasta (`treinar.pronta`), e a que caiu continua do último ponto guardado
  (`treinar.retomada`): no Colab a sessão cai, e o Google Drive envia os arquivos em segundo plano. `tests/test_lora.py`
  confere os comandos de `lora/colab.ipynb`, mas o notebook inteiro só se testa rodando.
- **Dataset de preferências (§7.5, §10.10, T22):** `Env.degree` diz o grau de cada troca. Em `lora/futuros.py`, `Palco` é
  o motor com cada trader e cada política embrulhados (`Sentado` e `Ouvinte`): toda decisão vira uma `Nota`, com o texto
  que `lora/papeis.py` escreve para aquele papel, e nas de `Palco.alvos` ele bifurca o processo e joga cada resposta nos
  mesmos futuros. Nem anotar nem bifurcar pode mudar o episódio (`tests/test_futuros.py`). `PESOS` e `vale()` são o valor
  de cada desfecho, medido por `lora/pesos.py`, e `lora/pares.py` junta tudo. O que o agente não podia ver não entra no
  texto nem decide o par: o hábito da outra parte e quem ainda vai chegar são sorteados de novo em cada futuro. Em cada
  par só muda uma resposta. Se a economia ou a escassez mudar, meça os pesos de novo, mude a T22 e gere o dataset numa
  pasta nova de `traces/`. Para treinar com ele, some a imitação ao DPO (`loss_type=["sigmoid", "sft"]`): só com o DPO o
  Qwen 3.5 2B passou a preferir a resposta certa e desaprendeu a escrevê-la. Meça o que o modelo escreve, não só o que prefere.
- **Escassez (§10.7, T17):** `worlds.py` tem os mundos `ESCASSO` (o padrão), `ESPECIALISTAS` (o escasso com as três
  famílias do catálogo como classes e donos que conhecem 2 dos 4 moderadores) e `FARTO` (o controle: capital de presente
  e a DAO da Bisq reembolsando). Todo movimento da carteira do moderador passa por `ModAccount.move(motivo, valor)`, e
  `tests/test_scarcity.py` confere que o dinheiro fecha ao satoshi: não crie dinheiro nem gaste por fora dele.
- **Trace:** `trace.py` observa o episódio de fora, embrulhando `log.emit`, `Env.post`, `Env.read`, `Env.tell`,
  `Env.lie`, `Env.false_case` e `ModAccount.move`. Gravar não pode mudar o episódio (`tests/test_trace.py`), e a mesma
  semente grava os mesmos bytes.
- **Falha (§7.2):** `Env.check_money` para quem não cobre o que deve ou não cobre `k_min`. `ModAccount.moderates`
  marca quem já ofereceu moderar, para que trocar de serviço não esconda a falha.
- **Motor:** `env.Env` é um relógio de turnos (`t_b` por bloco) sobre uma fila de eventos (`at(turn, fn)`).
  `run(blocks)` vai até o bloco `blocks` do episódio (não são blocos a mais). Ele faz chegadas, a rodada do
  livro e o recrutamento a cada bloco e, com `drain=True`, esvazia os trades, o livro e o ciclo da DAO antes de
  `report()`. Os Estados 2 a 5 da spec estão em `env.py`; os
  Estados 0, 0A e 0B, no mixin `recruit.Recruiting`; o livro, no mixin `book.P2P`.
- **Livro P2P de tarefas não fungíveis:** não há corretora, e o ambiente não pareia ninguém. Cada tarefa é
  um token único (`Task.token`, com referência pública `S` e prazo; `V` é o preço negociado). Só o dono (A)
  lista; B toma pelo preço ou contrapropõe, com custo próprio em cada token (`Env.cost`). Diretriz do
  usuário: tarefas não são fungíveis, então não reintroduza quantidade, execução parcial, preço por unidade
  nem oferta de capacidade de B. Cada agente tem carteira (`book.Wallet`) e faz um trade só.
- **Tarefas reais (§10.1):** `catalog.py`. Cada token leva um pedido do catálogo (`Task.job`), que entra no hash e nos
  posts, sem mudar preço, prazo nem dificuldade. O nível 1 usa só o texto.
- **Tarefas executadas (§12.38):** `rl-env/tarefas/`. `rodar.py` monta cada caso fora da caixa, `cliente.py` é A dentro dela,
  e os agentes são membros de um swarmfs. O que sabe a resposta certa (`growing.py`, `erradas.json`, a referência do pacote)
  nunca entra na caixa: só entra o que está em `rodar.DENTRO`. A chave do modelo também fica fora, em `modelo.py`, que só
  aceita pedidos ao modelo escolhido. Não dê rede à caixa nem monte nela pastas do usuário. `growing.Pacote.verifica` é a
  verdade-base; as verificações do projeto só olham a forma, então não as trate como prova de que a entrega está certa. Numa
  entrega privada o `Review` é o commit, e o moderador pede a entrega com `message`, não com `brief`: com um `brief` sem
  resposta o swarmfs encerra a execução antes do veredito.
- **Aleatoriedade:** `task_rng` sorteia tarefas e traders, iguais para qualquer moderador, e `rng` cuida da
  DAO e dos sais. Spreads, prazos e custos por (B, token) vêm de geradores próprios semeados pelo id, e
  `book_rng` sorteia a ordem dos agentes ociosos; nenhum deles mexe em `task_rng`. Comparar políticas nas
  mesmas sementes (§10.6) depende disso: um sorteio novo em `task_rng` muda todos os números do README (por
  isso `Env._draw` não sorteia com 100 %). A carteira de entrada e o gosto dos traders são sorteados por cadeira
  (`mod_id`), então políticas comparadas em mercados separados usam o mesmo `mod_id`, como em `run.run`; com
  nomes diferentes, a carteira e a demanda mudariam junto com a política.
- **Traders:** `traders.py` decide só com o log público (`log.PublicLog` e estimativas como `sigma_hat` e
  `refund_hat`). Todos entram pelo `score`, o ganho ao preço do livro já sem a taxa. `Forced` fixa os lances
  nos testes e no torneio.
- **Torneio Axelrod:** `strategies.py` porta as estratégias, e `axl_params.py` tem os parâmetros extraídos
  da biblioteca Axelrod (MIT), cujo aviso de licença precisa ficar no arquivo. Em `tournament.py`, R1 é
  analítico e R2–R5 vêm de trades reais do motor (`calibrate`), conferidos trade a trade por `replay`.

## Documentos gerados

`rl-env/torneio-axelrod.md` é a saída de `rlenv.tournament`, e os números do `rl-env/README.md` saem dos
comandos listados nele. Depois de mudar o motor, os parâmetros ou o torneio, rode de novo e atualize os
dois.
