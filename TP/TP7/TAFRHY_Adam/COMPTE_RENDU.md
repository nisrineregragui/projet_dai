# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :** G2 · **Membres :** Adam TAFRHY · **Date :** 1/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP7.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

/Users/adam/Documents/DAI/Session_9/.github/workflows/ci.yml

Dernière ligne de `python -m pytest` après la mise en place :

```
=================== 8 failed, 42 passed, 4 warnings in 40.73s ===================
```

## 2. Sprint 1 : le fichier ci.yml

Votre fichier `ci.yml` (les deux jobs) :

```yaml
# Intégration continue de MaintAI (TP7).
# GitHub ne lit ce fichier qu'à la racine du dépôt : .github/workflows/ci.yml
# À chaque push sur main et à chaque pull request : lint, entraînement, tests, image Docker.
# À chaque tag v* (v0.5.0, v0.5.1...) : l'image est en plus publiée sur ghcr.io.

name: ci

on:
  push:
    branches: [main]
    tags: ["v*"]
  pull_request:

defaults:
  run:
    working-directory: TP/TP7 # le projet est dans ce dossier du dépôt

jobs:
  test:
    runs-on: ubuntu-latest # une machine Linux neuve, prêtée par GitHub
    steps:
      - uses: actions/checkout@v5 # 1. récupérer le code du commit
      - uses: actions/setup-python@v6 # 2. installer Python, comme sur nos PC
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: TP/TP7/requirements.txt
      # TODO sprint 1 : une ligne « - run: ... » par commande, dans cet ordre
      #   3. installer requirements.txt, puis le package en mode éditable
      #   4. ruff check maintai tests ui
      #   5. générer les données, puis entraîner le modèle
      #   6. lancer les tests
      - run: pip install -r requirements.txt
      - run: pip install -e .
      - run: ruff check maintai tests ui
      - run: python -m maintai.dataset
      - run: python -m maintai.train
      - run: python -m pytest
      - uses: actions/upload-artifact@v6 # 7. le modèle produit, téléchargeable depuis la page du run
        with:
          name: maintai-modele
          path: |
            TP/TP7/models/
            TP/TP7/data/sensors.csv

  image:
    # TODO sprint 1 : ce job ne doit démarrer que si le job test est vert (needs)
    needs: test
    runs-on: ubuntu-latest
    # TODO sprint 1 : permissions : lire le code (contents), écrire les paquets (packages)
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v5
      - run: docker build -t maintai:ci .
      - name: Publier l'image (tags v* seulement)
        # TODO sprint 1 : seulement pour un tag v* (condition if: sur github.ref)
        if: startsWith(github.ref, 'refs/tags/v')
        run: |
          IMAGE=ghcr.io/${GITHUB_REPOSITORY_OWNER,,}/maintai:${GITHUB_REF_NAME}
          echo "${{ secrets.GITHUB_TOKEN }}" | docker login ghcr.io -u "${{ github.actor }}" --password-stdin
          docker tag maintai:ci "$IMAGE"
          docker push "$IMAGE"
          echo "Image publiée : $IMAGE"
```

Le premier run de la pull request :

| Question                                  | Réponse                                                                                             |
| ----------------------------------------- | --------------------------------------------------------------------------------------------------- |
| lien du run (onglet Actions)              | https://github.com/adamtaf/Session9_DAI/actions/runs/46705068271                                    |
| durée                                     | 1m 44s (job test : 1m 40s)                                                                          |
| étape en échec                            | Run python -m pytest (dans le job test)                                                             |
| étapes et job « skipped »                 | L'étape actions/upload-artifact@v6 (dans le job test) et tout le job image (ignoré car needs: test) |
| tests en échec (journal de l'étape rouge) | Les 5 tests de tests/test_monitoring.py                                                             |

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

L'onglet Actions reste vide et aucun workflow n'est déclenché lors d'un git push ou d'une pull request. GitHub Actions ne recherche et ne lit les fichiers de workflow que dans le dossier .github/workflows/ situé strictement à la racine du dépôt Git (depot/.github/workflows/), et ignore tout dossier .github placé dans un sous-répertoire comme TP/TP7/.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Un run rouge signifie qu'au moins une étape de vérification (style du code avec ruff, entraînement ou tests unitaires pytest) a échoué. Fusionner une telle pull request introduirait du code cassé ou non conforme dans la branche principale main (violant la garantie selon laquelle le code de main passe toujours les tests), empêcherait la construction saine de l'image Docker et risquerait de déployer une version défaillante en production.

## 3. Sprint 2 : surveiller

Trois lignes de `docker compose logs api` :

```
2026-12-01 17:57:31,977 INFO GET /health 200 2.3 ms
2026-12-01 17:57:32,321 INFO POST /v1/predict 200 3.6 ms
2026-12-01 17:57:32,324 INFO POST /v1/predict 200 1.5 ms
```

Réponse de `GET /stats` après vos essais :

```
{"requests":101,"errors":0,"mean_latency_ms":1.3,"by_status":{"200":101}}
```

| Relevés envoyés  | Commande                                      | Sortie de `python -m maintai.drift` (variable, écart)                                         | Code de sortie |
| ---------------- | --------------------------------------------- | --------------------------------------------------------------------------------------------- | -------------- |
| normaux          | `simulate --key demo123 --seed 1`             | temperature_c 0.02 ; vibration_mm_s 0.06 ; load_pct 0.02 ; runtime_hours 0.12 ; pas de dérive | 0              |
| puis plus chauds | `simulate --key demo123 --hotter 15 --seed 2` | temperature_c 0.76 (DÉRIVE) ; autres variables sous 0.13 ; dérive sur temperature_c           | 1              |

Le run de la pull request après le sprint 2 : lien, durée, résultat.
https://github.com/adamtaf/Session9_DAI/actions/runs/46712100902 · Durée : 2m 49s (job test : 1m 37s, job image : 1m 4s) · Résultat : Success

## 4. Sprint 3 : publier et déployer

Le nom complet de l'image publiée (dernière ligne de l'étape « Publier l'image ») :

```
ghcr.io/adamtaf/maintai:v0.5.0
```

Sur le PC de déploiement (prénom du membre : Adam), sortie de `docker compose ps` :

```
NAME           IMAGE                            COMMAND                  SERVICE   CREATED        STATUS                  PORTS
deploy-api-1   ghcr.io/adamtaf/maintai:v0.5.0   "uvicorn maintai.api…"   api       1 second ago   Up Less than a second   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
deploy-ui-1    ghcr.io/adamtaf/maintai:v0.5.0   "python -m streamlit…"   ui        1 second ago   Up Less than a second   0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

| Essai, depuis un **autre** PC    | Adresse utilisée                 | Réponse                                  |
| -------------------------------- | -------------------------------- | ---------------------------------------- |
| `GET /health`                    | `http://192.168.1.6:8000/health` | `{"status":"ok","model_loaded":true}`    |
| l'interface Streamlit            | `http://192.168.1.6:8501`        | Interface accessible depuis le telephone |
| `simulate --url ... --hotter 15` | `http://192.168.1.6:8000`        | 50 relevés envoyés ; 19alertes           |

Sortie de `docker compose exec api python -m maintai.drift` sur le PC de déploiement :

```
50 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  1.54   DÉRIVE
  vibration_mm_s   écart  0.01   ok
  load_pct         écart  0.06   ok
  runtime_hours    écart  0.14   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
```

Pourquoi l'écart de `temperature_c` est-il plus grand ici qu'au sprint 2, pour des relevés aussi chauds ?

Au Sprint 2, le journal logs/predictions.jsonl contenait déjà les 50 relevés normaux du premier essai (--seed 1) lorsque les 50 relevés chauds (--hotter 15 --seed 2) ont été ajoutés : la moyenne globale était calculée sur 100 relevés moitié normaux, moitié chauds, ce qui diluait le décalage thermique de moitié (0.76). Sur le conteneur de déploiement neuf, le journal était vide au départ et ne contient que les 50 relevés chauds (+15 °C), produisant un écart deux fois plus élevé (1.54).

Mise à jour puis retour arrière :

| Étape          | Valeur de `MAINTAI_IMAGE`        | Version affichée dans `/docs` | Durée  |
| -------------- | -------------------------------- | ----------------------------- | ------ |
| version 1      | `ghcr.io/adamtaf/maintai:v0.5.0` | MaintAI API 0.5.0             | 30.2 s |
| version 2      | `ghcr.io/adamtaf/maintai:v0.5.1` | MaintAI API 0.5.1             | 31.5 s |
| retour arrière | `ghcr.io/adamtaf/maintai:v0.5.0` | MaintAI API 0.5.0             | 1.4 s  |

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

Il faut Docker, Docker Compose, le fichier `deploy/compose.yaml`, le fichier `.env`, les dossiers `models/` et `data/` issus de l'artefact CI, ainsi qu'un accès réseau au registre GHCR. Python, le code source du projet, les dépendances Python locales et un build local du modèle ne sont pas nécessaires : le conteneur contient le code et les bibliothèques de l'image.

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

Une page au plus. Complétez le tableau avec la démonstration et vos lectures.

| Critère                          | Notre chaîne (MLflow, DVC, Docker, Actions)                                    | Kubeflow                                                     | Azure ML                                                     |
| -------------------------------- | ------------------------------------------------------------------------------ | ------------------------------------------------------------ | ------------------------------------------------------------ |
| Où ça tourne                     | PC et runners GitHub Actions ; données/modèle en volume sur Docker             | Cluster Kubernetes                                           | Cloud Azure                                                  |
| Ce qu'il faut installer ou payer | Python, Docker, MLflow/DVC ; GitHub Actions selon les quotas                   | Kubernetes, Kubeflow, stockage, ressources de calcul         | Abonnement Azure, ressources, jobs, services gérés           |
| Suivi des expériences            | MLflow : paramètres, métriques, artefacts et empreinte des données             | Expériences et runs intégrés au cluster                      | Azure ML Jobs, modèles, métadonnées et catalogues            |
| Pipeline d'entraînement planifié | Démarrage manuel ou CI sur push/tag ; pas de planificateur ML dédié            | Pipelines Kubernetes planifiables                            | Jobs, pipelines, schedules et data/compute managed           |
| Mise en service du modèle        | Image Docker versionnée et publiée sur GHCR                                    | Services Kubernetes, serving, canary/rollout                 | Endpoints managés en temps réel ou batch                     |
| Surveillance                     | `/health`, `/stats`, journaux, `logs/predictions.jsonl` et détection de dérive | Logs Kubernetes, métriques et composants observables         | Monitoring, Application Insights, métriques et data drift    |
| Quand ça vaut la complexité      | Petite équipe ou application locale avec peu de trafic                         | Organisation déjà sur Kubernetes et besoins à grande échelle | Équipe Azure ayant besoin de services managés et gouvernance |

Pour MaintAI aujourd'hui, que recommandez-vous, et à partir de quand changeriez-vous d'avis ?

Je recommande de conserver MLflow + DVC + Docker + GitHub Actions : cette chaîne est suffisante pour un petit modèle unique, facile à expliquer, à auditer et à rollback sur une machine Docker. Je changerais d'avis si plusieurs équipes, environnements ou modèles devaient être servis, si les déploiements devenaient fréquents sur plusieurs serveurs, ou si une forte exigence de traçabilité, sécurité, autoscaling et gouvernance imposait une plateforme managée. À ce stade, Azure ML ou Kubeflow ajouteraient surtout de l'exploitation avant d'apporter assez de valeur.

## 6. Décision : l'ADR 006

Dans `docs/adr/006-deploiement.md` : comment l'image et le modèle arrivent sur le PC de déploiement, et comment revenir en arrière. Résumez en deux phrases :

Sur la machine de déploiement, Docker Compose récupère l'image versionnée depuis GHCR, tandis que le modèle et les données d'entraînement arrivent séparément via l'artefact `maintai-modele` placé dans `models/` et `data/`. Pour revenir en arrière, il suffit de remettre dans `.env` un ancien tag publié dans `MAINTAI_IMAGE`, puis d'exécuter `docker compose up -d` afin de recréer les conteneurs avec cette image.

## 7. Questions de compréhension

1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?
   Elle vérifie automatiquement le lint, la génération des données, l'entraînement, les tests pytest et la construction de l'image Docker. Elle ne vérifie pas la qualité métier réelle des prédictions, la disponibilité depuis un autre PC, la dérive à long terme avec les vrais relevés, ni tous les effets de production.
2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?
   Un tag marque une version explicite et reproductible destinée à la publication. Publier à chaque push créerait trop d'artefacts, rendrait les releases plus difficiles à identifier et ne distinguerait pas clairement une modification candidate d'une version stable.
3. Le mot de passe de ghcr.io n'apparaît nulle part dans `ci.yml`. D'où vient-il ?
   GitHub fournit automatiquement le secret `secrets.GITHUB_TOKEN` au workflow, avec les permissions accordées au job. Ce jeton temporaire est utilisé pour s'authentifier à GHCR ; il ne doit pas être écrit en clair dans `ci.yml`.
4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?
   Le troisième niveau, la surveillance du modèle : les journaux de prédictions et `python -m maintai.drift` permettent de comparer les entrées reçues aux données d'entraînement. Une bonne santé HTTP ne dit rien sur la qualité du modèle.

## 8. Le rendu Git

- Lien de la pull request : https://github.com/nisrineregragui/projet_dai
- La CI est verte sur la pull request : oui
- Le tag `tp7` existe sur GitHub : non
- `git status` avant le commit : `.env`, `models/`, `logs/` ou `data/*.csv` apparaissaient-ils ? non

## 9. Ce qui reste flou

Tout est clair.
