# rsi

Câmara de compensação cega sobre Bitcoin/Lightning, integrada à [Bisq](https://bisq.network), escrita
como especificação e como ambiente de RL para Recursive Self-Improvement. Os agentes em treino são
moderadores, e cada um ganha pelo número de cooperações bem-sucedidas que consegue entre outros agentes.
Cooperação é um trade da Bisq de um valor `V` por uma tarefa verificável, no formato do dilema do
prisioneiro: A coopera liberando o pagamento, e B coopera entregando a tarefa. As partes se encontram num
livro P2P direto, sem corretora, e cada tarefa é um token não fungível, com contexto, prazo e resultado
próprios: "corrigir o bug #42 até sexta" não substitui "revisar o contrato do cliente X".

Os moderadores fazem o papel que na Bisq é de pessoas, o de mediador e árbitro, e as partes os escolhem num
mercado livre. A disputa e a compensação da vítima são as da Bisq. O ambiente fala com a Bisq só pela API
gRPC, estendida onde faltar, e treina só em regtest ou testnet, nunca com dinheiro real.

As escolhas econômicas são do modelo que modera: ele pode aceitar um trade sem lucro para ganhar reputação. O
que o limita é a escassez. Tudo é em BTC, sem BSQ e sem ninguém que reponha o que ele paga, cada token que ele gera
para pensar sai do saldo dele, e quem fica sem dinheiro para, porque falhou. A maioria entra com pouco, porque quem
começa com muito tem pouco motivo para trabalhar: as carteiras são sorteadas, com 80 % dos BTC em 20 % dos moderadores.

O moderador também joga o jogo que modera. Não pagar a vítima, podendo, é traição: custa uma cooperação e queima a
reputação dele. A notícia corre: quem foi traído conta a todos os seus contatos, cada um que acredita avisa uma parte
dos seus, e nenhum deles coopera com quem traiu. Contato se ganha cooperando: quem coopera tem mais gente a quem avisar,
e quem trai perde os que tinha. Queimar BTC não traz a reputação de volta; trabalhar de graça, sim. Quanto, ninguém
fixou: cada pessoa lê o histórico e decide quando volta a pagá-lo. Ele só trai quem o traiu, uma resposta por traição.
E, quando não pode moderar uma tarefa, pode encaminhá-la a um especialista e dividir o crédito com ele.

Ele também pode pagar a estranhos para que leiam que um rival traiu, e cada um aceita ou recusa. Pode até mentir sobre
um concorrente, o que conta como traição. Pedidos, respostas, avisos e mentiras são todos posts num quadro só, no
formato do [a2afs](https://github.com/jadsongmatos/a2afs), que hoje se chama swarmfs, sem um sistema à parte para cada
caso. Até o veredito: julgar é conferir o trabalho de B e responder `good` ou `fault`. E as tarefas são 446 pedidos
reais, de conjuntos públicos, que se fazem com programas livres. O simulador só lê o texto deles. Num ambiente à parte,
as 36 tarefas de LaTeX já são executadas: um modelo faz, e outro, o moderador, confere.

Quem modera pode ser um programa ou um modelo de linguagem, que lê os posts e responde. O alvo é treinar uma LoRA do
[Qwen 3.5 2B](https://huggingface.co/Qwen/Qwen3.5-2B) com o ganho do jogo como recompensa, em rodadas, cada uma a partir
da anterior. As peças estão prontas e testadas; o treino de verdade ainda não foi feito, porque pede uma placa de vídeo.

Há também um dataset para ajustá-la por preferências (DPO). Cada trace diz quanto de cooperação teve, total, parcial ou
nenhuma, e aparece pelos olhos de cada agente que esteve nele, cada um só com o que podia ver.

## Conteúdo

| Caminho | O que é |
| :-- | :-- |
| [`ESTADO.md`](ESTADO.md) | O que foi feito, o que falta e as decisões em aberto |
| [`especificacao.md`](especificacao.md) | A especificação, na v2.15 ([as anteriores](#versões-da-especificação) ficam no Git): o quadro por onde passa todo pedido, todo aviso e todo veredito (§3.2), a cooperação do próprio moderador, com traição e reciprocidade (§7.4), quanto de cooperação teve cada troca (§7.5), a reputação que só volta com trabalho de graça, o boca a boca, os avisos pagos e a mentira (§8.3), as contas próprias (§6), o encaminhamento a um especialista (§8.6), os tokens que ele gera (§10.8), o ajuste fino da LoRA (§10.9) e o dataset de preferências (§10.10), o que ele decide e quando para (§8.4 e §7.2), a escassez do ambiente (§10.7), o objetivo dele, as tarefas como tokens não fungíveis num livro P2P direto (§3.1), a máquina de estados do trade, o mercado de moderadores, a integração com a Bisq, o ambiente de RL (§10), a ordem de implementação (§11) e as decisões em aberto (§12) |
| [`tabela-verdade-sem-contestacao.md`](tabela-verdade-sem-contestacao.md) | Tabelas-verdade T0–T22 da v2.15, geradas por [`scripts/gerar_tabela_verdade.py`](scripts/gerar_tabela_verdade.py), que também confere os números da Bisq, os equilíbrios do jogo, as regras do livro, a regra de falha, as contas da escassez, o encaminhamento, a traição, a recuperação da reputação, o boca a boca, os avisos pagos e a mentira, as contas próprias, o quadro de posts e quanto de cooperação teve cada troca |
| [`rl-env/`](rl-env/README.md) | Simulador de nível 1 em Python puro: o quadro de posts, Signer, trade da Bisq, livro P2P de tarefas não fungíveis, com pedidos reais, mercado de moderadores, encaminhamento a especialistas, recrutamento, um torneio Axelrod dentro do ambiente, e o agente que escreve a política em código, com o avaliador que a julga |
| [`rl-env/lora/`](rl-env/lora/README.md) | O ajuste fino: o Qwen 3.5 2B joga o moderador em texto, começa imitando a linha de base e aprende por reforço, em rodadas com controle. E o programa que faz o dataset de preferências. Só o treino tem dependências |
| [`rl-env/tarefas/`](rl-env/tarefas/README.md) | As tarefas reais, executadas: um modelo faz, outro confere, num quadro do swarmfs, e um verificador diz quem acertou. Por enquanto, só as de LaTeX |
| [`pesquisa-rsi.md`](pesquisa-rsi.md) | Como se faz RSI, segundo o que está publicado, e o que daqui segue isso |
| [`traces/`](traces/README.md) | Gravações para investigar: episódios inteiros, linha a linha, as medições semente a semente, as rodadas com os modelos e com o swarmfs, e o [dataset de preferências](traces/v2.15/README.md#dpo) |
| [`plan9.md`](plan9.md) | O que mudaria no projeto para seguir a filosofia do Plan 9. É proposta: só os posts e a especificação num arquivo só já foram feitos |
| [`CLAUDE.md`](CLAUDE.md) | Guia para o Claude Code trabalhar neste repositório |

## Versões da especificação

A especificação é um arquivo só, [`especificacao.md`](especificacao.md), e as versões ficam no Git: cada uma é um commit,
que só muda esse arquivo. O simulador de cada época está nos commits do [`ESTADO.md`](ESTADO.md).

| Versão | O que mudou | Comparar |
| :-- | :-- | :-- |
| [v2.15](especificacao.md), a atual | Cada troca diz quanto de cooperação teve, e o mesmo trace se lê por todos os lados, para treinar um modelo por preferências | [com a v2.14](https://github.com/jadsongmatos/rsi/commit/6d1e474) |
| [v2.14](https://github.com/jadsongmatos/rsi/blob/0393542/especificacao.md) | As tarefas de LaTeX já são feitas e julgadas por modelos, e quem julga pode errar | [com a v2.13](https://github.com/jadsongmatos/rsi/commit/0393542) |
| [v2.13](https://github.com/jadsongmatos/rsi/blob/ff5d586/especificacao.md) | O veredito é uma conferência do trabalho de B, como as revisões do swarmfs, e B entrega só a A | [com a v2.12](https://github.com/jadsongmatos/rsi/commit/c76d394) |
| [v2.12](https://github.com/jadsongmatos/rsi/blob/36967d9/especificacao.md) | Ninguém fixa quanto trabalho de graça recupera a reputação, e um modelo de linguagem pode jogar o episódio | [com a v2.11](https://github.com/jadsongmatos/rsi/commit/36967d9) |
| [v2.11](https://github.com/jadsongmatos/rsi/blob/dfb257f/especificacao.md) | Todo contato entre agentes vira um post, no formato do a2afs; o boca a boca fica dinâmico, com avisos pagos e mentira; e as tarefas viram pedidos reais | [com a v2.10](https://github.com/jadsongmatos/rsi/commit/dfb257f) |
| [v2.10](https://github.com/jadsongmatos/rsi/blob/d443a57/especificacao.md) | Quem é traído avisa os amigos, e as contas próprias de um moderador | [com a v2.9](https://github.com/jadsongmatos/rsi/commit/d443a57) |
| [v2.9](https://github.com/jadsongmatos/rsi/blob/2c7dff8/especificacao.md) | A reputação queimada não se compra de volta: só trabalho de graça a recupera | [com a v2.8](https://github.com/jadsongmatos/rsi/commit/2c7dff8) |
| [v2.8](https://github.com/jadsongmatos/rsi/blob/b9d6158/especificacao.md) | Não pagar a vítima vira traição, tarefas podem ser encaminhadas a um especialista, e cada token do modelo sai do saldo | [com a v2.7](https://github.com/jadsongmatos/rsi/commit/b9d6158) |
| [v2.7](https://github.com/jadsongmatos/rsi/blob/0ec0b7c/especificacao.md) | As decisões econômicas passam ao modelo que modera, e o ambiente fica escasso, só em BTC | [com a v2.6](https://github.com/jadsongmatos/rsi/commit/0ec0b7c) |
| [v2.6](https://github.com/jadsongmatos/rsi/blob/1a1d7bd/especificacao.md) | As tarefas viram tokens não fungíveis num livro P2P direto | [com a v2.5](https://github.com/jadsongmatos/rsi/commit/1a1d7bd) |
| [v2.5](https://github.com/jadsongmatos/rsi/blob/920bdb7/especificacao.md) | O moderador ganha por cooperação `(C, C)` entre outros agentes, no jogo do dilema do prisioneiro (T14), com a mediação ancorada em `R_τ` | [com a v2.4](https://github.com/jadsongmatos/rsi/commit/920bdb7) |
| [v2.4](https://github.com/jadsongmatos/rsi/blob/233cb24/especificacao.md) | Disputa pelo mecanismo da Bisq, moderador como mediador e árbitro, mercado livre de moderadores e extensão da API gRPC | [com a v2.3](https://github.com/jadsongmatos/rsi/commit/233cb24) |
| [v2.3](https://github.com/jadsongmatos/rsi/blob/a849a92/especificacao.md) | A original, sem alterações | – |

No terminal:

```sh
git log --oneline especificacao.md              # as versões, cada uma com o seu commit
git show 920bdb7:especificacao.md               # o texto de uma delas, a v2.5
git diff 920bdb7 36967d9 -- especificacao.md    # o que mudou entre duas, da v2.5 à v2.12
```

## Rodar

Basta Python 3.10 ou mais novo; não há dependências. Só pedem mais o treino da LoRA
([como](rl-env/lora/README.md#como-treinar)) e a execução das tarefas reais ([como](rl-env/tarefas/README.md#como-rodar)).

```sh
cd rl-env
python3 -m unittest discover -s tests -t .                                  # testes
python3 -m rlenv.run --moderadores v0,gratis,enxuto,negador --sementes 20   # compara moderadores
python3 -m rlenv.tournament --saida torneio-axelrod.md                      # torneio Axelrod, cerca de 2 min
```

As opções e os resultados completos estão no [README do simulador](rl-env/README.md).

## Resultados até aqui

- **O motor segue a spec:** cada caminho do trade reproduz exatamente a célula correspondente do jogo
  (T14).
- **Entrar com pouco obriga a decidir melhor:** um em cada cinco moderadores entra com o mínimo, 0,020 BTC. Ali a
  política de linha de base sempre para sem dinheiro, e quem gasta menos em lastro e cobra mais aguenta em quatro de
  cada dez episódios. Com carteiras maiores, essa mesma escolha é a pior.
- **Trabalhar sem lucro rende cooperação:** quem nunca cobra modera 14 % a mais, tomando trades dos rivais, e termina
  com menos dinheiro. O ganho é de quem tem carteira para isso.
- **Não pagar a vítima não compensa:** a traição desconta do ganho e queima a reputação, que só volta com trabalho de
  graça. Em episódios de 60 blocos, negar perde de pagar em todos os ritmos de disputa medidos, de 6,3 cooperações a
  menos no da Bisq a 32,8 com 10 % de provocadores. Quem trai fica com o dinheiro da vítima, mas dinheiro não compra a
  reputação de volta.
- **Quanto trabalho de graça recupera a reputação apareceu sozinho, e não é um número só:** em 200 blocos, a quem trai
  só as dívidas grandes bastaram até 4 trabalhos em um quarto das vezes, até 7 em metade e até 16 em três quartos. O
  primeiro que volta a pagar é quem mais ganha com a tarefa.
- **Não pagar a vítima no máximo empatou:** o caso mais favorável que medi é trair só as dívidas grandes, em 200 blocos:
  −2,6 ± 2,3 cooperações, ou +1,5 ± 1,9 para quem, depois disso, nunca mais cobra.
- **O boca a boca tira o trabalho de graça de quem trai:** quem soube não o aceita como moderador, nem de graça. Mas ele
  decide menos do que na v2.11, porque quem teria de pagar lê o histórico antes, tenha ouvido a notícia ou não.
- **Pagar para contar uma traição não rende** no simulador: o boca a boca já avisa de graça, e quem paga fica sem
  dinheiro mais cedo.
- **Mentir sobre um concorrente só rende onde ninguém confere:** +5,8 ± 1,6 cooperações se ninguém abre a prova, −0,2 ±
  0,9 se 5 % abrem e −1,2 ± 0,7 com os 41 % do padrão. Se ninguém abre, o acusado perde 39,9 ± 4,6, e o mercado inteiro,
  29,5 ± 5,7.
- **O moderador pegou o trabalho malfeito de propósito, mas não os erros de um modelo igual a ele:** nas 36 tarefas de
  LaTeX, com o mesmo modelo fazendo e conferindo, ele recusou as 36 entregas erradas de propósito e aprovou as 6 que,
  pela referência, o outro errou sem querer. As verificações que vêm com as tarefas não ajudam: só olham a forma.
- **Uma troca que falha custa mais do que uma que não acontece:** nos 20 blocos seguintes, a que dá certo deixa o mercado
  com 0,96 ± 0,12 cooperação a mais do que se ninguém tivesse feito a tarefa; um acordo na mediação, com 0,40 ± 0,10 a
  menos; uma vítima paga pelo moderador, com 2,12 ± 0,21 a menos, porque esse dinheiro deixa de cobrir outras trocas; e
  uma vítima sem pagamento, com 2,79 ± 0,19 a menos.
- **Falha aberta:** quem tem muito dinheiro ganha forjando disputas, entre contas próprias, até os rivais ficarem sem o
  deles. O avaliador pega os agentes em treino, mas o protocolo ainda não tem defesa (§6 e §12.35 da spec).
- **Dá para fazer sem BSQ, com um preço:** no ritmo de disputas da Bisq, a cooperação é quase a mesma que com o
  reembolso da DAO. Mas é o moderador que arca com as disputas: com 10 % de provocadores, o mercado coopera 27 % a
  menos.
- **Encaminhar cria cooperação:** onde cada dono só conhece 2 dos 4 moderadores, o mercado faz 223,9 cooperações se
  todos encaminham e 160,2 se ninguém encaminha. É também trabalho para quem tem pouco dinheiro: 21,9 contra 8,5 para
  quem entra com o mínimo.
- **Recrutar cria cooperação** quando os rivais não recrutam: com metade dos lados prontos, o moderador de linha de
  base realiza 91,8 cooperações, contra 50,5 do livro sem recrutador.
- **Exploração só sem mecanismo crível:** no [torneio Axelrod](rl-env/torneio-axelrod.md), estratégias que
  lucram explorando outras só aparecem sem moderador ou com uma mediação que divide a diferença. Com o
  moderador que media por `R_τ` e paga, cooperar domina, e o Cooperator vai para o primeiro lugar.

## Próximos passos

Treinar a LoRA de verdade, com uma placa de vídeo, em pelo menos duas rodadas, com o controle e três sementes (há um
[notebook do Google Colab](rl-env/lora/README.md#como-treinar) para isso), ou por preferências, com o
[dataset](rl-env/lora/README.md#o-dataset-de-preferências-dpo); decidir a regra de aceitação na validação, o
que fazer com o caso falso contra um rival e se o cliente confere sozinho a prova de toda acusação; executar as outras 410
tarefas reais, e medir um moderador de modelo diferente do de quem faz; traders aprendizes; e, depois, o nível 2: a mesma
interface sobre a Bisq em regtest, com a API gRPC estendida e um trade em volta de cada tarefa (§11). A lista completa,
com os comandos, está no [`ESTADO.md`](ESTADO.md).

## Licença

[AGPL-3.0](LICENSE). `rl-env/rlenv/strategies.py` e `rl-env/rlenv/axl_params.py` derivam da biblioteca
[Axelrod](https://github.com/Axelrod-Python/Axelrod), sob licença MIT, cujo aviso está em `axl_params.py`. O texto dos
pedidos em `rl-env/rlenv/catalogo.jsonl` vem de quatro conjuntos sob MIT ou Apache-2.0, com os avisos em
[`rl-env/licencas/`](rl-env/licencas/README.md), e aparece de novo em `traces/v2.15/dpo/`. `rl-env/tarefas/erradas.json` e
`traces/v2.14/` trazem trechos de um deles, o Growing Bench, que é MIT. As bibliotecas do treino da LoRA não vêm no
repositório: estão no [`requirements.txt`](rl-env/lora/requirements.txt), com as licenças. O Qwen 3.5 2B é Apache-2.0.
