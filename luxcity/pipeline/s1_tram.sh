#!/bin/bash
# Sol des quartiers du tram, par vagues : chaque quartier se cale sur ses voisins déjà faits.
cd "$(dirname "$0")"; P=${PYTHON:-/data/venv/bin/python}; export P T=${TMPDIR:-/tmp}
for v in 0 1 2; do $P -c "import json; [print(k) for k, s in json.load(open('sectors.json')).items() if s.get('wave') == $v]" | xargs -P 4 -I{} sh -c 'SECT={} $P s1_ground.py > $T/sol_{}.log 2>&1 && echo "{} fait" || { echo "échec {}"; tail -3 $T/sol_{}.log; }'; done; echo SOLS TERMINÉS
