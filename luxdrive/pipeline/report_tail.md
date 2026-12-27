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
