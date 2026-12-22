# Thorongil

Journal de progression League of Legends de Thorongil (EUW), en français et en anglais.

- `index.html` : renvoie vers /fr/ ou /en/ selon la langue du navigateur
- `fr/`, `en/` : les pages du site (générées)
- `assets/` : styles, script, favicon
- `data/site.json` : toutes les données (tableurs, API Riot, courbe d'elo)
- `data/config.json` : adresse du site (`base_url`) et pool affiché par défaut
- `tools/build.py` : régénère les pages à partir de `data/` (`python3 tools/build.py`)
- `tools/riot_fetch.py` : récupère les parties via l'API Riot (ne jamais mettre la clé dans le dépôt)

Thorongil isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties.
