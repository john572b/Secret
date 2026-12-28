# Luxembourg Drive : la ville haute

Conduite libre, au volant d'une MINI John Cooper Works Aceman électrique gris foncé à toit rouge, dans le centre de Luxembourg-Ville, à l'échelle réelle, dans le navigateur : Pont Adolphe, vieille ville, Corniche, Grund, Boulevard Royal, avenue de la Liberté. La zone couvre 1,2 × 1,1 km.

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
- **Nuit** (`src/night.ts`) : 1 010 lampadaires éclairent chaque pixel, avec leurs ombres précalculées (`s5_bake.py nuit`). Fenêtres allumées par logement, phares, pluie et parapluies.
- **Sol mouillé** : film d'eau et flaques, reflets par lancer de rayons dans l'image (`WetPass`).
- **Matières** : 24 matières photographiées, avec relief, mélangées dans `src/shade.ts`.
- **Voiture** : modelée par surfaces implicites aux cotes publiées (`pipeline/s12_aceman.py`). Traction avant, rapport unique, freinage par récupération, écran rond en direct.
- **Rues** : voitures, passants, panneaux et mobilier modélisés dans `pipeline/s13_rues.py`, posés d'après OpenStreetMap quand la donnée existe.
- **Bâtiments pleins** : murs descendus jusqu'au terrain, dessous fermés, double face et noyau opaque. `pipeline/chk_through.py` mesure s'il reste un trou.
- **Végétation** : arbres placés d'après le LiDAR, en 3D près de la caméra, en vignettes éclairées au loin.
- **Image finale** : occlusion ambiante, halo, étalonnage, reflets en temps réel sur la carrosserie.
- **Adaptation** : la résolution puis le niveau de qualité baissent seuls si l'image ralentit.

## Fichiers

| Dossier | Rôle |
|---|---|
| `pipeline/` | Des données ouvertes aux fichiers du monde. `run.sh` décrit les étapes ; environ 7 minutes, hors téléchargement |
| `public/w`, `public/tex` | Monde et matières générés, 80 Mo, chargés à la demande |
| `src/` | Rendu, physique, trafic, passants, tram, son, interface |
| `test/` | Tests sans écran : la vraie voiture roule dans le vrai monde |

`wrangler.jsonc` prépare un hébergement statique sur Cloudflare. Rien n'est déployé.

## Limites connues

- Quatre ambiances fixes, sans cycle jour/nuit continu : la lumière de chacune est précalculée.
- Les reflets au sol ne montrent que ce qui est visible à l'image.
- Fenêtres, teintes de façades, enseignes et intérieurs sont imaginés (voir `SOURCES.md`).
- Quelques bouts de ruelles restent bloqués ; `npm test` en donne la liste.
