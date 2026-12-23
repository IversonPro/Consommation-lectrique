# Consommation électrique : de l'idée à la production

## Problème métier
Modèle de prévision de consommation électrique dans un notebook :
3 semaines de délai de mise en service, 1 journée de panne lors de la dernière mise à jour.
Objectif : livrer en moins d'1 heure, sans panne, avec retour arrière en moins de 5 minutes.

## Équipe et rôles
| Membre | Rôle |
|---|---|
| GUIPI-BOPALA  | 1. Git & méthode |
| BANGARA Fortuné | 2. Conteneur & CI |
| KOTOKE Dany | 3. Déploiement & supervision |
| BENGBA Isaac | 4. Données & modèle |
| PENGUELE Fortune | 5. Tests, diaporama, vidéo |

## Méthode de travail
GitHub Flow : une branche par tâche (`feat/...`, `fix/...`), PR relue par un autre membre, merge dans `main`.
Commits : `feat:`, `fix:`, `docs:`, `ci:`.

## Architecture
(schéma à ajouter en phase 7)

## Indicateurs DORA
| Indicateur | Avant | Après (mesuré) |
|---|---|---|
| Fréquence de déploiement | 1 par trimestre | à compléter |
| Délai de mise en production | 3 semaines | à compléter |
| Taux d'échec des changements | 1 sur 2 | à compléter |
| Temps de restauration | 1 jour | à compléter |

Les valeurs « avant » sont des hypothèses issues de la description du sujet.

## Reconstruire le projet
### API locale

```bash
python -m pip install -r requirements.txt
python scripts/train_model.py
uvicorn app.main:app --reload
```

### Docker Compose

```bash
docker compose up --build
curl http://localhost:8000/health
```

Documentation interactive : <http://localhost:8000/docs>

## Partie 2 : conteneur et CI

- L'image utilise Python slim, s'exécute avec un utilisateur non root et entraîne le modèle pendant sa construction.
- Compose reconstruit et démarre l'API en une commande.
- GitHub Actions exécute Ruff, entraîne le modèle et applique la porte de qualité MAE (seuil : 12 kWh) avant les tests.
- Sur une pull request, l'image est construite mais jamais publiée.
- Sur `main`, l'image est publiée dans GHCR avec le tag immuable `sha-<commit>`.
