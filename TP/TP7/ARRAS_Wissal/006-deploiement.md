ADR 006 : Déploiement de MaintAI à partir de l'image publiée par la CI

Date : 01/12/2026
Auteur : ARRAS Wissal

Contexte

Le PC de déploiement ne dispose ni de Python ni du code source du projet. Il est donc nécessaire de déployer une version préalablement validée par les tests et de pouvoir revenir rapidement à la version précédente en cas de problème, idéalement en moins d'une minute.

Options étudiées

Construire l'image directement sur le PC de déploiement (docker compose up --build) : cette solution évite d'utiliser un registre d'images, mais nécessite de disposer du code source sur la machine. De plus, l'image construite localement n'est pas nécessairement identique à celle validée par la CI.

Publier l'image depuis la CI sur GHCR à chaque tag v* : le modèle est récupéré depuis l'artefact maintai-modele du même run et la version à déployer est définie dans le fichier .env via MAINTAI_IMAGE. Cette approche garantit l'utilisation de l'image testée par la CI et facilite le changement de version. Cependant, le transfert du modèle reste manuel et le déploiement dépend de GitHub.

Décision

L'option 2 est retenue. Elle permet de déployer une image ayant passé les tests de la CI et de revenir à une version précédente en modifiant simplement la valeur de MAINTAI_IMAGE dans le fichier .env, puis en exécutant docker compose up -d.

Conséquences

La mise à jour vers la version 0.5.1 a été réalisée en 27,5 secondes, dont 20,2 secondes consacrées au téléchargement de l'image. Le retour à la version 0.5.0 a pris 7,1 secondes, car l'image était déjà disponible sur le PC.

Cette solution présente néanmoins certaines contraintes : l'image est publique, le fichier .env et le modèle doivent être transférés manuellement, et l'artefact est conservé par GitHub pendant une durée limitée.

La surveillance du déploiement repose sur la vérification de /health, de la version affichée dans /docs et de la dérive du modèle à l'aide de la commande python -m maintai.drift.
