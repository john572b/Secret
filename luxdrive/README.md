# Luxembourg Drive

Jeu de conduite en monde ouvert dans le navigateur, sur **tout le Grand-Duché à l'échelle 1:1** : 17 700 km de voies carrossables, 238 000 bâtiments réels, relief LiDAR et orthophoto officielle.

- [Rapport de validation](docs/RAPPORT.md) : couverture, praticabilité, limites
- [Architecture](docs/ARCHITECTURE.md) : choix techniques et format des tuiles
- [Sources et licences](SOURCES.md)
- [Avancement](PROGRESS.md) : pour reprendre le développement

## Lancer le jeu

Il faut Node 22.18 ou plus récent, et le monde généré (233 Mo, hors du dépôt Git).

```bash
npm install
LUX_OUT=/chemin/vers/world npm run dev      # http://localhost:5173
```

`LUX_OUT` désigne le dossier contenant `manifest.json`. Sans cette variable, le serveur cherche `/data/world`, puis `./world`.

## Générer le monde

Comptez environ 25 minutes sur 4 cœurs, 16 Go de mémoire et 45 Go de disque.

```bash
sudo apt install libopenjp2-tools unzip curl
python3 -m venv .venv && .venv/bin/pip install -r pipeline/requirements.txt
LUX_DATA=/data .venv/bin/python pipeline/run_all.py
```

La chaîne reprend là où elle s'est arrêtée. `--list` montre l'état des étapes, `--force 4,7` en rejoue certaines. Les sources téléchargées restent figées d'une exécution à l'autre ; `python pipeline/s01_download.py --refresh` les met à jour. Pour ne refaire que quelques régions : `python pipeline/s07_pack.py 16_15 17_15`.

## Commandes

| Action | Clavier | Manette |
|---|---|---|
| Accélérer, freiner, reculer | flèches ou ZQSD | gâchettes |
| Direction | flèches ou ZQSD | stick gauche |
| Frein à main | espace | A |
| Caméra : poursuite, habitacle, capot, libre | C | Y |
| Phares, clignotants | L, puis A et E (AZERTY) | croix |
| Remettre sur la route | R | B |
| Carte, pause | M, Échap | Select, Start |

Les touches suivent leur position physique et se modifient dans le menu. En caméra libre : ZQSD, page haut et bas, Maj pour accélérer. Sur téléphone, les commandes tactiles apparaissent au premier contact.

Paramètres d'adresse : `?stats` affiche les performances, `?at=E,N` choisit un départ en LUREF, `?hour=21&weather=rain` règle l'ambiance, `?assets=URL` désigne un autre hébergement des tuiles.

## Tests

```bash
npm run typecheck
npm test                 # cœur physique et monde généré, dont la traversée Troisvierges-Schengen
npm run test:roads       # conduit les 17 700 km du pays, environ 10 minutes sur 4 cœurs
npm run build && npm run test:browser
```

## Hébergement Cloudflare

Tout est prêt dans `cloudflare/`, **rien n'a été déployé**. `node cloudflare/upload.mjs` contrôle les fichiers et affiche le plan sans rien envoyer.

1. Créer un compartiment R2 nommé `luxdrive-world`, puis lancer `node cloudflare/upload.mjs --go`.
2. Lancer `npm run build`, puis `npx wrangler deploy -c cloudflare/wrangler.toml`.

Les fichiers portent l'empreinte de leur contenu et se mettent en cache sans limite. Seul le manifeste est revalidé. Pour servir les tuiles depuis un autre domaine, construisez avec `VITE_ASSETS_URL=https://…/` et renseignez `CORS_ORIGINS`.

## Licence

Code sous licence MIT. Les données gardent leurs licences propres, voir [SOURCES.md](SOURCES.md).
