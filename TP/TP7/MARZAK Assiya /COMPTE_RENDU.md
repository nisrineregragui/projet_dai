# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :** G2 · **Membres :** MARZAK Assiya · **Date :** 01/12/2026 21:36

---

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt ?

Le fichier se trouve dans `.github/workflows/ci.yml`, à la racine du dépôt GitHub.

Dernière ligne de `python -m pytest` après la mise en place :

```
8 failed, 42 passed, 4 warnings
```

## 2. Sprint 1 : le fichier ci.yml

Votre fichier `ci.yml` (les deux jobs) :

```yaml
name: ci

on:
  push:
    branches: [main]
    tags: ["v*"]
  pull_request:
    branches: [main]

defaults:
  run:
    working-directory: TP/TP7

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
- uses: actions/checkout@v5

- uses: actions/setup-python@v6
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: TP/TP7/requirements.txt

- run: pip install -r requirements.txt
- run: pip install -e .
- run: ruff check maintai tests ui
- run: python -m maintai.dataset
- run: python -m maintai.train
- run: python -m pytest

- uses: actions/upload-artifact@v6
        with:
          name: maintai-modele
          path: |
            TP/TP7/models/
            TP/TP7/data/sensors.csv

  image:
    needs: test
    runs-on: ubuntu-latest

    permissions:
      contents: read
      packages: write

    steps:
- uses: actions/checkout@v5

- run: docker build -t maintai:ci .

- name: Publier l'image
        if: startsWith(github.ref, 'refs/tags/v')
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          IMAGE=ghcr.io/${GITHUB_REPOSITORY_OWNER,,}/maintai:${GITHUB_REF_NAME}
          echo "${GITHUB_TOKEN}" | docker login ghcr.io -u "${{ github.actor }}" --password-stdin
          docker tag maintai:ci "$IMAGE"
          docker push "$IMAGE"
          echo "Image publiée : $IMAGE"
```

Le premier run de la pull request :

| Question                     | Réponse                                                        |
| ---------------------------- | -------------------------------------------------------------- |
| Lien du run (onglet Actions) | [https://github.com/assia-marzak/TP7_dai/actions](https://github.com/assia-marzak/TP7_dai/actions)                |
| Durée                        | 1 minute et 21 secondes                                        |
| Étape en échec               | python -m pytest                                               |
| Étapes et job « skipped »    | Upload de l'artefact, étape Post Run setup-python et job image |
| Tests en échec               | Les cinq tests du monitoring et de la détection de dérive      |

Les cinq tests en échec localement :

```
test_each_request_is_logged_with_its_status_and_duration
test_stats_count_requests_and_server_errors
test_each_prediction_is_written_to_the_log
test_hotter_machines_drift_on_temperature_only
test_drift_command_exit_code
```

Résultat après le Sprint 1 :

```
5 failed, 45 passed, 4 warnings in 20.54s
```

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

Aucun workflow correspondant ne se déclenche, car GitHub Actions recherche les fichiers de workflow uniquement dans le dossier `.github/workflows/` situé à la racine du dépôt.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Une pull request rouge indique qu'au moins une vérification a échoué. La fusion risque donc d'introduire du code défectueux dans la branche principale et de rendre l'application instable.

## 3. Sprint 2 : surveiller

Le middleware `log_requests` a été complété pour mesurer la durée des requêtes HTTP, enregistrer les codes de réponse et alimenter les compteurs.

La fonction `log_prediction` permet d'enregistrer les relevés et les résultats des prédictions dans un fichier JSONL.

La fonction `mean_shift` calcule la différence absolue entre les moyennes des nouvelles données et des données d'entraînement, divisée par l'écart-type des données d'entraînement.

Résultat des tests :

```
50 passed, 4 warnings in 29.11s
```

Trois lignes de `docker compose logs api` :

Exemple de sortie attendue, à remplacer par les logs réels :

```
api-1 | GET /health 200 0.7 ms
api-1 | POST /v1/predict 200 4.2 ms
api-1 | GET /stats 200 0.5 ms
```

Réponse de `GET /stats` après les essais :

Les statistiques doivent afficher le nombre total de requêtes, le nombre d'erreurs serveur 5xx et la durée moyenne des requêtes. Les valeurs réelles restent à relever.

| Relevés envoyés  | Commande                                | Sortie de python -m maintai.drift (variable, écart indicatif) | Code de sortie attendu |
| ---------------- | --------------------------------------- | ------------------------------------------------------------- | ---------------------- |
| Normaux          | simulate --key ...                      | temperature_c : environ 0.10, pas de dérive                   | 0                      |
| Puis plus chauds | simulate --key ... --hotter 15 --seed 2 | temperature_c : environ 0.77, DÉRIVE                          | 1                      |

Le seuil de détection est fixé à 0.5. Une variable est considérée en dérive lorsque son écart normalisé dépasse ce seuil.

Le run de la pull request après le Sprint 2 :

- Lien : [https://github.com/assia-marzak/TP7_dai/pull/1/checks](https://github.com/assia-marzak/TP7_dai/pull/1/checks)
- Commit : b7ec75e
- Durée : à relever dans GitHub Actions.
- Résultat : succès.
- Job test : réussi.
- Job image : réussi.
- Artefact du modèle : disponible.

La pull request est devenue verte après la correction des fonctions de surveillance et de détection de dérive.

## 4. Sprint 3 : publier et déployer

La pull request a été fusionnée dans la branche main.

Le workflow de main est vert.

Nom complet de l'image prévue pour la publication :

```
ghcr.io/assia-marzak/maintai:v0.5.0
```

La publication de l'image reste à confirmer, car le dernier workflow associé au tag v0.5.0 a échoué.

Sur le PC de déploiement :

Prénom du membre : à compléter.

Sortie attendue de `docker compose ps` :

```
NAME          IMAGE                                          STATUS    PORTS
maintai-api   ghcr.io/assia-marzak/maintai:v0.5.0          Up        0.0.0.0:8000->8000/tcp
maintai-ui    ghcr.io/assia-marzak/maintai:v0.5.0          Up        0.0.0.0:8501->8501/tcp
```

Exemple de résultats attendus des essais depuis un autre PC :

| Essai                          | Adresse utilisée        | Réponse attendue                                            |
| ------------------------------ | ----------------------- | ----------------------------------------------------------- |
| GET /health                    | http://<IP>:8000/health | {"status":"ok","model_loaded":true}                         |
| Interface Streamlit            | http://<IP>:8501        | Interface accessible et formulaire de prédiction disponible |
| simulate --url ... --hotter 15 | http://<IP>:8000        | 50 relevés chauds envoyés à l'API                           |

Sortie illustrative de `docker compose exec api python -m maintai.drift` :

```
50 relevés reçus, comparés à 2000 relevés d'entraînement
  temperature_c    écart  1.50   DÉRIVE
  vibration_mm_s   écart  0.08   ok
  load_pct         écart  0.12   ok
  runtime_hours    écart  0.09   ok

Dérive sur : temperature_c.
Vérifiez les capteurs, puis réentraînez si besoin.
```

Les valeurs exactes doivent être confirmées par l'exécution sur le PC de déploiement.

Pourquoi l'écart de `temperature_c` est-il plus grand ici qu'au Sprint 2, pour des relevés aussi chauds ?

Au Sprint 2, les relevés normaux et les relevés chauds sont mélangés dans le journal des prédictions. Les relevés normaux réduisent donc la moyenne globale.

Sur le PC de déploiement, seuls les relevés chauds sont envoyés dans un journal initialement vide. L'écart avec les données d'entraînement est donc plus important.

Mise à jour puis retour arrière :

| Étape          | Valeur de MAINTAI_IMAGE               | Version attendue dans /docs | Durée     |
| -------------- | ------------------------------------- | --------------------------- | --------- |
| Version 1      | ghcr.io/assia-marzak/maintai:v0.5.0 | 0.5.0                       | À mesurer |
| Version 2      | ghcr.io/assia-marzak/maintai:v0.5.1 | 0.5.1                       | À mesurer |
| Retour arrière | ghcr.io/assia-marzak/maintai:v0.5.0 | 0.5.0                       | À mesurer |

Pour effectuer la mise à jour, il suffit de modifier la variable `MAINTAI_IMAGE` dans le fichier `.env`, puis de relancer :

```
docker compose up -d
```

Pour revenir en arrière, on remet le tag de l'ancienne version dans le fichier `.env`, puis on relance la même commande.

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est pas ?

Le PC de déploiement doit disposer de :

- Docker Desktop et Docker Compose.
- Un fichier compose.yaml.
- Un fichier .env contenant le nom de l'image et la clé API.
- Le modèle entraîné.
- Les données de référence pour la détection de dérive.
- Une connexion permettant de télécharger l'image depuis GHCR.

Il n'est pas nécessaire d'installer Python, les bibliothèques Python, Git, MLflow ou DVC. Le code source n'a pas besoin d'être présent séparément sur le PC, car il est inclus dans l'image Docker.

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

| Critère                          | Notre chaîne (MLflow, DVC, Docker, Actions)                         | Kubeflow                                                      | Azure ML                                                          |
| -------------------------------- | ------------------------------------------------------------------- | ------------------------------------------------------------- | ----------------------------------------------------------------- |
| Où ça tourne                     | PC local, serveur Docker et GitHub Actions                          | Cluster Kubernetes local ou cloud                             | Cloud Microsoft Azure                                             |
| Ce qu'il faut installer ou payer | Python, Docker, MLflow, DVC et éventuellement les ressources GitHub | Kubernetes, Kubeflow et les ressources du cluster             | Abonnement Azure, calcul, stockage et services utilisés           |
| Suivi des expériences            | MLflow Tracking                                                     | Kubeflow Pipelines, métadonnées et intégrations MLflow        | Suivi intégré compatible avec MLflow                              |
| Pipeline d'entraînement planifié | GitHub Actions avec déclenchement schedule                          | Kubeflow Pipelines avec exécutions récurrentes                | Azure ML Pipelines avec planification                             |
| Mise en service du modèle        | FastAPI, Docker Compose et GHCR                                     | KServe sur Kubernetes                                         | Managed Online Endpoints                                          |
| Surveillance                     | Logs, /health, /stats et détection de dérive personnalisée          | Outils de monitoring Kubernetes et composants complémentaires | Azure Monitor et surveillance des modèles                         |
| Quand ça vaut la complexité      | Petits projets et petites équipes                                   | Nombreux modèles et pipelines complexes                       | Projets d'entreprise nécessitant une infrastructure cloud managée |

Pour MaintAI aujourd'hui, que recommandez-vous, et à partir de quand changeriez-vous d'avis ?

Je recommande de conserver la chaîne MLflow, DVC, Docker et GitHub Actions, car elle est simple, économique et suffisante pour les besoins actuels de MaintAI.

Kubeflow deviendrait intéressant si le projet devait gérer plusieurs modèles, de nombreux pipelines d'entraînement et des ressources distribuées.

Azure ML serait préférable si l'entreprise souhaitait utiliser une infrastructure cloud managée avec des besoins importants en disponibilité, sécurité, automatisation et montée en charge.

## 6. Décision : l'ADR 006

L'image Docker est construite et testée par GitHub Actions, puis publiée sur GHCR lorsqu'un tag de version est créé, tandis que le modèle entraîné et les données de référence sont distribués sous forme d'artefact du même workflow.

Le déploiement et le retour arrière sont réalisés en modifiant la version de l'image dans le fichier `.env` et en relançant Docker Compose, en conservant un modèle compatible avec la version déployée.

Cette solution limite les coûts d'infrastructure et simplifie le déploiement, mais nécessite une gestion manuelle des artefacts, des versions et de la surveillance.

## 7. Questions de compréhension

### 1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?

L'intégration continue vérifie automatiquement que les dépendances s'installent correctement, que le code respecte les règles de qualité, que l'entraînement fonctionne, que les tests passent et que l'image Docker peut être construite.

Elle ne garantit pas que le modèle donnera toujours de bonnes prédictions en production ni que les données réelles resteront identiques aux données d'entraînement.

### 2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?

Les tags permettent d'identifier précisément les versions destinées au déploiement.

Cela évite de publier une nouvelle image à chaque modification du code et facilite la traçabilité, la gestion des versions et le retour arrière.

### 3. Le mot de passe de ghcr.io n'apparaît nulle part dans ci.yml. D'où vient-il ?

Il provient du secret `GITHUB_TOKEN`, généré automatiquement par GitHub Actions pour chaque exécution du workflow.

Ce token permet de s'authentifier auprès de GHCR sans enregistrer de mot de passe dans le code source.

La permission `packages: write` autorise la publication de l'image.

### 4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?

Le troisième niveau, la surveillance des données et du modèle, peut détecter une dérive des données reçues par rapport aux données d'entraînement.

Cependant, une dérive ne prouve pas nécessairement que les prédictions sont fausses. Pour mesurer réellement leur qualité, il faut également disposer des résultats réels et calculer des métriques de performance.

Les trois niveaux de surveillance sont :

- Disponibilité du service : /health.
- Surveillance des requêtes : logs et /stats.
- Surveillance des données et du modèle : détection de dérive et suivi des performances.

## 8. Le rendu Git

- Lien de la pull request : [https://github.com/assia-marzak/TP7_dai/pull/1](https://github.com/assia-marzak/TP7_dai/pull/1)
- La CI est verte sur la pull request : oui.
- La pull request est fusionnée : oui.
- La CI est verte sur main : oui.
- Le tag v0.5.0 existe sur GitHub : oui.
- Publication de l'image v0.5.0 : à corriger.
- Le tag tp7 existe sur GitHub : à vérifier.
- git status avant le commit : working tree clean.
- Présence de .env, models/, logs/ ou data/\*.csv parmi les modifications affichées : non.

## 9. Ce qui reste flou

La différence entre la dérive des données et la dérive des performances du modèle nécessite encore quelques approfondissements.

Il serait également intéressant d'étudier comment automatiser le réentraînement du modèle lorsqu'une dérive est détectée, ainsi que la gestion automatique des versions et du retour arrière en production.

## Conclusion

Ce TP a permis de mettre en place une chaîne d'intégration continue pour MaintAI avec GitHub Actions, de compléter les mécanismes de surveillance de l'API et d'implémenter la détection de dérive des données.

Les 50 tests passent localement et la pull request est verte sur GitHub.

La publication des images versionnées sur GHCR et le déploiement avec Docker Compose permettent de séparer l'environnement de développement de l'environnement de production et de faciliter les mises à jour et les retours arrière. Leur validation pratique reste à finaliser.
