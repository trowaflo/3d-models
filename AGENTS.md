# AGENTS.md

Modèles d'impression 3D en build123d. Un dossier par modèle : `models/<nom>/{model.py,README.md,photos/}`.

## Commandes

```bash
uv sync --locked
uv run ruff check && uv run ruff format --check
uv run pytest
uv run python scripts/check_models.py
uv run python scripts/check_photos.py
uv run python scripts/gallery.py --check
uv run python scripts/build.py --out dist
```

## Contrat d'un `model.py`

- `Params` : dataclass gelée, cotes nommées avec leur plage, `ValueError` hors plage.
- `parts(p)` : pièces imprimées, un solide valide chacune.
- `assembly(p)` : pièces montées et volumes de contrôle, pour les interférences.
- `QUANTITIES`, `PRINT_ROTATION` (orientation d'impression), `ALLOWED_OVERLAPS` (pincements voulus, en mm³).
- `PLATES` (facultatif) : plateaux du projet Bambu, le plateau N sur le filament N.

## Règles

- STEP, STL et 3MF ne sont jamais commités.
- Photos : ni numéro de série, ni dos de carte, ni marquage gravé, aucune métadonnée.
- Aucun secret dans le dépôt.
- Pile bouton : compartiment fermé par vis, avertissement d'ingestion dans le README du modèle.
- Ne jamais écrire qu'une cote est validée sans impression ni mesure.
- PR en brouillon, fusion en squash, aucun push direct sur `main`.
- `models/` est sous CC BY-SA 4.0, le reste sous AGPL-3.0.
