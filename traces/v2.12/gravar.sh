#!/bin/sh
# Grava os episódios de traces/v2.12/episodios/. Uso, da raiz do repositório: sh traces/v2.12/gravar.sh PASTA_NOVA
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

# Nunca pagar a vítima, com 10 % de provocadores: a disputa seguinte chega antes de alguém voltar a pagá-lo
gravar negar --populacao racional=0.9,provocador=0.1 --sementes 1 --primeira-semente 1 \
    --moderadores v0,negador,impenitente

# Trair só as dívidas grandes em 200 blocos: a semente em que ele mais ganhou (89), uma das em que mais perdeu (12) e a
# 155, que também está em traces/v2.11, com um número fixo de trabalhos de graça
for s in 89 12 155; do
    um="--blocos 200 --sementes 1 --primeira-semente $s"
    gravar 200-blocos/padrao $um --moderadores v0,oportunista
    gravar 200-blocos/ninguem-fica-sabendo $um --moderadores oportunista --amigos 0
    gravar 200-blocos/quem-ouviu-nao-volta $um --moderadores oportunista --amigos-nao-voltam
done

# Não pagar a comissão de quem encaminhou
gravar encaminhar --mundo especialistas --sementes 1 --moderadores v0,ingrato

# Ficar com a F_intake de quem pediu ajuda
gravar recrutar --mundo farto --pronto-a 0.5 --pronto-b 0.5 --sementes 1 --moderadores v0,caloteiro
