# Architecture

## Vue d'ensemble

```
data.public.lu, OSM ─► pipeline Python ─► 198 régions + index ─► R2 ou disque
                                                                    │
navigateur :  worker (décodage, maillage) ◄── téléchargement ◄──────┘
              fil principal (physique, rendu Three.js, interface)
```

## Choix techniques

| Choix | Raison |
|---|---|
| **Three.js en WebGL 2** | Fonctionne partout aujourd'hui. Le moteur WebGPU de Three.js impose de réécrire les shaders, sans gain établi pour ce contenu. Le code de rendu est isolé dans `src/render/`. |
| **Physique écrite pour le projet, sans Rapier** | Les roues interrogent une surface calculée, pas un maillage. Il n'y a donc ni couture entre triangles ni mur invisible entre tuiles, et le même code tourne sous Node pour tester tout le pays. |
| **Format binaire propre plutôt que 3D Tiles ou glTF** | Stocker routes, toits et relief sous forme de paramètres, puis mailler dans le navigateur, tient le pays en 233 Mo. |
| **WebP plutôt que KTX2** | Moins de téléchargement. En contrepartie, les textures occupent plus de mémoire vidéo, contenue par la taille de 256 pixels par tuile. |
| **LUREF, EPSG:2169** | Système métrique officiel des données sources. La physique calcule en double précision, le rendu recentre son origine par pas de 1024 m. |

## Routes

1. Les voies OSM sont découpées en graphe aux carrefours. Les virages anguleux sont arrondis, à moins de 90 cm du tracé.
2. Toutes les altitudes du pays sont résolues dans **un seul système linéaire**, d'environ 2,7 millions d'inconnues. Un carrefour est une inconnue partagée par ses branches, donc aucune marche n'est possible.
3. Au sol, le LiDAR fait foi. Sur un pont ou dans un tunnel il est ignoré : l'altitude vient du relevé 3D des Ponts et Chaussées, ou d'une interpolation entre les extrémités.
4. Chaque croisement dénivelé impose un gabarit d'au moins 4,4 m.
5. Dans le navigateur, `surface.ts` mélange les chaussées qui se superposent et terrasse le terrain autour d'elles. Affichage et physique appellent la même fonction.

## Bâtiments

Seuls les pans de toiture sont stockés. Une arête de toit qui n'appartient qu'à un seul pan est une façade : elle est prolongée jusqu'au sol et sert aussi de collision. Une chaussée qui traverse une façade y ouvre un passage de 4,4 m.

## Streaming

- **Région** : 4096 m, un fichier, 1,24 Mo en médiane. **Tuile** : 512 m, unité d'affichage.
- **Trois niveaux de détail** autour du joueur, puis un relief national à 64 m jusqu'à l'horizon.
- **Préchargement** : les tuiles sont demandées selon la direction du véhicule, les régions 45 secondes à l'avance.
- **Aucun trou** : le relief lointain passe sous les tuiles détaillées tant qu'elles ne sont pas prêtes.
- **Qualité automatique** : résolution, puis distance d'affichage, suivent la cadence mesurée.

## Format LXR1

`LXR1`, longueur de l'entête (uint32), entête JSON, bloc gzip, puis 64 images WebP. L'entête donne la position de chaque tableau. Les valeurs sont quantifiées (relief 10 cm, routes 1 cm, bâtiments 5 cm), codées en différences et séparées par plans d'octets. Référence : `pipeline/s07_pack.py` pour l'écriture, `src/core/format.ts` pour la lecture.

## Multijoueur, plus tard

La physique est déterministe à pas fixe et chaque région a un identifiant stable. Un Durable Object par région pourrait relayer les positions. Rien n'est développé.
