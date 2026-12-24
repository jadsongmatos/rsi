# O a2afs falando com um cliente em Python

Teste de 24/12/2026: um programa em Python, só com a biblioteca padrão, pede uma tarefa com prazo a um enxame do
[a2afs](https://github.com/jadsongmatos/a2afs) e acompanha a entrega. O a2afs serve o enxame como arquivos por 9P. Passou
com o a2afs no commit `ad4a247` e o pi 1.10.0, o mesmo do ciclo de RSI. As respostas dos agentes são roteirizadas: nenhum
modelo de verdade rodou.

| Arquivo | O que é |
| :-- | :-- |
| [`p9.py`](p9.py) | O cliente 9P. Escreve o pedido em `board/post` e lê `status`, `out`, `artifacts/ndb` e `json` da tarefa |
| [`ponte.test.ts`](ponte.test.ts) | O teste: sobe o enxame com `pi --mode rpc`, aprova o plano e chama o `p9.py` |
| [`saida.txt`](saida.txt) | O que saiu: o pedido, a tarefa concluída, o commit entregue e a tarefa em JSON do A2A |

Para repetir: copie `ponte.test.ts` para `test/` num clone do a2afs com as dependências instaladas e rode

```sh
PI_CLI=/caminho/de/pi-coding-agent/dist/cli.js P9_PY=/caminho/de/rsi/traces/a2afs/p9.py npx vitest --run test/ponte.test.ts
```

## O que corresponde a quê

| No rsi | No a2afs |
| :-- | :-- |
| Tarefa: token único, com contexto e prazo (§3.1) | `tasks/<n>/`: `in`, `Due:` e o id `<execução>/<n>` |
| A pede e B entrega | Post `brief`; post `result` e `artifacts/<k>/files`, cada um um commit |
| Recusa e prazo vencido | Post `reject`; estado `canceled` |
| Encaminhar a um especialista (§8.6) | `Whole: yes`: a tarefa passa inteira a outro agente |
| Mercado de moderadores (§8) | O registro do host, a consulta em `cs` e as fichas assinadas |
| Log íntegro e Nostr (§12.9) | Uma chave por agente e `board/events`, com cada post assinado |
| Tokens do modelo saem do saldo (§10.8) | `tokens=` e `cost=` no `status` de cada agente |
| Os amigos de quem foi traído (§8.3) | Os contatos de cada agente e as apresentações |

O a2afs não tem preço, escrow, contraproposta, moderador nem dinheiro: isso continua no rsi. E `completed` lá diz que o
trabalho acabou, não que alguém o conferiu, que é justamente o papel do moderador.

## Como usar no projeto, em ordem

1. **Tarefas reais.** Hoje a tarefa do simulador é uma conta de brinquedo. O rsi abriria o trade, escreveria o `brief` com o
   prazo e, na entrega, o validador da classe decidiria se ela vale. Isso cabe antes da Bisq em regtest.
2. **A equipe que escreve políticas (§10.6).** Um agente escreve a política e outro roda os testes e o avaliador. Quem
   aprova continua sendo o `ciclo.avaliar`. O plano precisa de `pi --mode rpc`, porque no modo JSON não há quem o aprove.
   Com um modelo em fila, aumente `modelSilenceS` (o padrão é 240 s).
3. **Identidade e log assinado**, para a parte Nostr da spec, que ainda não tem código.

## O que o teste achou

- **Um commit feito no mesmo segundo do pedido não aparece como entregue.** O git guarda a hora em segundos, e
  `src/controller/deliveries.ts` (linha 405) a compara com a do pedido em milissegundos. O `ponte.test.ts` espera 1,1 s por isso.
  Um modelo de verdade demora mais do que isso, mas um programa que responda na hora cai nesse caso.
- **A pasta de cada agente é uma proteção contra engano, não um sandbox,** como a documentação dele diz. Política escrita
  por outro modelo continua precisando de um contêiner.
