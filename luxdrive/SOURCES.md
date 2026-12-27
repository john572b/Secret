# Sources de données et licences

Les licences du portail national sont vérifiées en ligne à chaque téléchargement par `pipeline/s01_download.py`, qui s'arrête si l'une d'elles change.

| Donnée | Producteur | Licence | Usage dans le jeu |
|---|---|---|---|
| [LiDAR 2024, MNT et MNS 50 cm](https://data.public.lu/fr/datasets/6749719a27724dbceac6f282/) | Administration du cadastre et de la topographie (ACT) | CC0 | Relief, altitude des routes, hauteur des arbres |
| [Bâtiments 3D 2023, LOD 2.2](https://data.public.lu/fr/datasets/67dd2fd17073ed264f969e90/) | ACT | CC0 | Volumes et toitures réels |
| [Orthophoto été 2025](https://data.public.lu/fr/datasets/6916d2c86f2178271f22905d/) | ACT | CC0 | Couleur du sol et des toits |
| [Réseau routier numérique](https://data.public.lu/fr/datasets/69a97682762cf3332e80f20c/) | Administration des Ponts et Chaussées | CC0 | Altitudes 3D officielles des ouvrages, contrôle de couverture |
| [BD-Adresses](https://data.public.lu/fr/datasets/56fd16fa855e9b6a1088f552/) | ACT | CC0 | Recherche par rue et adresse |
| [Limites administratives](https://data.public.lu/fr/datasets/56fd17240d6ceb6628b6f9f2/) | ACT | CC0 | Frontière et communes |
| [OpenStreetMap](https://www.openstreetmap.org/copyright), extrait [openstreetmap.fr](https://download.openstreetmap.fr/extracts/europe/) | Contributeurs OpenStreetMap | **ODbL 1.0** | Tracé et attributs des routes, occupation du sol, rail, lieux |
| [Copernicus DEM GLO-30](https://registry.opendata.aws/copernicus-dem/) | © DLR 2010-2014, © Airbus 2014-2018, fourni par l'UE et l'ESA | Libre avec attribution | Horizon au-delà de la frontière |

## Obligations à respecter pour une mise en ligne publique

- **Attribution** : elle est affichée dans le menu du jeu. Ne la retirez pas.
- **Partage à l'identique de la base** : l'ODbL autorise l'usage commercial et le jeu vidéo. En revanche, les fichiers du monde dérivent d'OSM. S'ils sont distribués publiquement, ils doivent rester disponibles sous ODbL. Le code du jeu et les rendus visuels ne sont pas concernés.

## Sources étudiées et écartées

- **Geofabrik, Overpass et les services Geoportail.lu** : connexions refusées depuis l'environnement de génération. Le portail data.public.lu fournit les mêmes données officielles.
- **LiDAR 2024, arbres individuels** (4 à 18 Go) : trop lourd pour le web. La hauteur de canopée à 8 m donne la même forêt pour 1 % du poids.
- **BD-L-TC 2015** : remplacée par des données plus récentes.
- **Bâtiments CityJSON par commune** : même contenu que la géodatabase nationale utilisée ici.

## Bibliothèques

Three.js (MIT), Vite (MIT), TypeScript (Apache 2.0), police Barlow (OFL 1.1). Pipeline : GDAL via rasterio et pyogrio, PROJ, GeoPandas, Shapely, pyosmium, NumPy, SciPy, Numba, PyPardiso, OpenJPEG.
