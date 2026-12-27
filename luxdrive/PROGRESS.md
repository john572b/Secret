# Avancement

Point de reprise pour la prochaine session. Chiffres détaillés : [docs/RAPPORT.md](docs/RAPPORT.md).

## Phases

| Phase | État |
|---|---|
| 1. Sources géographiques | Terminée. Licences vérifiées par script. |
| 2. Architecture du moteur | Terminée. |
| 3. Première zone jouable, Esch-sur-Alzette | Terminée. |
| 4. Validation terrain, bâtiments, conduite | Terminée. |
| 5. Extension au pays entier | Terminée, 198 régions. |
| 6. Validation du réseau routier | Terminée. Quelques épingles forestières restent en échec. |
| 7. Optimisation et streaming | Streaming terminé. **Cadence à mesurer sur un vrai ordinateur.** |
| 8. Fonctions avancées | En grande partie, voir ci-dessous. |
| 9. Préparation Cloudflare | Terminée, rien n'est déployé. Worker vérifié en local avec un stockage R2 émulé. |

## À faire ensuite, par ordre d'intérêt

1. Mesurer la cadence avec `?stats` sur un ordinateur doté d'une carte graphique, puis ajuster `LEVEL` dans `src/main.ts`.
2. Tester manette, volant, téléphone, Firefox et Safari.
3. Élargir les épingles des chemins étroits, dans `carve` de `src/core/surface.ts`.
4. Marquage : flèches, passages piétons (les nœuds sont dans OSM), voies de tourne-à-gauche.
5. Trafic : priorités à droite et insertion sur autoroute.
6. Façades : modèles dédiés pour les monuments.
7. Trains, multijoueur.

## Pièges connus

- **Le monde généré n'est pas dans Git** (233 Mo). Il se régénère avec `pipeline/run_all.py`.
- Toute modification de `format.ts`, `surface.ts`, `vehicle.ts` ou `bot.ts` rend l'essai routier national caduc : relancer `npm run test:roads`, puis `pipeline/s09_report.py`.
- Une modification du format impose de changer `LXR1` et `WORLD_VERSION`.
- Les adresses de téléchargement de data.public.lu portent une date. Si l'une disparaît, prendre la nouvelle version sur la page du jeu de données et mettre à jour `pipeline/sources.json`.
- Geofabrik et Geoportail.lu refusaient les connexions depuis la machine de génération.
