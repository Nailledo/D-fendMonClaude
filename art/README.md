# Modèles 3D du jeu

Tous les modèles lisses sont sculptés ici en Python, puis maillés, peints et exportés dans
`packages/client/public/models/`. Les scripts font foi : on ne retouche jamais un GLB à la main.
Le jeu et l'image Docker n'ont besoin ni de Python ni de Blender, car les GLB sont commités.

## Installation

Python 3.13 (exigé par `bpy` 5.3), environ 1,5 Go :

```bash
python3.13 -m venv .venv-art && .venv-art/bin/pip install -r art/requirements.txt
```

## Utilisation

```bash
pnpm art enemy:gobelin                    # un modèle
pnpm art tower: -j 4                      # tout un groupe
pnpm art hero:samuel --apercu art/out     # avec sa planche (art/out n'est pas commité)
```

Sans clé, tout le catalogue est reconstruit (quelques minutes). Une seule construction à la fois : le manifeste est
réécrit à la fin. Variables utiles pour les planches : `VUES="25,25;-30,50"` (lacet, plongée), `PX`, `ECH`.

## Ajouter un modèle

1. Écrire dans `models/` une fonction qui rend `dict(parts=[Part(volume, brillance, …)], tris=…)`.
2. L'inscrire dans `models/__init__.py` sous la clé attendue par le jeu (`enemy:chaman`, `tower:2-1`…).
3. Le construire avec `--apercu`, **regarder la planche**, corriger, puis le regarder dans le jeu.

Repère : x vers la gauche du personnage, y vers le haut, z vers l'avant, pieds à `y = 0`, arme dans la main droite (x < 0).
Parties animées (`part=`) et pivots : voir `lib/figure.py`. Exemple commenté : annexe A de `PROMPT_REFONTE.md`.
