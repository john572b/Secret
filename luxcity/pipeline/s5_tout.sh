#!/bin/bash
# Lumière de jour puis de nuit, un secteur après l'autre (chaque calcul occupe déjà quatre cœurs), puis tuiles du secteur.  Usage : s5_tout.sh [quick] secteur…
cd "$(dirname "$0")"; P=${PYTHON:-/data/venv/bin/python}; T=${TMPDIR:-/tmp}; Q=""; [ "$1" = quick ] && { Q=quick; shift; }
for s in "$@"; do export SECT=$s; { $P s5_bake.py $Q && $P s5_bake.py nuit $Q; } > $T/lum_$s.log 2>&1 && $P s8_pack.py secteur || { echo "échec $s"; tail -3 $T/lum_$s.log; }; done; echo LUMIÈRE TERMINÉE
