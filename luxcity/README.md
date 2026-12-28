# Luxembourg Drive : du Stade à l'aéroport

Conduite libre, au volant d'une MINI John Cooper Works Aceman électrique gris foncé à toit rouge, à Luxembourg-Ville, à l'échelle réelle, dans le navigateur. On roule sans coupure du Stade de Luxembourg à l'aéroport de Findel (14,7 km) par la route d'Esch, Hollerich, la Gare, le Pont Adolphe, le Pont Rouge, le Kirchberg et Neudorf, et dans toute la vieille ville. La zone suit ce trajet : 611 carrés de 100 m, soit 6,1 km².

## Lancer

```bash
npm install
npm run dev        # http://localhost:5199
npm test           # conduite, réseau de rues, tram, fichiers
npm run build      # site statique dans dist/
```

## Commandes

Flèches ou ZQSD, Espace (frein à main), C (caméra), R (remettre sur la route), H (klaxon), P (mode photo), Échap (pause). Manette et commandes tactiles prévues.

## Comment l'image est faite

- **Géométrie** : bâtiments officiels LOD 2.2 habillés de vraies fenêtres en creux, corniches, lucarnes et vitrines avec intérieurs en parallaxe. Ponts et monuments modélisés à part.
- **Lumière** : la lumière indirecte et l'ombre lointaine du soleil sont précalculées par lancer de rayons (`pipeline/s5_bake.py`). Le soleil proche utilise des ombres dynamiques en cascade.
- **Nuit** (`src/night.ts`) : environ 3 000 lampadaires éclairent chaque pixel, avec leurs ombres précalculées (`s5_bake.py nuit`). Fenêtres allumées par logement, phares, pluie et parapluies.
- **Sol mouillé** : film d'eau et flaques, reflets par lancer de rayons dans l'image (`WetPass`).
- **Matières** : 24 matières photographiées, avec relief, mélangées dans `src/shade.ts`.
- **Voiture** : modelée par surfaces implicites aux cotes publiées (`pipeline/s12_aceman.py`). Version préparée pour le jeu : 285 kW et quatre roues motrices, 0 à 100 km/h en 4,8 s, 219 km/h (de série : 190 kW, traction avant). Rapport unique, freinage par récupération, écran rond en direct.
- **Rues** : voitures, passants, panneaux et mobilier modélisés dans `pipeline/s13_rues.py`, posés d'après OpenStreetMap quand la donnée existe.
- **Bâtiments pleins** : murs descendus jusqu'au terrain, dessous fermés, double face et noyau opaque. `pipeline/chk_through.py` mesure s'il reste un trou.
- **Végétation** : arbres placés d'après le LiDAR, en 3D près de la caméra, en vignettes éclairées au loin.
- **Chargement au fil de la route** (`src/world.ts`) : la ville est découpée en 49 lots ; seuls ceux à moins de 500 à 1 100 m sont en mémoire, avec anticipation dans le sens de la marche. `tools/stream.cjs` mesure ce qui manque autour de la voiture sous un débit limité.
- **Second plan** (`pipeline/s6_decor.py`, `src/decor.ts`) : au bord de la zone, volumes officiels simplifiés de 6 770 bâtiments et 27 500 arbres relevés, jusqu'à 650 m, puis relief et photo aérienne sur 12 × 11 km.
- **Image finale** : occlusion ambiante, halo, étalonnage, reflets en temps réel sur la carrosserie.
- **Adaptation** : la résolution puis le niveau de qualité baissent seuls si l'image ralentit.

## Fichiers

| Dossier | Rôle |
|---|---|
| `pipeline/` | Des données ouvertes aux fichiers du monde. `run.sh` décrit les étapes, par secteur ; environ 45 minutes, hors téléchargement |
| `public/w`, `public/tex` | Monde et matières générés, environ 160 Mo, chargés au fil de la route |
| `src/` | Rendu, physique, trafic, passants, tram, son, interface |
| `test/` | Tests sans écran : la vraie voiture roule dans le vrai monde |

`wrangler.jsonc` prépare un hébergement statique sur Cloudflare. Rien n'est déployé.

## Limites connues

- Quatre ambiances fixes, sans cycle jour/nuit continu : la lumière de chacune est précalculée.
- Les reflets au sol ne montrent que ce qui est visible à l'image.
- Fenêtres, teintes de façades, enseignes et intérieurs sont imaginés (voir `SOURCES.md`).
- Hors du trajet, les rues s'arrêtent à des barrières de chantier : la zone n'est pas toute la ville.
- Le Pont Rouge, le stade et l'aérogare sont des dessins approchés ; leur volume officiel est respecté. L'autoroute A1 est un décor.
- L'itinéraire bleu du plan emprunte 240 m de rues à contresens à l'aller, 70 m au retour.
- Quelques bouts de ruelles restent bloqués ; `npm test` en donne la liste.
