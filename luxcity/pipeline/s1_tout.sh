#!/bin/bash
# Sol de tous les secteurs du trajet ; findel en dernier car il se cale sur neudorf.
cd "$(dirname "$0")"; P=${PYTHON:-/data/venv/bin/python}; export P; set -e
printf '%s\n' stade hollerich glacis kirch1 kirch2 neudorf | xargs -P 4 -I{} sh -c 'SECT={} $P s1_ground.py > ${TMPDIR:-/tmp}/sol_{}.log 2>&1 || { echo "échec {}"; tail -3 ${TMPDIR:-/tmp}/sol_{}.log; exit 1; }'
SECT=findel $P s1_ground.py > ${TMPDIR:-/tmp}/sol_findel.log 2>&1 || { tail -3 ${TMPDIR:-/tmp}/sol_findel.log; exit 1; }
echo SOL TERMINÉ
