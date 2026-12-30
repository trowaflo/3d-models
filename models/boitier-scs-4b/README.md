# Boîtier SCS Sentinel 4 boutons

Boîtier de remplacement pour la télécommande de portail SCS Sentinel 4 boutons. La carte, la pile bouton et la dragonne d'origine sont réutilisées.

> [!WARNING]
> Ce boîtier contient une pile bouton : refermez-le toujours avec ses 2 vis. En cas d'ingestion, appelez immédiatement les urgences.

## État

| Élément | État |
| --- | --- |
| Version précédente | imprimée, « presque parfaite » |
| Jeu des pattes du haut à 0,3 mm (couvercle) | **pas imprimé ni validé** |
| Rondelle 0,5 mm et lèvres abaissées de 0,3 mm (façade) | **pas imprimé ni validé** |
| Retenue du couvercle | non vérifiée sur la pièce : s'il a du jeu, revenir à 0,2 mm |
| Emboîtement et solidité | jamais calculés ni testés |

## Impression

PETG, Bambu A1, environ 15 g. Les fichiers des Releases sont déjà orientés pour le plateau.

`boitier-scs-4b-plateaux.3mf` contient tout le boîtier : l'ouvrir dans Bambu Studio, vérifier les filaments 1 (boîtier et barre) et 2 (boutons), régler, puis enregistrer le projet. Ce projet enregistré est le fichier à téléverser sur MakerWorld.

| Pièce | Quantité | Posée sur |
| --- | --- | --- |
| `front` | 1 | la façade |
| `back` | 1 | le dos |
| `bar` | 1 | à plat |
| `button_pair` | 2 | le dos des boutons |

## Quincaillerie

2 vis M3 × 8 à métaux, tête de 6 mm de large et 3 mm de haut au plus. Pas de vis autotaraudeuses. Pile identique à l'ancienne.

## Montage

En rouge, les pièces ajoutées à chaque étape. Les images sortent de `uv run python scripts/render_steps.py`.

### Étape 1

Poser la façade, intérieur vers soi, et vérifier que les 4 trous sont nets.

![Étape 1](montage/etape-1.svg)

### Étape 2

Pousser chaque paire de boutons sur sa croix, au-delà des crans. Chaque touche doit coulisser librement.

![Étape 2](montage/etape-2.svg)

### Étape 3

Glisser la barre dans la boucle intérieure de la dragonne, passer l'autre boucle par la fente, puis poser la barre dans ses deux logements. Tirer fort pour vérifier.

![Étape 3](montage/etape-3.svg)

### Étape 4

Mettre la pile dans son support en respectant la polarité, puis poser la carte sur les plots sans forcer. Vérifier que les 4 boutons cliquent et remontent.

![Étape 4](montage/etape-4.svg)

### Étape 5

Poser le couvercle 1 mm plus bas que la façade, l'enfoncer, puis le pousser vers le haut jusqu'à l'affleurement.

![Étape 5](montage/etape-5.svg)

### Étape 6

Visser les 2 vis. La première fois, chaque vis taille son filet : visser bien droit, au contact seulement.

![Étape 6](montage/etape-6.svg)

## Ouvrir et changer la pile

Retirer les 2 vis, faire glisser le couvercle vers le bas avec une pièce ou un tournevis plat dans la fente, puis le soulever. Ne pas le tirer droit : les ergots qui le retiennent casseraient. Refermer avec les 2 vis, sans exception.

## Modifier les cotes

Les cotes sont les champs de `Params` dans `model.py`. Une valeur hors plage est refusée.

## Licence

[CC BY-SA 4.0](../LICENSE).
