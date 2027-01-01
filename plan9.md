# O que mudaria no rsi para seguir a filosofia do Plan 9

É uma lista para decidir. Desde 24/12, com a v2.11, tudo o que um agente pede ou diz a outro é um post no formato do
a2afs, que hoje se chama swarmfs (§3.2 da especificação), então parte dos itens 7, 8, 9, 11 e 12 já está feita: cada um
diz o que falta.

## A ideia

O Plan 9 se apoia em três coisas [1]: todo recurso tem nome e acesso de arquivo; um protocolo só, o 9P, serve todos
eles; e cada processo monta a sua própria árvore, com o que ele pode ver.

No rsi de hoje os agentes conversam por posts em texto, mas o quadro é uma lista em Python, no mesmo processo que eles.
A política é uma classe que o motor chama, e o que ela não pode ver fica escondido por convenção e por um filtro de
código. Seguir o Plan 9 é servir o mercado como uma pasta de arquivos de texto. Moderar é ler e escrever nela, e o que
um agente não pode ver não está na pasta dele.

```
/mnt/rsi/                          servida por simfs (simulador) ou bisqfs (Bisq em regtest)
    clock                          bloco e turno; ler de novo espera o próximo
    log                            eventos públicos, um por linha, só acréscimo
    params                         friends=9 fonte=https://…
    mods                           mod=x services=Mi classe=codigo fee_bp=100
    board/<seq>                    os posts, como no swarmfs: listagens, pedidos, respostas e avisos
    book/<token>/{S,prazo,preco,mods}
    trade/<n>/{termos,estado,resultado}
    eu/{saldo,extrato,divida,correio,ctl}     cada agente só vê o seu
/mnt/juiz/                         G_i e verdade-base; nenhum agente monta
```

## A lista

Tamanho: **P**, um arquivo; **M**, alguns módulos e os testes deles; **G**, um programa novo.

### A fronteira entre o agente e o ambiente

| # | Hoje | Como ficaria | O que se ganha | |
| --: | :-- | :-- | :-- | :-- |
| 1 | A política é uma classe de `moderators.py`, com uma porta só: `read(me, post)`, chamada por `Env.read` | Um programa à parte: lê os posts de `eu/correio` e escreve a resposta | Qualquer linguagem serve, inclusive o próprio modelo jogando ao vivo; política que trava não derruba o mercado | M |
| 2 | `view.ModView` entrega cópias do que ele pode ver | Cada moderador monta só a pasta dele e o que é público | O que não está montado não existe. O swarmfs já lista, em `agents/<id>/ns`, o que os outros abriram a cada um | M |
| 3 | `ciclo/avaliar.py` lê o código da política nova com umas 180 linhas de regras (`IMPORTS`, `PROIBIDOS`), e avisa que não é um sandbox | Sai: os itens 1 e 2 fazem o isolamento | Menos código, e a proteção deixa de depender de prever cada truque | M |
| 4 | `G`, `gt`, `false_cases` e `Trade.owner` moram no mesmo objeto que atende a política | `/mnt/juiz`, de outro usuário | A nota não fica ao alcance de quem é avaliado | P |
| 5 | `signer.py` são funções que o motor chama | Um processo que guarda as chaves e assina ou recusa, como o factotum [2]; a recusa é um erro de escrita com o nome da regra | A chave nunca passa pela política, nem no nível 2 | M |

### O mercado como arquivos

| # | Hoje | Como ficaria | O que se ganha | |
| --: | :-- | :-- | :-- | :-- |
| 6 | `log.PublicLog` é uma lista na memória, com contadores | Um arquivo só de acréscimo; `sigma_hat` e as outras estimativas viram filtros que o leem | Cada trader pode julgar a reputação do seu jeito. O `--traces` já grava o episódio assim, mas só no fim | M |
| 7 | Listar, contrapropor e responder já são posts (`tarefa`, `preço`), mas só o motor os escreve | `board/` montado: quem escreve um post nele lista ou contrapropõe | Dá para negociar pelo terminal, com `cat` e `echo` | M |
| 8 | Os Estados 2 a 5 são métodos de `Env`, que publicam cada passo no quadro, com o estado do pedido | `trade/<n>/estado`; lê-lo espera a próxima mudança | Cada estado da spec vira uma linha que se lê | M |
| 9 | Recrutar e encaminhar já são pedidos no quadro, mas quem os procura e entrega é o motor | Recrutador e especialista são clientes comuns da mesma árvore | Um papel novo não exige mexer no motor | M |
| 10 | `ModAccount.move` soma em `flows` | `eu/extrato`: uma linha por movimento, com o motivo e o saldo | O dinheiro se confere com `awk` | P |
| 11 | O corpo de todo post já é `atributo=valor`, como no ndb [3]; `market.Offer` e `Params` ainda são dataclasses | Oferta e parâmetros no mesmo formato, que se procura por atributo | Um formato só | P |
| 12 | A notícia de uma traição já corre por posts, e cada leitor confere, acredita ou não e repassa; mas quem decide por ele é o motor, por sorteio | Cada um lê o próprio `correio` e decide se acredita, se boicota e a quem repassa | O boca a boca passa a ser dos agentes, não do ambiente | M |

### Configuração e documentos

| # | Hoje | Como ficaria | O que se ganha | |
| --: | :-- | :-- | :-- | :-- |
| 13 | `params.py` e `worlds.py` têm os números; a fonte de cada um está na spec | Um arquivo de texto por mundo, cada número com `fonte=` ou `suposicao=` | A tabela do §10.7 sai do mesmo arquivo que o simulador lê | P |
| 14 | "Depois de mudar o motor, rode de novo" é uma regra do `CLAUDE.md` | Um `mkfile` diz de que cada documento gerado depende [4] | Ninguém precisa lembrar | P |
| 15 | O README do simulador tem mais de 500 linhas | Uma página de manual curta por programa | Acha-se o que se procura | P |
| 16 | Cada versão da spec é um arquivo | Um arquivo só; as versões antigas ficam no git | **Feito** em 01/01/2027, a seu pedido: cada versão é um commit | P |

### Programas

| # | Hoje | Como ficaria | O que se ganha | |
| --: | :-- | :-- | :-- | :-- |
| 17 | `run.py`, `tournament.py` e `ciclo/avaliar.py` rodam, resumem, comparam e formatam. O intervalo de confiança é calculado de dois jeitos (`run.paired` e `avaliar.ic`) | Um programa roda e escreve uma linha por episódio; outro compara; outro formata a tabela | Uma conta só, e cada etapa pode ser trocada | M |
| 18 | `ciclo/rodar_pi.py` roda um agente sozinho | A geração vira uma run do swarmfs, com quem escreve e quem confere na mesma árvore. Conferir lá já é um pedido, com `good` ou `fault` na resposta, e ele recusa o `good` de quem não rodou nada | Dois agentes cooperando na tarefa, que é o tema do projeto | M |
| 19 | O nível 2 ainda não existe | `bisqfs`: a mesma árvore, por um programa que fala gRPC com a Bisq | A política treinada no simulador modera em regtest sem mudar uma linha | G |

O item 19 é o maior ganho. No Plan 9, tanto faz para quem usa se o serviço vem do kernel, de um programa ou de outra
máquina [1]; aqui, tanto faria se o mercado é o simulador ou a Bisq.

## O que já está no espírito

- Só biblioteca padrão, e tudo é texto no git.
- O dinheiro tem uma porta só (`ModAccount.move`), toda decisão também (`Env.read`), e toda conversa também
  (`Env.post`). São os lugares onde o corte dos itens 1, 7 e 10 entra.
- Um protocolo só para tudo o que os agentes pedem e dizem, no formato de posts do swarmfs.
- O Signer recusa com o nome da regra (`Refused`).
- Cada sorteio tem nome próprio, então o mesmo episódio sai igual em qualquer máquina.

## O que eu não mudaria

- **Os traders** continuam num programa só. São uns 960 por episódio, e um processo para cada um custaria sem dar nada
  em troca.
- **O relógio de turnos e a fila de eventos** ficam: são o miolo do servidor.
- **Python e satoshis inteiros.** A filosofia não pede C nem rodar no Plan 9. No Linux, o 9P se monta com o `9pfuse`.
- **A spec como oráculo dos testes.**

## Quanto custa em velocidade

Medi 72 µs por pergunta e resposta num soquete Unix, no formato do 9P. Um episódio de 60 blocos tem de 370 a 900
decisões dos quatro moderadores e leva 0,29 s, então a fronteira acrescenta de 0,03 a 0,07 s. São números da v2.10.
Falta somar o custo de escrever e ler o texto de cada pergunta, que não medi.

## Por onde começar

1. **13 e 14**, que são pequenos e não mexem no motor.
2. **1, 2 e 4**, com a política num processo à parte. Depois o **3** sai de graça.
3. **6 a 12**, o `simfs`. O swarmfs já serve uma árvore assim, com quadro, tarefas, contatos e correio, e lê os posts do
   rsi sem mudança. Dá para montar as duas lado a lado: a economia em `/mnt/rsi`, o trabalho no swarmfs.
4. **5** e **19**, junto com o nível 2.

Fontes: [1] [Plan 9 from Bell Labs](https://9p.io/sys/doc/9.html); [2]
[Security in Plan 9](https://9p.io/sys/doc/auth.html); [3]
[The Organization of Networks in Plan 9](https://9p.io/sys/doc/net/net.html); [4]
[Maintaining Files on Plan 9 with Mk](https://9p.io/sys/doc/mk.html).
