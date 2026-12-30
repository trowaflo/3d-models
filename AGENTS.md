# AGENTS.md

Modèles d'impression 3D en build123d. Un dossier par modèle : `models/<nom>/{model.py,README.md,photos/}`.

## Commandes

```bash
uv sync --locked
uv run ruff check && uv run ruff format --check
uv run pytest
uv run python scripts/check_models.py
uv run python scripts/check_photos.py
uv run python scripts/check_confidential.py --commits origin/main..HEAD
uv run python scripts/gallery.py --check
uv run python scripts/build.py --out dist
```

## Confidentialité

Le dépôt est public : ce qui est poussé est publié, brouillon compris, et un squash ne l'efface pas.

- Lancer `check_confidential.py` avant chaque push, pas seulement attendre la CI.
- Toute revue de PR appelle `relecteur-confidentialite` ; un constat bloquant interdit la fusion et se commente sur la PR sans recopier la valeur.
- Une fuite poussée ne se répare pas par un commit : la signaler au propriétaire du dépôt, qui change le secret ou demande la purge à GitHub.
- Ne jamais écrire dans le dépôt la liste des termes à refuser : elle vit dans le secret Actions `CONFIDENTIAL_TERMS`.

## Contrat d'un `model.py`

- `Params` : dataclass gelée, cotes nommées avec leur plage, `ValueError` hors plage.
- `parts(p)` : pièces imprimées, un solide valide chacune.
- `assembly(p)` : pièces montées et volumes de contrôle, pour les interférences.
- `QUANTITIES`, `PRINT_ROTATION` (orientation d'impression), `ALLOWED_OVERLAPS` (pincements voulus, en mm³).
- `CONTROL_VOLUMES` (facultatif) : noms d'`assembly` qui ne s'impriment pas, absents du STEP d'assemblage.
- `PLATES` (facultatif) : plateaux du projet Bambu, le plateau N sur le filament N.

## README d'un modèle

- Seulement ce qui sert à imprimer, monter et utiliser : pas de tableau d'état, pas de tableau des pièces, pas de commandes du dépôt ni de section sur le code.
- Chaque consigne dit un geste concret ; pas de formule comme « au contact seulement » ou « sans exception ».

## Règles

- STEP, STL et 3MF ne sont jamais commités.
- Photos : ni numéro de série, ni dos de carte, ni marquage gravé, aucune métadonnée.
- Aucun secret dans le dépôt.
- Images : PNG, JPEG ou WebP, 800 px de côté et 200 ko au plus, pas de SVG (`check_photos.py` le refuse). Les images de montage sortent de `render_steps.py`, jamais à la main.
- Toute image ajoutée ou régénérée se regarde avant le commit : la pièce ajoutée se distingue et l'image tient dans un écran sans défiler.
- Pile bouton : compartiment fermé par vis, avertissement d'ingestion dans le README du modèle.
- Ne jamais écrire qu'une cote est validée sans impression ni mesure.
- PR en brouillon, fusion en squash, aucun push direct sur `main`.
- `models/` est sous CC BY-SA 4.0, le reste sous AGPL-3.0.
