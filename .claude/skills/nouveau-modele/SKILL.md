---
name: nouveau-modele
description: Crée un dossier de modèle conforme à partir d'un besoin et de cotes mesurées. Déclenche sur « nouveau modèle », « modélise cette pièce ».
---

# Nouveau modèle

1. Demander ce qui manque : usage, pièces existantes à réutiliser, cotes mesurées, matière, imprimante, contraintes de sécurité. Ne jamais inventer une cote ; une estimation est écrite comme telle.
2. Créer `models/<nom-en-kebab-case>/` avec `model.py`, `README.md` et `photos/`, en suivant le contrat d'`AGENTS.md`. Modèle de référence : `models/boitier-scs-4b/`.
3. Écrire d'abord les tests dans `tests/test_<nom>.py` : un solide valide par pièce, cotes hors plage refusées, encombrement, contraintes du besoin. Les voir échouer.
4. Une fonction par pièce. Les objets existants (carte, vis) sont des volumes de contrôle dans `assembly`.
5. README : titre en `#`, puis un paragraphe de résumé (repris par la galerie), impression, quincaillerie, montage, licence. Il s'adresse à qui imprime et monte la pièce (voir « README d'un modèle » dans `AGENTS.md`).
6. `uv run python scripts/gallery.py`, puis toutes les commandes d'`AGENTS.md`.
7. Montrer des rendus, puis demander la relecture de l'agent `relecteur-impression`.
