# Rapport de validation

Généré par `pipeline/s09_report.py` le 27/12/2026 à partir des mesures. Seule la section Performances est relevée à la main.

## Couverture géographique

| Contrôle | Résultat |
|---|---|
| Territoire couvert | 100,0 % de 2 593,1 km² (surface officielle 2 586,4 km²) |
| Communes avec bâtiments et routes | 100 et 100 sur 100 |
| Relief issu du LiDAR 2024 | 100,0 % du pays, de 130,4 à 561,1 m |
| Écart entre relief livré et LiDAR à 2 m | médiane 3 cm, 95e centile 14 cm |
| Bâtiments livrés | 237 990 sur 238 189 empreintes officielles (99,92 %) |
| Écart de position des bâtiments | médiane 1,3 cm, 99e centile 3 cm |
| Adresses officielles à moins de 60 m d'une voie du jeu | 99,4 % de 179 871 |
| Surfaces arborées reconstruites | 951 km² |
| Poids total | 233 Mo, 204 fichiers, région médiane 1,24 Mo |

## Réseau routier

17 721 km de voies carrossables recensées par OpenStreetMap, livrées à 100,0 %.

| Contrôle | Résultat |
|---|---|
| Réseau d'État retrouvé (Ponts et Chaussées, 3 214 km) | 98,75 %, écart latéral médian 29 cm |
| Routes publiques reliées en un seul réseau | 99,36 % |
| Extrémités suspectes à moins de 2 m d'une autre voie | 24 |
| Ponts et tunnels | 57,9 km et 41,5 km |
| Croisements dénivelés | 1 087, gabarit minimal 4,41 m |
| Pente maximale des autoroutes et bretelles | 13,8 % |

### Essai de conduite de tout le réseau

Chaque tronçon a été parcouru par le véhicule du jeu, avec la même physique que dans le navigateur, carrefours et changements de région compris, à la vitesse limite du tronçon plafonnée à 90 km/h. Cela représente 468 heures de conduite simulée et 73 708 carrefours franchis.

**Praticable : 99,936 % des 17 721 km** (100,000 % des routes publiques).

Un tronçon échoue si le véhicule sort de la chaussée, tombe, reste bloqué ou se retourne, après une seconde tentative à vitesse réduite et une troisième en sens inverse.

| Catégorie | Longueur (km) | Tronçons | Échecs | Praticable |
|---|---:|---:|---:|---:|
| Autoroutes | 301,1 | 895 | 0 | 100,00 % |
| Bretelles d'autoroute | 107,7 | 730 | 0 | 100,00 % |
| Voies express | 19,7 | 135 | 0 | 100,00 % |
| Bretelles de voie express | 10,5 | 84 | 0 | 100,00 % |
| Routes nationales | 926,4 | 9 650 | 0 | 100,00 % |
| Bretelles de nationale | 18,9 | 203 | 0 | 100,00 % |
| Chemins repris | 1 904,6 | 15 090 | 0 | 100,00 % |
| Bretelles de chemin repris | 3,4 | 82 | 0 | 100,00 % |
| Routes communales principales | 365,5 | 2 782 | 0 | 100,00 % |
| Bretelles communales | 1,5 | 19 | 0 | 100,00 % |
| Routes de campagne | 770,3 | 5 359 | 0 | 100,00 % |
| Rues résidentielles | 1 821,4 | 23 845 | 0 | 100,00 % |
| Zones de rencontre | 78,3 | 1 364 | 0 | 100,00 % |
| Voies de service et parkings | 1 817,7 | 31 972 | 2 | 99,99 % |
| Chemins carrossables | 9 558,1 | 48 115 | 36 | 99,88 % |
| Voies de bus | 0,8 | 12 | 0 | 100,00 % |
| Circuits | 15,1 | 109 | 0 | 100,00 % |

1 arêtes de moins de 50 cm, sans longueur testable, sont comptées à part.

### Anomalies restantes

38 tronçons en échec : 17 × bloqué, 15 × retournement, 5 × chute sous la chaussée, 1 × au-dessus de la chaussée.

Ils sont listés avec leurs coordonnées LUREF dans `docs/road-test.json`. Les cas examinés un à un étaient des épingles de plus de 100° sur des chemins forestiers de 3 m, en forte pente.

Hors chemins :

| Catégorie | Cause | Est | Nord | Longueur |
|---|---|---:|---:|---:|
| Voies de service et parkings | retournement | 97578 | 97990 | 81 m |
| Voies de service et parkings | retournement | 83754 | 110916 | 99 m |

## Performances

Mesurées sur la machine de développement, qui n'a **pas de carte graphique**.

| Poste | Esch-sur-Alzette | Luxembourg-Ville | Oesling |
|---|---:|---:|---:|
| Décodage d'une région de 4 km (worker) | 608 ms | 404 ms | 119 ms |
| Maillage d'une tuile proche, médiane | 43 ms | 31 ms | 6 ms |
| Maillage d'une tuile proche, 95e centile | 133 ms | 68 ms | 12 ms |
| Triangles d'une tuile proche, médiane | 49 000 | 52 000 | 36 000 |

- Un pas de physique coûte environ 10 µs, soit 1,2 ms de calcul par seconde de jeu.
- Une image compte de 0,3 à 1,6 million de triangles en 110 à 330 appels de dessin, selon le lieu.
- **L'objectif de 60 images par seconde n'a pas été vérifié.** Le rendu logiciel de cette machine tourne à 2 ou 3 images par seconde et ne dit rien d'un vrai ordinateur. Ajouter `?stats` à l'adresse du jeu affiche la mesure réelle.

## Limites connues

- **Façades** : les volumes et les toits sont réels, les fenêtres, portes et couleurs de murs sont procédurales.
- **Signalisation** : les limitations viennent d'OSM quand elles y figurent, sinon de la règle générale. Les panneaux de vitesse sont implantés par calcul. Les stops, cédez-le-passage et feux sont à leur position réelle, avec un cycle de feux générique.
- **Marquage** : déduit du nombre de voies et de la catégorie. Les flèches, passages piétons et voies de tourne-à-gauche manquent.
- **Largeurs** : moins de 3 % des voies ont une largeur renseignée dans OSM. Les autres suivent leur catégorie.
- **Trafic** : il ne gère pas les priorités à droite et reste dans les 500 m autour du joueur.
- **Arbres** : hauteur et densité viennent du LiDAR, la position exacte et l'essence sont simulées.
- **Rail** : voies affichées, sans train ni passage à niveau animé.
- **Frontière** : les routes s'arrêtent au territoire national. Quelques rues étrangères des tuiles frontalières sont isolées : le GPS n'y propose pas d'itinéraire. Le relief étranger sert d'horizon.
- **Matériel non testé** : manettes, volants, téléphones réels, Firefox et Safari.
