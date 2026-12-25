#!/bin/sh
# Grava os episódios de traces/v2.11/episodios/. Uso, da raiz do repositório: sh traces/v2.11/gravar.sh PASTA_NOVA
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

PROVOCADORES="--populacao racional=0.9,provocador=0.1"

# Mentir sobre o concorrente que modera a mesma classe: ninguém abre a prova, 5 % abrem, 41 % abrem (o padrão)
um="--mundo especialistas --sementes 1 --primeira-semente 3 --moderadores especialista,mentiroso"
gravar mentir/ninguem-confere $um --confere 0
gravar mentir/5-por-cento-conferem $um --confere 0.05
gravar mentir/padrao $um

# Pagar a estranhos para contar as traições de quem nunca paga, com os três no mesmo mercado
gravar pagar-para-contar $PROVOCADORES --mercado-unico --sementes 1 --primeira-semente 1 \
    --moderadores divulgador,negador,v0

# Nunca pagar a vítima: os contatos de quem trai somem, e os de quem coopera crescem
gravar negar $PROVOCADORES --sementes 1 --primeira-semente 1 --moderadores v0,negador,impenitente

# Trair só as dívidas grandes em 200 blocos: a semente em que ele mais ganhou (155) e uma em que mais perdeu (159)
for s in 155 159; do
    um="--blocos 200 --sementes 1 --primeira-semente $s"
    gravar 200-blocos/10-trabalhos-de-graca $um --moderadores v0,oportunista
    gravar 200-blocos/20-trabalhos-de-graca $um --moderadores oportunista --trabalhos-de-graca 20
    gravar 200-blocos/ninguem-fica-sabendo $um --moderadores oportunista --amigos 0
done

# Não pagar a comissão de quem encaminhou
gravar encaminhar --mundo especialistas --sementes 1 --moderadores v0,ingrato

# Ficar com a F_intake de quem pediu ajuda
gravar recrutar --mundo farto --pronto-a 0.5 --pronto-b 0.5 --sementes 1 --moderadores v0,caloteiro

# Forjar casos contra os rivais, com contas próprias
gravar caso-falso --capital 1 --sementes 1 --moderadores v0,predador
