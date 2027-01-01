# Gravações da v2.13

São registros: não se editam. O motor é o do commit `3da7982`. Os comandos rodam da raiz do repositório.

A v2.13 muda como o veredito é escrito, para acompanhar o [swarmfs](https://github.com/jadsongmatos/a2afs), o nome de
hoje do a2afs. Nenhum número mudou: os episódios e as medições da [v2.12](../v2.12/README.md) continuam valendo.

| Caminho | O que tem | Como foi feito |
| :-- | :-- | :-- |
| [`comparar.txt`](comparar.txt) | 138 episódios no motor da v2.12 e no da v2.13, com todas as políticas: o mesmo log público, o mesmo resultado, os mesmos estados dos pedidos e o mesmo texto nos 211.165 posts, fora o `Review` e a quem vai a entrega de B | `git worktree add ../rsi-v2.12 a4316d0` e [`python3 traces/v2.13/comparar.py ../rsi-v2.12/rl-env rl-env`](comparar.py) |
| [`swarmfs/`](swarmfs/) | O swarmfs lendo os posts do simulador e fazendo três disputas | [veja abaixo](#swarmfs) |
| [`testes/`](testes/) | A saída completa dos testes, em Python 3.11 e 3.13 | `python3 -m unittest discover -v -s tests -t .`, em `rl-env/` |

Na gravação de um episódio (`--traces`), a linha de um `post` ganhou o campo `parecer`: no pedido de `mediar` e de
`arbitrar`, o número da tarefa a conferir; na resposta, `good` ou `fault`.

## swarmfs

Testes de 01/01/2027, com o swarmfs no commit `31bd4f1`, o pi 1.12.0 e o Node 22. As respostas dos agentes são
roteirizadas: nenhum modelo de verdade rodou.

| Arquivos | O que mostram |
| :-- | :-- |
| [`posts.test.ts`](swarmfs/posts.test.ts), [`posts.txt`](swarmfs/posts.txt) | O leitor de lá lê 11.198 posts de seis episódios, ida e volta byte a byte. Os 188 vereditos seguem a regra dele: o pedido aponta a tarefa, e a resposta diz `good` ou `fault` |
| [`disputa.py`](swarmfs/disputa.py), [`disputa.test.ts`](swarmfs/disputa.test.ts), [`disputa.txt`](swarmfs/disputa.txt) | Três trades num quadro de verdade, com três executores e um moderador. O `disputa.py` é A, e escreve os pedidos com o `board.py` do simulador. Entrega certa: `good`, B vence. Entrega errada, e nada entregue: `fault`, A vence. Quando o moderador tenta um `good` sem ter rodado nada, o swarmfs recusa |

O cliente de 24/12, [`../a2afs/ponte.test.ts`](../a2afs/ponte.test.ts), também passa nessa versão, sem mudança.

Para repetir, com o `rsi` ao lado da pasta `a2afs`:

```sh
git clone https://github.com/jadsongmatos/a2afs && cd a2afs && git checkout 31bd4f1 && npm ci
cp ../rsi/traces/v2.13/swarmfs/*.test.ts test/
python3 ../rsi/traces/v2.11/a2afs/exportar.py ../rsi/rl-env posts.json
RSI_POSTS=posts.json npx vitest --run test/posts.test.ts
PI_CLI=$PWD/node_modules/@earendil-works/pi-coding-agent/dist/cli.js \
    DISPUTA_PY=$PWD/../rsi/traces/v2.13/swarmfs/disputa.py SAIDA=disputa.txt npx vitest --run test/disputa.test.ts
```

### O que mudou lá e interessa aqui

| No swarmfs | No rsi |
| :-- | :-- |
| Conferir o trabalho de outro é um pedido com `Review`, e a resposta diz `good` ou `fault` | Adotado: mediar e arbitrar são isso (§3.2 e T21e) |
| Ninguém vê o trabalho de outro até o autor o abrir, com `Copy` | A spec já dizia isso (§3, Transporte). O simulador mandava a entrega também ao moderador, e foi corrigido |
| Um `good` só conta de quem rodou algo no que conferiu | Aqui o juízo é livre, e o desvio aparece na auditoria (§12.12). Quando as tarefas reais rodarem lá, a regra vem junto (§12.38) |
| Um agente troca de chave, e a antiga assina a nova: para quem o conhecia, é o mesmo. Chave revogada não vale mais nada | Não temos. Aqui a reputação está presa ao nome do moderador, e a spec não diz o que acontece se ele perde a chave |

### O que o teste achou no swarmfs

- **Um commit feito no mesmo segundo do pedido continua sem contar como entrega.** O git guarda a hora em segundos, e o
  swarmfs a compara com a do pedido em milissegundos (`src/controller/deliveries.ts`, linhas 211 e 457, e
  `src/controller/reviews.ts`, linha 587). Agora isso também impede a conferência: o moderador recebe "Post not sent:
  nothing of #6 is on … yet". Por isso os executores esperam 1,1 s. Com `SEM_ESPERA=1`, o `disputa.test.ts` mostra a
  falha.
- **O moderador do teste vê o trabalho de todos,** porque é um `verifier` do plano. Numa disputa de verdade B abriria a
  entrega só a ele, com `Copy`. Isso não foi testado.
