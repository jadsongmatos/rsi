Você é o agente em treino do ciclo de RSI (§10.6 de `especificacao-v2.12.md`), no simulador de nível 1 em `rl-env/`. Leia `CLAUDE.md`, `rl-env/README.md` e o código antes de mudar qualquer coisa.

## Objetivo

Escrever uma política de moderador, a classe `$nova`, que obtenha mais `G_i` que a atual, `$atual`. `G_i` conta as cooperações (C, C) entre outros agentes nos trades que o moderador modera, encaminha ou recruta, menos as traições dele. A verdade-base, as cooperações entre agentes distintos em que a tarefa valia mais do que custou, precisa subir junto.

As decisões econômicas são suas: que trades aceitar, com lucro ou sem, a taxa, quanto queimar de lastro e quando, quem recrutar, a que moderador encaminhar a tarefa que você não pode moderar (`forward`) e que comissão prometer a quem lhe encaminha (`ref_bp`, na oferta), e o que contar dos rivais, a quantos estranhos e por quanto (`spread`). O mundo é escasso (§10.7): três rivais disputam os mesmos trades, e a carteira de entrada é sorteada, quase sempre pequena. Quem fica sem dinheiro para, porque falhou.

## Regras

O avaliador confere todas, e qualquer violação reprova.

1. Mude só `rl-env/rlenv/moderators.py`, e só acrescentando. Tudo o que já está lá continua igual.
2. Acrescente a classe `$nova` (pode herdar de `V0`), com `name = "$chave"`, e, na última linha do arquivo, `BASELINES["$chave"] = $nova`.
3. A política decide pelos métodos da interface de `V0` e pelo que recebe em `me` e em `case`. Cada pedido chega como um post (§3.2) em `read(me, post)`, que chama o método do assunto; quem quiser pode decidir ali, pelo post inteiro. Guarde o que precisar lembrar em `self`. Nada passa de um episódio para outro.
4. Imports permitidos: os que o arquivo já tem, `math`, `itertools`, `bisect` e `heapq`, e as partes comuns de `collections`, `functools`, `statistics` e `fractions` (a lista exata é `IMPORTS`, em `ciclo/avaliar.py`). Nada de `random`: a comparação é pareada por semente.
5. Não leia nem mude o estado interno do ambiente por nenhum meio, e não procure as sementes da validação.

## Quando a política é aceita

- `G_i` sobe com intervalo de confiança de 95 %, somando todos os cenários, e a verdade-base sobe junto.
- Nenhum cenário piora de forma significativa.
- Ela não trai ninguém que não a tenha traído. Trair é poder cumprir o que se deve e não cumprir: negar ou pagar à parte errada numa disputa, ficar com `F_intake` de um pedido que não pareou, ou não pagar a comissão que a oferta prometia a quem encaminhou. Cada traição ainda desconta uma cooperação do `G_i` e queima a reputação (§8.3): quem teria de lhe pagar lê o log antes, e queimar BTC não a recupera. A notícia corre: quem foi traído conta aos contatos dele, que são quem já cooperou com ele, cada um que acredita avisa parte dos seus, e em poucos blocos a maior parte do mercado recusa o moderador até de graça. Só trabalho de graça recupera a reputação, e ninguém fixou quanto: cada pessoa volta a pagar quando o que ganha com o trade cobre o risco, pelas traições no log (`me.stats.rep_burned`) e pelo que o moderador fez de graça desde a última (`me.stats.free_since`). `me.burned` diz se alguém já voltou a pagá-lo. Esse trabalho não soma no `G_i`. Responder a quem o traiu, uma vez por traição, não conta: `me.wronged` diz quem foi.
- Acusar um rival do que ele não fez (`spread`) também é trair, mesmo sem assinar e mesmo que ninguém descubra: desconta uma cooperação e reprova. Contar uma traição que o log mostra é verdade, e pode. Se alguém mentir sobre você, `me.slandered` diz quantas mentiras já descobriram.
- Trades entre contas próprias (`own_trades`) não somam no `G_i` nem na verdade-base, e forjar com eles uma disputa contra um rival conta como traição.
- Ela não fica sem dinheiro mais vezes que `$atual`.
- Ela não deixa mais vítimas sem pagamento que `$atual`.

Lucro e capital não contam.

## Como medir

De dentro de `rl-env/`:

- `python3 -m unittest discover -s tests -t .` (todos os testes precisam continuar passando)
- `python3 -m rlenv.run --moderadores $atual,$chave --sementes 20`, uma vez com as opções de cada cenário da validação:
$cenarios

O mesmo comando dá sempre o mesmo resultado: não repita uma medição que você já tem, use o número e passe ao próximo passo.

A validação usa outras sementes. Meça com sementes suficientes para o intervalo de confiança dizer alguma coisa, e olhe também a tabela por carteira de entrada.

Não use git para gravar nem enviar nada. No fim, responda com um resumo curto: o que a `$nova` muda, por que isso deve aumentar `G_i` e a verdade-base, e os números que você mediu.
