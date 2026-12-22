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

## Conteúdo

| Caminho | O que é |
| :-- | :-- |
| [`especificacao-v2.7.md`](especificacao-v2.7.md) | Especificação vigente: o que o modelo que modera decide e quando ele para (§8.4 e §7.2), o objetivo dele, as tarefas como tokens não fungíveis num livro P2P direto (§3.1), a máquina de estados do trade, o mercado de moderadores, a integração com a Bisq, o ambiente de RL (§10), a ordem de implementação (§11) e as decisões em aberto (§12) |
| [`especificacao-v2.6.md`](especificacao-v2.6.md) | Versão anterior: as tarefas viram tokens não fungíveis num livro P2P direto |
| [`especificacao-v2.5.md`](especificacao-v2.5.md) | Versão 2.5: o moderador ganha por cooperação `(C, C)` entre outros agentes, no jogo do dilema do prisioneiro (T14), com a mediação ancorada em `R_τ` |
| [`especificacao-v2.4.md`](especificacao-v2.4.md) | Versão 2.4: disputa pelo mecanismo da Bisq, moderador como mediador e árbitro, mercado livre de moderadores e extensão da API gRPC |
| [`especificacao-v2.3.md`](especificacao-v2.3.md) | Versão original, mantida sem alterações |
| [`tabela-verdade-sem-contestacao.md`](tabela-verdade-sem-contestacao.md) | Tabelas-verdade T0–T16 da v2.7, geradas por [`scripts/gerar_tabela_verdade.py`](scripts/gerar_tabela_verdade.py), que também confere os números da Bisq, os equilíbrios do jogo, as regras do livro e a regra de falha |
| [`rl-env/`](rl-env/README.md) | Simulador de nível 1 em Python puro: Signer, trade da Bisq, livro P2P de tarefas não fungíveis, mercado de moderadores, recrutamento e um torneio Axelrod dentro do ambiente |
| [`CLAUDE.md`](CLAUDE.md) | Guia para o Claude Code trabalhar neste repositório |

## Rodar

Basta Python 3.10 ou mais novo; não há dependências.

```sh
cd rl-env
python3 -m unittest discover -s tests -t .                                  # testes
python3 -m rlenv.run --populacao racional=0.5,provocador=0.5 --sementes 5   # compara moderadores
python3 -m rlenv.tournament --saida torneio-axelrod.md                      # torneio Axelrod, cerca de 2 min
```

As opções e os resultados completos estão no [README do simulador](rl-env/README.md).

## Resultados até aqui

- **O motor segue a spec:** cada caminho do trade reproduz exatamente a célula correspondente do jogo
  (T14).
- **Pagar sustenta a cooperação:** com metade de provocadores, o moderador que paga quando a regra manda
  modera 21,6 cooperações, e o que nega, 6,0. Dividir a diferença na mediação recria o dilema, e a banda
  de `R_τ` no Signer impede isso.
- **Recrutar cria cooperação:** com metade dos lados prontos, o moderador de linha de base realiza 89,6
  cooperações, contra 41,0 do livro sem recrutador. Só o livro P2P já mais que dobra os 18,0 de quando se
  encontravam apenas os dois lados prontos da mesma chegada.
- **Exploração só sem mecanismo crível:** no [torneio Axelrod](rl-env/torneio-axelrod.md), estratégias que
  lucram explorando outras só aparecem sem moderador ou com uma mediação que divide a diferença. Com o
  moderador que media por `R_τ` e paga, cooperar domina, e o Cooperator vai para o primeiro lugar.

## Próximos passos

Grupos sybil e cooperação fabricada, o ciclo de RSI (§10.6), traders aprendizes e, depois, o nível 2: a
mesma interface sobre a Bisq em regtest, com a API gRPC estendida (§11).

## Licença

[AGPL-3.0](LICENSE). `rl-env/rlenv/strategies.py` e `rl-env/rlenv/axl_params.py` derivam da biblioteca
[Axelrod](https://github.com/Axelrod-Python/Axelrod), sob licença MIT, cujo aviso está em `axl_params.py`.
