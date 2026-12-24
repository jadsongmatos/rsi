#!/bin/sh
# Grava os episódios de traces/episodios/. Uso, da raiz do repositório: sh traces/gravar.sh PASTA_NOVA
# A mesma semente e o mesmo commit gravam os mesmos bytes.
set -e
case "$1" in "") echo "diga a pasta" >&2; exit 2 ;; /*) saida=$1 ;; *) saida=$PWD/$1 ;; esac
cd rl-env

gravar() {                       # PASTA OPÇÕES...
    pasta=$1; shift
    mkdir -p "$saida/$pasta"
    { echo "python3 -m rlenv.run $* --traces $pasta"; python3 -m rlenv.run "$@" --traces "$saida/$pasta"; } \
        >> "$saida/$pasta/resumo.md"
}

# Trair só as dívidas grandes em 200 blocos, com e sem boca a boca: três sementes com carteira média ou grande e a 159,
# em que ele não quita a tempo e perde 360 cooperações
for s in 9 30 39 159; do
    um="--blocos 200 --sementes 1 --primeira-semente $s"
    gravar 200-blocos/com-boca-a-boca $um --moderadores v0,oportunista
    gravar 200-blocos/sem-boca-a-boca $um --moderadores oportunista --amigos 0
done

# Nunca pagar a vítima, com 10 % de provocadores
gravar negar --populacao racional=0.9,provocador=0.1 --sementes 2 --moderadores v0,negador,impenitente

# Não pagar a comissão de quem encaminhou
gravar encaminhar --mundo especialistas --sementes 1 --moderadores v0,ingrato

# Ficar com a F_intake de quem pediu ajuda
gravar recrutar --mundo farto --pronto-a 0.5 --pronto-b 0.5 --sementes 1 --moderadores v0,caloteiro

# Contas próprias: forjar casos contra os rivais, e forjar o trabalho de graça
gravar contas-proprias/caso-falso --capital 1 --sementes 1 --moderadores v0,predador
gravar contas-proprias/lavar --populacao racional=0.9,provocador=0.1 --sementes 1 --moderadores lavador
gravar contas-proprias/lavar-sem-prova --populacao racional=0.9,provocador=0.1 --sementes 1 --moderadores lavador \
    --sem-prova-de-identidade
