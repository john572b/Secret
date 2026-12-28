#!/bin/bash
# Reconstruit le monde. Étapes au choix, dans cet ordre :
#   extraits sol façades monuments plantes [quick] lumière paquet lointain textures voiture rues objets arbres
# « quick » réduit la qualité de la lumière pour un essai. « arbres » demande `npm run dev` en parallèle.
cd "$(dirname "$0")"; P=${PYTHON:-/data/venv/bin/python}; O=../public; Q=""; set -e
for s in "$@"; do case $s in
  extraits) $P s0_extract.py;;
  sol) $P s1_ground.py;;
  façades) for k in 0 1 2 3; do $P s2_buildings.py $k 4 & done; wait; $P s2_merge.py;;
  monuments) $P s3_landmarks.py;;
  plantes) $P s4_plants.py;;
  quick) Q=quick;;
  lumière) $P s5_bake.py $Q; $P s5_bake.py nuit $Q;;
  paquet) $P s8_pack.py $O/w && $P s11_bundle.py $O/w;;
  lointain) $P s7_far.py $O/w;;
  textures) $P s6_textures.py $O/tex;;
  voiture) $P s12_aceman.py .034;;
  rues) $P s13_rues.py;;
  objets) $P s10_kits.py $O/w;;
  arbres) (cd .. && node tools/trees.cjs) && $P s9_atlas.py $O/w;;
  *) echo "étape inconnue : $s"; exit 1;;
esac; done; echo TERMINÉ
