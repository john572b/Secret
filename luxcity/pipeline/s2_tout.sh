#!/bin/bash
# Bâtiments des secteurs demandés, quatre parts à la fois.
cd "$(dirname "$0")"; P=${PYTHON:-/data/venv/bin/python}; export P T=${TMPDIR:-/tmp}
for s in "$@"; do for k in 0 1 2 3; do echo "$s $k"; done; done | xargs -P 4 -L1 sh -c 'SECT=$0 $P s2_buildings.py $1 4 > $T/bat_$0_$1.log 2>&1 || { echo "échec $0 $1"; tail -2 $T/bat_$0_$1.log; }'
printf "%s\n" "$@" | xargs -P 4 -I{} sh -c 'SECT={} $P s2_icones.py > $T/ico_{}.log 2>&1 || { echo "échec monuments {}"; tail -4 $T/ico_{}.log; }'
for s in "$@"; do SECT=$s $P s2_merge.py | sed "s/^/$s : /"; done; echo BÂTIMENTS TERMINÉS
