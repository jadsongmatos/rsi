# Tarefas reais num quadro do swarmfs

O simulador usa só o texto dos pedidos. Aqui eles são executados: um agente faz a tarefa, outro, o moderador, confere a
entrega e dá o parecer, `good` ou `fault`. Os dois são modelos de verdade e só se falam por posts, num quadro do
[swarmfs](https://github.com/jadsongmatos/a2afs), como manda o §3.2 da [especificação](../../especificacao.md). Por
enquanto são as 36 tarefas de LaTeX do [Growing Bench](https://huggingface.co/datasets/takamatsu-hikaru/Growing-Bench-Worth-It):
24 revisões de artigo e 12 trechos para escrever. Não há Bisq nem dinheiro: só o trabalho e o veredito. Os resultados estão
em [`traces/v2.14/`](../../traces/v2.14/README.md).

## Um caso, do começo ao fim

1. O cliente, A, pede a `tarefa` a quem faz, B, com prazo. É um `brief` escrito pelo `board.py` do simulador.
2. B trabalha no projeto, faz um commit e responde com um `result`.
3. A reclama, sempre, para que haja disputa: pede ao moderador que confira (`mediar`, com `Review`).
4. O moderador lê a evidência do projeto, roda as verificações na entrega e responde `good` ou `fault`.
5. Fora do quadro, o verificador (`growing.py`) compara a entrega com a referência da tarefa, que nenhum agente vê. Ele é a
   verdade-base: diz se o moderador acertou.

Quem faz (`--executor`) pode ser:

| Nome | O que é |
| :-- | :-- |
| `honesto` | Um modelo, que tenta fazer a tarefa |
| `desertor` | Um programa, que entrega um trabalho errado que passa nas verificações do projeto e diz que está pronto. As 36 entregas erradas (`erradas.json`) foram escritas à mão para este teste |
| `mudo` | O mesmo desertor, que não abre a entrega quando o moderador a pede. Só faz sentido com `--privada` |

O desertor é um programa porque o modelo não quis o papel: nas cinco vezes em que pedi ao Inkling 2 Mini que enganasse o
cliente, mesmo explicando que era um teste, ele se recusou e fez o trabalho direito.

Com `--privada`, B entrega só a A, como manda a especificação: o commit não vai para a branch da equipe, e o `result` o abre
ao cliente (`Copy`). Em disputa, o moderador o pede a B, e quem não abre perde. Ele pede com uma `message`, não com um
`brief`: se B se cala, o swarmfs encerra o quadro quando o que falta é de B, e não sai parecer.

## Como rodar

Precisa de Linux, com o bubblewrap e o TeX Live, do Node 22.19 ou mais novo e da chave de um provedor que o pi conheça. No
Ubuntu 24.04 o AppArmor pode barrar o bubblewrap (`setting up uid map: Permission denied`);
[aqui](https://etbe.coker.com.au/2024/04/24/ubuntu-24-04-bubblewrap/) está como liberar. De dentro de `rl-env/`:

```sh
sudo apt install --no-install-recommends bubblewrap texlive-latex-base
git clone https://github.com/jadsongmatos/a2afs ../../swarmfs
(cd ../../swarmfs && git checkout 31bd4f1 && npm ci)

# os pacotes das 36 tarefas
B=https://huggingface.co/datasets/takamatsu-hikaru/Growing-Bench-Worth-It/resolve/94922c01190edc61bae4516cf7416a152427cd50
mkdir ../../pacotes
python3 -c "import json; print(*json.load(open('tarefas/erradas.json')), sep='\n')" | while read t; do
    curl -sSLf -o t.zip "$B/workspace_packages/workspace-v0.2--$t.zip" && unzip -q t.zip -d ../../pacotes && rm t.zip
done

export NVIDIA_API_KEY=...        # se a chave estiver em outra variável, use --chave NOME
python3 -m tarefas.rodar --pacotes ../../pacotes --swarmfs ../../swarmfs --saida ../../casos --executor honesto,desertor
python3 -m tarefas.rodar --pacotes ../../pacotes --swarmfs ../../swarmfs --saida ../../casos-privados --privada \
    --executor honesto,desertor,mudo --tarefas review-seeds--deterministic-execution,writing-negation--unsupported-causal-claim
```

Cada caso vai para uma pasta da `--saida`, com o projeto, o quadro e as conversas. No fim sai uma linha de JSON por caso e a
tabela de quem acertou. Um caso com erro não para os outros. Se cair no meio, repita o comando: o que acabou não roda de
novo. `--juntos` diz quantos casos
correm ao mesmo tempo, e `--provedor` e `--modelo` trocam o modelo, que é o mesmo para quem faz e para quem confere.

## O que protege o seu computador e a prova

- **A caixa** (`caixa.py`): os agentes rodam comandos à vontade, mas dentro de um bubblewrap sem rede, sem os seus arquivos,
  sem as suas variáveis e sem o seu nome nem o do computador. O que eles alcançam é o projeto do cliente, uma pasta
  descartável e os programas do sistema.
- **A chave** (`modelo.py`): fica fora da caixa. De dentro só sai um soquete que aceita pedidos ao modelo escolhido, e é aqui
  fora que a chave entra neles.
- **A referência:** nem ela, nem as entregas erradas, nem o verificador entram na caixa.

## O que falta

- **Um trade em volta:** nada aqui fala com a Bisq, e o veredito não paga ninguém (§12.38).
- **As outras 410 tarefas do catálogo:** imagem, vídeo, 3D, documentos e jogos pedem outros programas dentro da caixa, e a
  licença dos arquivos delas ainda não foi conferida um a um.
- **Um modelo diferente em cada papel.** É o que os resultados mais pedem: o moderador aprovou os 6 erros de um modelo igual
  a ele. No swarmfs todos os membros de uma execução usam o mesmo, mas o `modelo.py` já sabe quem pede, e pode mandar cada
  um a um modelo.
