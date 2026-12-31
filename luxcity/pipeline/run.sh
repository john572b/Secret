#!/bin/bash
# Reconstruit le monde. Étapes au choix, dans cet ordre :
#   osm tram secteurs extraits ouvrages sol façades profil plantes [quick] lumière lointain paquet textures voiture bolides rues objets arbres
# SECTEURS="stade findel" limite les étapes par secteur ; par défaut, les vingt-deux. « quick » réduit la qualité de la lumière pour un essai.
# « arbres » demande `npm run dev` en parallèle.
cd "$(dirname "$0")"; P=${PYTHON:-/data/venv/bin/python}; O=../public; Q=""; ALL=${SECTEURS:-c stade hollerich glacis kirch1 kirch2 neudorf findel t00 t01 t02 t03 t04 t05 t06 t07 t08 t09 t10 t11 t12 t13}; set -e
for s in "$@"; do case $s in
  tram) $P s15_tram.py;;
  secteurs) $P s00_sectors.py;;
  ouvrages) $P s16_ouvrages.py;;
  osm) $P s0_extract2.py osm lointain;;
  extraits) for q in $ALL; do if [ $q = c ]; then $P s0_extract.py; else SECT=$q $P s0_extract2.py $q; fi; done;;
  sol) for q in $ALL; do case $q in t*) ;; *) SECT=$q $P s1_ground.py;; esac; done; ./s1_tram.sh; $P s1_couture.py;;
  façades) ./s2_tout.sh $ALL;;
  profil) for q in c glacis; do SECT=$q $P s3_landmarks.py; done; $P s17_profil.py; $P s1_profil.py; $P s1_routes.py t00 t01 t02 t03 t04 t05 t06 t07 t08 t09 t11 t12 t13; $P s1_piles.py hollerich t06 t07 t11; for q in $ALL; do SECT=$q $P s1_jupes.py; done;;
  plantes) ./s34_tout.sh $ALL;;
  quick) Q=quick;;
  lumière) ./s5_tout.sh $Q $ALL;;
  lointain) rm -f /data/city/decor_bld.pkl; $P s6_decor.py $O/w; $P s7_far.py $O/w;;
  paquet) $P s14_route.py; $P s8_pack.py réunion $O/w;;
  textures) $P s6_textures.py $O/tex;;
  voiture) $P s12_aceman.py .034;;
  bolides) $P bolides.py;;
  rues) $P s13_rues.py;;
  objets) $P s10_kits.py $O/w; $P s16_autos.py $O/w;;
  arbres) (cd .. && node tools/trees.cjs) && $P s9_atlas.py $O/w;;
  *) echo "étape inconnue : $s"; exit 1;;
esac; done; echo TERMINÉ
