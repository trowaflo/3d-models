# 3d-models

Modèles d'impression 3D définis en code avec [build123d](https://github.com/build123d/build123d).

## Modèles

<!-- gallery:start -->

### [Boîtier SCS Sentinel 4 boutons](models/boitier-scs-4b/)

Boîtier de remplacement pour la télécommande de portail SCS Sentinel 4 boutons. La carte, la pile bouton et la dragonne d'origine sont réutilisées.

<!-- gallery:end -->

## Installation

Il faut [uv](https://docs.astral.sh/uv/) et Python 3.13.

```bash
brew install uv python@3.13
```

```bash
uv sync
```

## Utilisation

| Commande | Effet |
| --- | --- |
| `uv run python scripts/build.py` | STEP et 3MF dans `dist/` |
| `uv run python scripts/check_models.py` | structure, solides, interférences |
| `uv run python scripts/check_photos.py` | photos sans métadonnées |
| `uv run python scripts/gallery.py` | met à jour la galerie ci-dessus |
| `uv run pytest` | tests |

Les STEP et 3MF ne sont pas commités : ils sont publiés dans les Releases.

## Licences

- Tout `models/`, les `model.py` compris : [CC BY-SA 4.0](models/LICENSE).
- Les scripts, les tests, la CI et le reste du dépôt : [AGPL-3.0](LICENSE).
