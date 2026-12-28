#!/bin/bash
# Reconstruit le monde. Étapes au choix, dans cet ordre :
#   secteurs extraits osm sol façades plantes [quick] lumière lointain paquet textures voiture rues objets arbres
# SECTEURS="stade findel" limite les étapes par secteur ; par défaut, les huit. « quick » réduit la qualité de la lumière pour un essai.
# « arbres » demande `npm run dev` en parallèle.
cd "$(dirname "$0")"; P=${PYTHON:-/data/venv/bin/python}; O=../public; Q=""; ALL=${SECTEURS:-c stade hollerich glacis kirch1 kirch2 neudorf findel}; set -e
for s in "$@"; do case $s in
  secteurs) $P s00_sectors.py;;
  osm) $P s0_extract2.py osm lointain;;
  extraits) for q in $ALL; do if [ $q = c ]; then $P s0_extract.py; else SECT=$q $P s0_extract2.py $q; fi; done;;
  sol) for q in $ALL; do SECT=$q $P s1_ground.py; done;;
  façades) ./s2_tout.sh $ALL;;
  plantes) ./s34_tout.sh $ALL;;
  quick) Q=quick;;
  lumière) ./s5_tout.sh $Q $ALL;;
  lointain) $P s6_decor.py $O/w; $P s7_far.py $O/w;;
  paquet) $P s14_route.py; $P s8_pack.py réunion $O/w;;
  textures) $P s6_textures.py $O/tex;;
  voiture) $P s12_aceman.py .034;;
  rues) $P s13_rues.py;;
  objets) $P s10_kits.py $O/w;;
  arbres) (cd .. && node tools/trees.cjs) && $P s9_atlas.py $O/w;;
  *) echo "étape inconnue : $s"; exit 1;;
esac; done; echo TERMINÉ
