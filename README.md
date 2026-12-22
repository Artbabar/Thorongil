# Thorongil

Journal de progression League of Legends de Thorongil (EUW), en français et en anglais :
https://artbabar.github.io/Thorongil/

## Comment ça marche
Chaque nuit, la tâche `.github/workflows/update.yml` :
1. lance `tools/update.py`, qui récupère les nouvelles parties (classées + normales) des comptes de `data/config.json`
   via l'API Riot, note le rang du jour dans `data/lp_history.csv` et calcule `data/site.json` ;
2. lance `tools/build.py`, qui régénère `index.html`, `fr.html`, `en.html` et `sitemap.xml` ;
3. enregistre les changements, ce qui met le site à jour.

La clé Riot est le secret `RIOT_API_KEY` du dépôt (Settings → Secrets and variables → Actions). Elle n'est jamais dans le code.
Pour lancer une mise à jour tout de suite : onglet Actions → « Mise à jour quotidienne » → Run workflow.

## Fichiers
- `data/config.json` : comptes, files, saisons (ajouter la nouvelle saison avec sa date de début), pool affiché
- `data/matches.csv` : une ligne par partie (saisons suivies par l'API)
- `data/lp_history.csv` : rang relevé chaque jour
- `data/sheets.json` : archive des saisons précédentes (tableurs personnels)
- `data/elo_S26_dpm.json` : courbe d'elo de la S26, relevée sur DPM
- `site.css`, `site.js`, `favicon.svg` : apparence et interactions

Thorongil isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties.
