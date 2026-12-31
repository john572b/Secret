# Sources et licences

| Donnée | Producteur | Licence | Usage |
|---|---|---|---|
| [LiDAR 2024, MNT et MNS 50 cm](https://data.public.lu/fr/datasets/6749719a27724dbceac6f282/) | Administration du cadastre et de la topographie (ACT) | CC0 | Relief, position et hauteur des arbres |
| [Bâtiments 3D 2023, LOD 2.2](https://data.public.lu/fr/datasets/67dd2fd17073ed264f969e90/) | ACT | CC0 | Volumes et toits |
| [Orthophoto été 2025](https://data.public.lu/fr/datasets/6916d2c86f2178271f22905d/) | ACT | CC0 | Verdure, lointain |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Contributeurs OpenStreetMap | **ODbL 1.0** | Rues, tram, places, murs, commerces |
| [LIS-L Land Cover 2024](https://data.public.lu/fr/datasets/lis-l-land-cover-2018-2021-2024/) | Ministère de l'Environnement, Ministère du Logement ; space4environment | CC0 | Nature des sols : pelouses, champs, arbres, surfaces construites |
| [Horaires du tram T1](https://www.mobiliteit.lu/en/lines-and-maps/all-lines/line-details/tram-t1-luxtram/) et [Luxtram](https://www.luxtram.lu/fr/horaires-et-frequences/) | Mobilitéit, Luxtram | Consultation | Intervalles entre deux rames et terminus partiels |
| [Poly Haven](https://polyhaven.com/license) | Auteurs de Poly Haven | CC0 | 24 matières, ciels `kloppenheim_06_puresky` (soir) et `kloppenheim_07_puresky` (nuit), réverbère, tables, banc, jardinière |
| [ez-tree](https://github.com/dgreenheck/ez-tree) | Daniel Greenheck | MIT | Modèles d'arbres et feuillages |

Voitures, passants, panneaux, abribus, vélos et bacs à fleurs : modélisés pour ce jeu (`pipeline/s12_aceman.py`, `pipeline/s13_rues.py`). L'Aceman est construite à partir des cotes publiées et de photos de presse BMW Group regardées comme référence ; aucune photo ni aucun logo n'est repris. MINI et John Cooper Works sont des marques de BMW AG, sans lien avec ce projet.

Bibliothèques embarquées : three.js (MIT), postprocessing (Zlib), n8ao (CC0).

## Obligations en cas de mise en ligne publique

- Garder les attributions affichées dans le menu.
- Les fichiers de `public/w` dérivent en partie d'OpenStreetMap : ils doivent rester disponibles sous ODbL.

## Ce qui est réel, ce qui est imaginé

- **Réel** : relief, tracé des rues, emprise, hauteur et toit de chaque bâtiment, emplacement et taille des arbres, tracé, arrêts, quais et sections sans caténaire du tram, murs et remparts recensés, arrêts de bus, bancs, boîtes aux lettres, râteliers à vélos, bornes de recharge, passages piétons et sens uniques relevés dans OpenStreetMap.
- **Modélisé à la main d'après des photos** : Pont Adolphe, Viaduc, Pont Rouge, Gëlle Fra, statue de Guillaume II, kiosque de la place d'Armes.
- **Prolongé** : les murs que le modèle officiel arrête au-dessus d'un terrain en pente sont descendus jusqu'au sol (environ 5 600 m²).
- **Second plan** : volumes et toits officiels, couleur des toits lue sur la photo aérienne, fenêtres dessinées.
- **Voitures de prestige** : cotes, puissances, 0 à 100 km/h et vitesses maximales d’après les fiches des constructeurs, auto-data.net, Top Gear et Wikipédia. Approchés : plusieurs hauteurs et empattements, certains chiffres des S 63, M4, RS Q8 et Jesko. Formes redessinées d’après photos, sans logo ; courbes de couple, appui, réglages de motricité, habitacles et plaques imaginés. Les noms appartiennent à leurs constructeurs.
- **Voiture** : longueur, largeur, hauteur et empattement publiés ; puissance, couple, transmission intégrale et vitesse maximale volontairement au-dessus de la série ; masse en charge, Cx, réduction et réglages de châssis estimés.
- **Tram estimé** : altitude des tunnels et des accès aux ponts récents, forme des abris et des mâts, horaires, vitesse et nombre de rames.
- **Imaginé** : résille du stade, façades de l'aérogare et des immeubles de verre, position des fenêtres, teintes de la plupart des façades, intérieurs, vitrines, enseignes, stores, détails de façade, statues de bronze génériques, panneaux 30, bacs à fleurs, voitures en stationnement, passants, choix des fenêtres allumées, puissance et teinte des lampadaires, flaques.
