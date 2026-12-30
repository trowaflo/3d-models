---
name: publier-makerworld
description: Prépare le texte, les photos et les fichiers d'un modèle pour MakerWorld. Ne publie jamais. Déclenche sur « prépare MakerWorld ».
---

# Publier sur MakerWorld

L'utilisateur publie lui-même. Ne jamais envoyer, se connecter ni remplir de formulaire.

1. Vérifier l'état dans le README du modèle. Une cote non validée ou une pièce liée à une pile bouton ou à des enfants sans relecture par une personne qualifiée : le dire avant de continuer.
2. `uv run python scripts/build.py --out dist` puis `uv run python scripts/check_models.py`.
3. Photos : relire chacune à l'œil (numéro de série, dos de carte, marquage gravé) et lancer `uv run python scripts/check_photos.py`.
4. Écrire dans `dist/makerworld-<nom>.md` : titre, description, réglages d'impression, quincaillerie, montage, avertissements de sécurité repris mot pour mot, licence CC BY-SA 4.0.
5. Lister les fichiers à téléverser. Le profil d'impression est le projet enregistré par Bambu Studio à partir de `<nom>-plateaux.3mf`, jamais ce fichier tel quel.
6. Recette d'ouverture, à faire dans Bambu Studio avant de publier : le fichier s'ouvre comme projet, sans avertissement « geometry data only » ; 2 plateaux, 5 pièces ; plateau 1 (façade, couvercle, barre) sur le filament 1, plateau 2 (2 paires) sur le filament 2 ; imprimante A1 ; enregistrer puis rouvrir.
