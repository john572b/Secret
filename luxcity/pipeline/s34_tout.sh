#!/bin/bash
# Ouvrages, marquages, arbres et mobilier des secteurs demandés, quatre à la fois.
cd "$(dirname "$0")"; P=${PYTHON:-/data/venv/bin/python}; export P T=${TMPDIR:-/tmp}
printf '%s\n' "$@" | xargs -P 4 -I{} sh -c 'export SECT={}; { $P s3_landmarks.py && $P s4_plants.py; } > $T/obj_{}.log 2>&1 && echo "{} fait" || { echo "échec {}"; tail -4 $T/obj_{}.log; }'
