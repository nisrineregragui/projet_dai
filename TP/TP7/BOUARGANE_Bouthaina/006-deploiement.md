# ADR 006 : déployer MaintAI depuis l'image publiée par la CI

Date : 01/12/2026 · Auteurs : Bouthaina Bouargane

## Contexte
Le PC de déploiement n'a ni Python ni le code source. La version en service doit avoir passé les tests, et on doit pouvoir la remplacer par la précédente en une minute.

## Options étudiées
1. Construire l'image sur le PC de déploiement (`docker compose up --build`) : pas besoin de registre, mais il faut le code sur le PC, et l'image construite n'est pas celle que la CI a testée.
2. Publier l'image depuis la CI sur ghcr.io à chaque tag `v*`, prendre le modèle dans l'artefact `maintai-modele` du même run, et choisir la version dans `.env` (`MAINTAI_IMAGE`) : l'image déployée est celle de la CI et une ligne suffit pour changer de version, mais le modèle se copie à la main et le déploiement dépend de GitHub.

## Décision
Option 2 : c'est la seule qui garantit que la version en service a passé les tests, et elle permet le retour arrière en changeant une seule ligne du `.env`, puis `docker compose up -d`.

## Conséquences
Mise à jour en 0.5.1 mesurée à 27.5 s (dont 20.2 s de téléchargement de l'image) ; retour en 0.5.0 mesuré à 7.1 s, car l'image était déjà sur le PC. Ce choix coûte : une image publique (le code est visible), un `.env` et un modèle copiés à la main, un artefact gardé seulement un temps limité par GitHub. Il faudra surveiller `/health`, la version affichée dans `/docs` et la dérive (`python -m maintai.drift`).