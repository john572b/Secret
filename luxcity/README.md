# Luxembourg Drive : la ligne de tram et la ville autour

Conduite libre, au volant d'une MINI John Cooper Works Aceman électrique gris foncé à toit rouge, à Luxembourg-Ville, à l'échelle réelle, dans le navigateur. La zone couvre toute la ligne de tram, de l'aéroport de Findel au Stade de Luxembourg, et tout ce qui se trouve à moins de 500 m d'elle : Héienhaff, Kirchberg, Pont Rouge, Limpertsberg, centre et vieille ville, Gare, Bonnevoie, Howald et Cloche d'Or, plus Hollerich et Neudorf. En tout, 2 068 carrés de 100 m, soit 20,7 km².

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
- **Façades** (`pipeline/familles.py`, `s2_buildings.py`, `src/windows.ts`) : l'usage OpenStreetMap, la hauteur, la surface et la mitoyenneté choisissent une famille d'architecture : maison de ville, immeuble Belle Époque à bow-window, résidence récente, immeuble des années 60-70, bureaux en pierre, en brique, à bandeaux ou vitrés, halle, pavillon, garages. La teinte des toits vient de la photo aérienne officielle.
- **Lumière** : la lumière indirecte et l'ombre lointaine du soleil sont précalculées par lancer de rayons (`pipeline/s5_bake.py`). Le soleil proche utilise des ombres dynamiques en cascade.
- **Nuit** (`src/night.ts`) : environ 7 000 lampadaires éclairent chaque pixel, avec leurs ombres précalculées (`s5_bake.py nuit`). Fenêtres allumées par logement, phares, pluie et parapluies.
- **Sol mouillé** : film d'eau et flaques, reflets par lancer de rayons dans l'image (`WetPass`).
- **Tram** (`pipeline/s15_tram.py`, `circuit.py`, `s3_tram.py`, `src/tram.ts`) : tracé, 24 arrêts, quais, voies en herbe et sections sans caténaire relevés dans OpenStreetMap. Horaire de journée d'après Mobilitéit et Luxtram : une rame toutes les 8 min sur toute la ligne et une rame courte entre deux de Luxexpo à Lycée Bouneweg, soit 4 min au centre. Les rames courtes font demi-tour par les vraies voies de garage de ces deux arrêts. Les temps de parcours viennent de la conduite simulée : ils ne sont pas publiés.
- **Rame** (`pipeline/rame.py`, `LIVREE` dans `src/shade.ts`) : forme, livrée noire et argent, portes à film coloré et feux en traits de lumière d'après des photos de la vraie (CAF Urbos). Le pantographe se replie sur le tronçon sans caténaire.
- **Sols** (`pipeline/sols.py`, `parkings.py`) : pelouses, champs et surfaces construites d'après la carte officielle d'occupation du sol 2024. Hors rues et parkings d'OpenStreetMap, le revêtement exact (asphalte ou dalles) est déduit des voies de service et de l'usage du terrain. Les chantiers sont remplacés par des pelouses et leurs fouilles comblées. Places de parking peintes le long des allées relevées.
- **Profil des voies** (`pipeline/s17_profil.py`, `s1_profil.py`) : 8 % de pente au plus ; le terrain est calé dessus au bout des ponts récents.
- **Ponts** (`pipeline/s16_ouvrages.py`) : 34 ouvrages routiers, ferroviaires, piétons et du tram, droits ou courbes, à l'altitude lue dans le relevé laser de 2024. Trois ponts plus récents ou mal vus par le laser ont un profil estimé entre leurs deux bouts.
- **Matières** : 24 matières photographiées, avec relief, mélangées dans `src/shade.ts`.
- **Voiture** : modelée par surfaces implicites aux cotes publiées (`pipeline/s12_aceman.py`). Version préparée pour le jeu : 285 kW et quatre roues motrices, 0 à 100 km/h en 4,8 s, 219 km/h (de série : 190 kW, traction avant). Rapport unique, freinage par récupération, écran rond en direct.
- **Voitures de prestige** : seize modèles sans logo (`pipeline/bolides*.py`, fiches dans `src/autos.ts`) composent la circulation et les files garées ; les quatre hypercars restent rares (environ 4 % du trafic). Un exemplaire de chacun attend au parking de surface du Stade (`src/garage.ts`) et se prend avec la touche E ; le menu permet aussi de choisir. `test/autos.test.ts` vérifie le 0 à 100 km/h (5 % près) et la vitesse maximale (2 % près) en simulation.
- **Rues** : passants, panneaux et mobilier modélisés dans `pipeline/s13_rues.py`, posés d'après OpenStreetMap quand la donnée existe.
- **Bâtiments pleins** : murs descendus jusqu'au terrain, dessous fermés, double face et noyau opaque. `pipeline/chk_through.py` mesure s'il reste un trou.
- **Monuments** (`pipeline/icones.py`, `ico.py`, `i_*.py`) : stade et ses deux parkings, tour Drosbach, château d'eau de Gasperich, Cloche d'Or, Parlement européen, tours de la Cour de justice, Philharmonie, Porte de l'Europe, d'Coque, MUDAM, Fort Thüngen et Bibliothèque nationale sont modélisés un par un d'après photos et plans d'architectes, dans leur volume officiel, avec leur propre éclairage de nuit. S'y ajoutent une cinquantaine d'autres repères : vieille ville, plateau Bourbon et gare (`i_centre.py`), Kirchberg, Limpertsberg et aéroport (`i_plateau.py`), Cloche d'Or et boulevard Royal (`i_plus.py`). Ils partagent une boîte à façades (`facade.py` : `classique` pour la pierre, `moderne` pour le verre et les trames) : la teinte, le rythme et les ornements suivent les photos, le détail exact de chaque baie est approché. `icones.py` dit quel bâtiment officiel chacun remplace. Aucune photo de référence n'est dans le jeu ni dans le dépôt. `pipeline/chk_monuments.py` vérifie que chaque monument est déclaré dans le secteur qui dessine son bâtiment officiel (sinon l’ancien volume se superpose au nouveau).
- **Aperçu rapide d'un quartier** : `APERCU="stade t00" python s8_pack.py réunion ../public/apercu_x`, puis `?w=apercu_x` en développement. À retirer de `public/` avant de construire le jeu.
- **Végétation** : arbres placés d'après le LiDAR, en 3D près de la caméra, en vignettes éclairées au loin.
- **Chargement au fil de la route** (`src/world.ts`) : la ville est découpée en une centaine de lots ; seuls ceux à moins de 500 à 1 100 m sont en mémoire, avec anticipation dans le sens de la marche. `tools/stream.cjs` mesure ce qui manque autour de la voiture sous un débit limité.
- **Poids** (`pipeline/leger.py`, `mesh` dans `src/world.ts`) : le sol est rangé en écart au relief, la lumière précalculée est débarrassée de son grain sous 3 à 4 niveaux sur 255 ; les tuiles perdent 30 %.
- **Second plan** (`pipeline/s6_decor.py`, `src/decor.ts`) : au bord de la zone, volumes officiels simplifiés de 5 100 bâtiments et 57 800 arbres relevés, jusqu'à 650 m, puis relief et photo aérienne sur 12 × 11 km.
- **Image finale** : occlusion ambiante, halo, étalonnage, reflets en temps réel sur la carrosserie.
- **Adaptation** : la résolution puis le niveau de qualité baissent seuls si l'image ralentit.

## Fichiers

| Dossier | Rôle |
|---|---|
| `pipeline/` | Des données ouvertes aux fichiers du monde. `run.sh` décrit les étapes, par secteur ; environ quatre heures sur quatre cœurs, hors téléchargement |
| `public/w`, `public/tex` | Monde et matières générés, environ 265 Mo, chargés au fil de la route |
| `src/` | Rendu, physique, trafic, passants, tram, son, interface |
| `test/` | Tests sans écran : la vraie voiture roule dans le vrai monde |

`wrangler.jsonc` prépare un hébergement statique sur Cloudflare. Rien n'est déployé.

## Chocs

- `src/chocs.ts` : le mobilier léger (poubelles, bancs, panneaux, bornes, vélos, feux…) a une masse et une tenue au sol ; au-delà, il est arraché et devient un corps rigide. Il revient à sa place quand on s'éloigne de 260 m. Mâts, lampadaires, arbres et abribus restent plantés.
- `src/vehicle.ts` : chaque choc est enregistré (point, normale, vitesse) et use l'avant, l'arrière, les flancs, le moteur et la direction. La voiture perd de la puissance et tire d'un côté, mais roule toujours.
- `src/degats.ts` : tôle froissée sommet par sommet, vitres fêlées, éclats, étincelles et fumée. « R » ou « Réparer » dans Pause remet à neuf.
- `src/carambole.ts` : une voiture du trafic ou garée qui est touchée devient un vrai véhicule physique. Le choc se partage selon les masses et peut en entraîner d'autres. Peu abîmée, elle reprend la route ; sinon elle reste sur place, et le trafic comme les trams s'arrêtent derrière. Elle redevient neuve quand on s'éloigne de 230 m.
- `src/epaves.ts` : le rendu de ces voitures, avec la même tôle froissée que celle du joueur.
- `pipeline/mobilier.py` : tous les modèles de mobilier, en version proche et lointaine.

## Limites connues

- Les murs, les bâtiments et les trams ne s'abîment pas. Au plus 14 voitures accidentées à la fois : au-delà, la plus lointaine redevient neuve. Les valeurs de masse, de tenue et de déformation sont réglées à l'œil, pas mesurées.
- Quatre ambiances fixes, sans cycle jour/nuit continu : la lumière de chacune est précalculée.
- Les reflets au sol ne montrent que ce qui est visible à l'image.
- Style, fenêtres, balcons, teintes de façades, enseignes et intérieurs des immeubles ordinaires sont imaginés (voir `SOURCES.md`).
- Au-delà de 500 m de la ligne, les rues s'arrêtent à des barrières de chantier : la zone n'est pas toute la ville.
- Le Pont Rouge, l'aérogare et la gare centrale sont des dessins approchés ; leur volume officiel est respecté. Sur les monuments, le rythme des panneaux, les vitrines et l'image de l'écran géant sont imaginés. Les autoroutes sont un décor, sans accès ni circulation.
- L'itinéraire bleu du plan emprunte 42 m de rues à contresens à l'aller, aucun au retour.
- Les tunnels routiers sont fermés à la voiture. Les deux tunnels du tram, trop récents pour le relevé laser, suivent une pente estimée entre leurs deux bouches.
- Tram : horaire de journée seulement, toute la journée. La rame qui prend chaque voie de garage, les voyageurs et leur nombre sont imaginés.
- Parkings : les places suivent les allées relevées, mais leur dessin exact et les voitures garées sont calculés. Un sol construit sans usage connu, loin des bâtiments et des rues, est affiché en pelouse.
- Quelques bouts de ruelles restent bloqués ; `npm test` en donne la liste.
