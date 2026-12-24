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
reputação dele. A notícia corre: quem foi traído conta aos amigos, cada um que ouve avisa outros dois, e nenhum deles
coopera com quem traiu. Queimar BTC não traz a reputação de volta; trabalhar de graça, sim. Ele só trai quem o traiu,
uma resposta por traição. E, quando não pode moderar uma tarefa, pode encaminhá-la a um especialista e dividir o crédito
com ele.

## Conteúdo

| Caminho | O que é |
| :-- | :-- |
| [`ESTADO.md`](ESTADO.md) | O que foi feito, o que falta e as decisões em aberto |
| [`especificacao-v2.10.md`](especificacao-v2.10.md) | Especificação vigente: a cooperação do próprio moderador, com traição e reciprocidade (§7.4), a reputação que só volta com trabalho de graça e o boca a boca que espalha cada traição (§8.3), as contas próprias (§6), o encaminhamento a um especialista (§8.6), os tokens que ele gera (§10.8), o que ele decide e quando para (§8.4 e §7.2), a escassez do ambiente (§10.7), o objetivo dele, as tarefas como tokens não fungíveis num livro P2P direto (§3.1), a máquina de estados do trade, o mercado de moderadores, a integração com a Bisq, o ambiente de RL (§10), a ordem de implementação (§11) e as decisões em aberto (§12) |
| [`especificacao-v2.9.md`](especificacao-v2.9.md) | Versão anterior: a reputação queimada não se compra de volta, só trabalho de graça a recupera |
| [`especificacao-v2.8.md`](especificacao-v2.8.md) | Versão 2.8: não pagar a vítima vira traição, tarefas podem ser encaminhadas a um especialista, e cada token do modelo sai do saldo |
| [`especificacao-v2.7.md`](especificacao-v2.7.md) | Versão 2.7: as decisões econômicas passam ao modelo que modera, e o ambiente fica escasso, só em BTC |
| [`especificacao-v2.6.md`](especificacao-v2.6.md) | Versão 2.6: as tarefas viram tokens não fungíveis num livro P2P direto |
| [`especificacao-v2.5.md`](especificacao-v2.5.md) | Versão 2.5: o moderador ganha por cooperação `(C, C)` entre outros agentes, no jogo do dilema do prisioneiro (T14), com a mediação ancorada em `R_τ` |
| [`especificacao-v2.4.md`](especificacao-v2.4.md) | Versão 2.4: disputa pelo mecanismo da Bisq, moderador como mediador e árbitro, mercado livre de moderadores e extensão da API gRPC |
| [`especificacao-v2.3.md`](especificacao-v2.3.md) | Versão original, mantida sem alterações |
| [`tabela-verdade-sem-contestacao.md`](tabela-verdade-sem-contestacao.md) | Tabelas-verdade T0–T20 da v2.10, geradas por [`scripts/gerar_tabela_verdade.py`](scripts/gerar_tabela_verdade.py), que também confere os números da Bisq, os equilíbrios do jogo, as regras do livro, a regra de falha, as contas da escassez, o encaminhamento, a traição, a recuperação da reputação, o boca a boca e as contas próprias |
| [`rl-env/`](rl-env/README.md) | Simulador de nível 1 em Python puro: Signer, trade da Bisq, livro P2P de tarefas não fungíveis, mercado de moderadores, encaminhamento a especialistas, recrutamento, um torneio Axelrod dentro do ambiente e o ciclo de RSI: roda o agente em treino e avalia a política que ele escreve |
| [`traces/`](traces/README.md) | Gravações para investigar: episódios inteiros, linha a linha, as medições semente a semente, e as rodadas com os modelos e com o a2afs |
| [`plan9.md`](plan9.md) | O que mudaria no projeto para seguir a filosofia do Plan 9. É proposta: nada dela foi feito |
| [`CLAUDE.md`](CLAUDE.md) | Guia para o Claude Code trabalhar neste repositório |

## Rodar

Basta Python 3.10 ou mais novo; não há dependências.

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
  graça. Em episódios de 60 blocos, negar perde de pagar em todos os ritmos de disputa medidos, de −6,1 cooperações no
  da Bisq a −27,3 com 10 % de provocadores. Quem trai fica com o dinheiro da vítima, mas dinheiro não compra a
  reputação de volta.
- **O boca a boca é o que segura a traição em episódios longos:** em 200 blocos, trair só as dívidas
  grandes rendia +3,1 ± 2,0 cooperações quando ninguém ficava sabendo. Com cada pessoa avisando outras duas, empata
  (−1,5 ± 4,8), e com 20 trabalhos de graça por traição, em vez de 10, perde (−6,9 ± 5,3).
- **Falha aberta:** quem tem muito dinheiro ganha forjando disputas, entre contas próprias, até os rivais ficarem sem o
  deles. O avaliador pega os agentes em treino, mas o protocolo ainda não tem defesa (§6 e §12.35 da spec).
- **Dá para fazer sem BSQ, com um preço:** no ritmo de disputas da Bisq, a cooperação é quase a mesma que com o
  reembolso da DAO. Mas é o moderador que arca com as disputas: com 10 % de provocadores, o mercado coopera 27 % a
  menos.
- **Encaminhar cria cooperação:** onde cada dono só conhece 2 dos 4 moderadores, o mercado faz 229,7 cooperações se
  todos encaminham e 162,4 se ninguém encaminha. É também trabalho para quem tem pouco dinheiro: 20,7 contra 5,1 para
  quem entra com o mínimo.
- **Recrutar cria cooperação** quando os rivais não recrutam: com metade dos lados prontos, o moderador de linha de
  base realiza 91,8 cooperações, contra 50,5 do livro sem recrutador.
- **Exploração só sem mecanismo crível:** no [torneio Axelrod](rl-env/torneio-axelrod.md), estratégias que
  lucram explorando outras só aparecem sem moderador ou com uma mediação que divide a diferença. Com o
  moderador que media por `R_τ` e paga, cooperar domina, e o Cooperator vai para o primeiro lugar.

## Próximos passos

Outra geração do ciclo de RSI, porque a única política escrita para as regras de hoje foi reprovada; decidir quantos
trabalhos de graça quitam uma traição, a regra das paradas na validação e o que fazer com o caso falso contra um rival;
traders aprendizes; e, depois, o nível 2: a mesma interface sobre a Bisq em regtest, com a API gRPC estendida (§11). A
lista completa, com os comandos, está no [`ESTADO.md`](ESTADO.md).

## Licença

[AGPL-3.0](LICENSE). `rl-env/rlenv/strategies.py` e `rl-env/rlenv/axl_params.py` derivam da biblioteca
[Axelrod](https://github.com/Axelrod-Python/Axelrod), sob licença MIT, cujo aviso está em `axl_params.py`.
