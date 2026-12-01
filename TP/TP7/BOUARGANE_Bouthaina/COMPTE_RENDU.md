# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :** G2  ·  **Membres :** Bouthaina Bouargane  ·  **Date :** 01/12/2026 ·  **Heure :**19:05

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP7.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

`.github/workflows/ci.yml`, à la racine du dépôt `tp7_devintelligent` (le projet est dans `TP/TP7`).

Dernière ligne de `python -m pytest` après la mise en place :

```
===== 8 failed, 42 passed, 4 warnings in 95.61s (0:01:35) =====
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
    working-directory: TP/TP7          # le projet est dans ce dossier du dépôt

jobs:
  test:
    runs-on: ubuntu-latest             # une machine Linux neuve, prêtée par GitHub
    steps:
      - uses: actions/checkout@v5      # 1. récupérer le code du commit
      - uses: actions/setup-python@v6  # 2. installer Python, comme sur nos PC
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: TP/TP7/requirements.txt
      # TODO sprint 1 : une ligne « - run: ... » par commande, dans cet ordre
      #   3. installer requirements.txt, puis le package en mode éditable
      #   4. ruff check maintai tests ui
      #   5. générer les données, puis entraîner le modèle
      #   6. lancer les tests
      - run: pip install -r requirements.txt   # ajout : 3. installer les bibliothèques
      - run: pip install -e .                  # ajout : 3. installer le package maintai (mode éditable)
      - run: ruff check maintai tests ui       # ajout : 4. vérifier le style du code
      - run: python -m maintai.dataset         # ajout : 5. générer les données (data/sensors.csv)
      - run: python -m maintai.train           # ajout : 5. entraîner le modèle (models/)
      - run: python -m pytest                  # ajout : 6. lancer les tests
      - uses: actions/upload-artifact@v6       # 7. le modèle produit, téléchargeable depuis la page du run
        with:
          name: maintai-modele
          path: |
            TP/TP7/models/
            TP/TP7/data/sensors.csv

  image:
    # TODO sprint 1 : ce job ne doit démarrer que si le job test est vert (needs)
    needs: test                        # ajout : attendre que le job test soit vert
    runs-on: ubuntu-latest
    # TODO sprint 1 : permissions : lire le code (contents), écrire les paquets (packages)
    permissions:                       # ajout : droits donnés au jeton GitHub pour ce job
      contents: read                   # ajout : lire le code du dépôt
      packages: write                  # ajout : publier l'image sur ghcr.io
    steps:
      - uses: actions/checkout@v5
      - run: docker build -t maintai:ci .
      - name: Publier l'image (tags v* seulement)
        # TODO sprint 1 : seulement pour un tag v* (condition if: sur github.ref)
        if: startsWith(github.ref, 'refs/tags/v')   # ajout : publier seulement pour un tag v0.5.0, v0.5.1...
        run: |
          IMAGE=ghcr.io/${GITHUB_REPOSITORY_OWNER,,}/maintai:${GITHUB_REF_NAME}
          echo "${{ secrets.GITHUB_TOKEN }}" | docker login ghcr.io -u "${{ github.actor }}" --password-stdin
          docker tag maintai:ci "$IMAGE"
          docker push "$IMAGE"
          echo "Image publiée : $IMAGE"
```

Le premier run de la pull request :

| Question | Réponse |
|---|---|
| lien du run (onglet Actions) | https://github.com/BouthainaBoubou/tp7_devintelligent/actions/runs/46697612651 |
| durée | 1 min 10 s (job `test`) |
| étape en échec | `Run python -m pytest` (12 s) : `5 failed, 45 passed, 4 warnings in 10.10s`, puis « Error: Process completed with exit code 1 » |
| étapes et job « skipped » | étapes `upload-artifact` et `Post Run setup-python` ; job `image` skipped (il attend `test` avec `needs`) |
| tests en échec (journal de l'étape rouge) | les 5 tests de `test_monitoring.py` : `test_each_request_is_logged_with_its_status_and_duration`, `test_stats_count_requests_and_server_errors`, `test_each_prediction_is_written_to_the_log`, `test_hotter_machines_drift_on_temperature_only`, `test_drift_command_exit_code` |

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

L'onglet Actions reste vide : aucun run ne démarre. GitHub ne lit les workflows que dans `.github/workflows` à la racine du dépôt, pas dans un sous-dossier. Les tests le signalent aussi (10 failed au lieu de 8).

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Parce que `main` doit toujours contenir du code testé. C'est de `main` qu'on crée le tag qui publie l'image déployée : une pull request rouge mettrait du code cassé dans la version mise en service.

## 3. Sprint 2 : surveiller

Trois lignes de `docker compose logs api` :

```
api-1  | 2026-12-01 17:16:28,889 INFO POST /v1/predict 200 56.5 ms
api-1  | 2026-12-01 17:16:29,069 INFO POST /v1/predict 200 54.9 ms
api-1  | 2026-12-01 17:16:41,193 INFO GET /stats 200 3.8 ms
```

Réponse de `GET /stats` après vos essais :

```
{"requests":101,"errors":0,"mean_latency_ms":53.6,"by_status":{"200":101}}
```

| Relevés envoyés | Commande | Sortie de `python -m maintai.drift` (variable, écart) | Code de sortie |
|---|---|---|---|
| normaux | `simulate --key ...` | 50 relevés (10 alertes) : temperature_c 0.02 ok, vibration_mm_s 0.06 ok, load_pct 0.02 ok, runtime_hours 0.12 ok ; « Pas de dérive. » | 0 |
| puis plus chauds | `simulate --key ... --hotter 15 --seed 2` | 100 relevés (19 alertes) : temperature_c 0.76 DÉRIVE, vibration_mm_s 0.03 ok, load_pct 0.04 ok, runtime_hours 0.13 ok | 1 |

Le run de la pull request après le sprint 2 : lien, durée, résultat.

https://github.com/BouthainaBoubou/tp7_devintelligent/actions/runs/46699801800 : 2 min 55 s (test 1 min 49 s, image 1 min 0 s), vert (« All checks have passed »), artefact `maintai-modele` de 45.5 KB.

## 4. Sprint 3 : publier et déployer

Le nom complet de l'image publiée (dernière ligne de l'étape « Publier l'image ») :

```
ghcr.io/bouthainaboubou/maintai:v0.5.0
```

Sur le PC de déploiement (prénom du membre : Bouthaina), sortie de `docker compose ps` :

```
NAME                 IMAGE                                    COMMAND                  SERVICE   CREATED          STATUS          PORTS
maintai-prod-api-1   ghcr.io/bouthainaboubou/maintai:v0.5.0   "uvicorn maintai.api…"   api       15 seconds ago   Up 14 seconds   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
maintai-prod-ui-1    ghcr.io/bouthainaboubou/maintai:v0.5.0   "python -m streamlit…"   ui        14 seconds ago   Up 14 seconds   0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

| Essai, depuis un **autre** PC | Adresse utilisée | Réponse |
|---|---|---|
| `GET /health` | `http://10.132.61.113:8000/health` | `{"status":"ok","model_loaded":true}` (depuis mon téléphone) |
| l'interface Streamlit | `http://10.132.61.113:8501` | page « MaintAI · prédiction de panne » : 5000 relevés, taux de panne 13.6 %, température moyenne 59.8 °C (depuis mon téléphone) |
| `simulate --url ... --hotter 15` | `http://10.132.61.113:8000` | « 50 relevés envoyés à http://10.132.61.113:8000 : 16 alertes » |


Sortie de `docker compose exec api python -m maintai.drift` sur le PC de déploiement :

```
50 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  1.48   DÉRIVE
  vibration_mm_s   écart  0.06   ok
  load_pct         écart  0.02   ok
  runtime_hours    écart  0.12   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
```

Pourquoi l'écart de `temperature_c` est-il plus grand ici qu'au sprint 2, pour des relevés aussi chauds ?

Au sprint 2, le journal contenait 50 relevés normaux et 50 relevés chauds : la moyenne ne montait qu'à moitié (0.76). Ici, le journal du conteneur ne contient que les 50 relevés chauds : on retrouve tout le décalage de +15 °C, soit environ 1,5 écart-type (1.48).

Mise à jour puis retour arrière :

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| version 1 | `ghcr.io/bouthainaboubou/maintai:v0.5.0` | 0.5.0 | premier lancement, image téléchargée en 20.0 s |
| version 2 | `ghcr.io/bouthainaboubou/maintai:v0.5.1` | 0.5.1 | 27.5 s (dont 20.2 s de téléchargement de l'image) |
| retour arrière | `ghcr.io/bouthainaboubou/maintai:v0.5.0` | 0.5.0 | 7.1 s (image déjà sur le PC) |

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

Il faut Docker, le `compose.yaml` de `deploy/`, un `.env` écrit à la main (`MAINTAI_IMAGE` et la clé) et les dossiers `models/` et `data/` de l'artefact `maintai-modele`. Il n'y a ni Python, ni le code source, ni Git, ni environnement virtuel.

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

Une page au plus. Complétez le tableau avec la démonstration et vos lectures.

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | nos PC, GitHub Actions et ghcr.io | sur un cluster Kubernetes (cloud ou sur site) | dans le cloud Microsoft Azure (service géré) |
| Ce qu'il faut installer ou payer | gratuit pour un dépôt public ; Docker Desktop sur le PC | logiciel gratuit, mais il faut un cluster Kubernetes et le maintenir | un abonnement Azure : on paie le calcul et le stockage utilisés |
| Suivi des expériences | MLflow (`mlflow.db` en local) | métadonnées et artefacts de Kubeflow Pipelines | suivi intégré, compatible MLflow |
| Pipeline d'entraînement planifié | aucun : la CI réentraîne seulement à un push | pipelines avec exécutions récurrentes | pipelines avec planification |
| Mise en service du modèle | image Docker et compose sur un PC, version choisie dans `.env` | KServe sur Kubernetes | endpoints gérés par Azure |
| Surveillance | `/health`, `/stats`, journal, `python -m maintai.drift` lancé à la main | à ajouter (Prometheus, Grafana) | surveillance du modèle et de la dérive intégrée |
| Quand ça vaut la complexité | un modèle, une petite équipe, peu de trafic | beaucoup de modèles et une équipe qui a déjà Kubernetes | une entreprise déjà sur Azure qui veut un service géré |

Pour MaintAI aujourd'hui, que recommandez-vous, et à partir de quand changeriez-vous d'avis ?

Notre chaîne : un seul modèle, peu de requêtes, et un retour arrière mesuré à 7.1 s. Je changerais d'avis s'il faut réentraîner automatiquement, faire tourner plusieurs modèles sur plusieurs machines, ou garantir la disponibilité du service : Azure ML si l'entreprise est déjà sur Azure, Kubeflow si elle a déjà un cluster Kubernetes.

## 6. Décision : l'ADR 006

Dans `docs/adr/006-deploiement.md` : comment l'image et le modèle arrivent sur le PC de déploiement, et comment revenir en arrière. Résumez en deux phrases :

L'image est publiée par la CI sur ghcr.io à chaque tag `v*` et téléchargée par `docker compose` sur le PC de déploiement ; le modèle vient de l'artefact `maintai-modele` du même run. Pour revenir en arrière, on remet l'ancien tag dans `MAINTAI_IMAGE` du `.env` et on relance `docker compose up -d` (7.1 s mesurées).

## 7. Questions de compréhension

1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?
   Elle vérifie que le projet s'installe sur une machine neuve, que le style est correct (ruff), que le modèle s'entraîne, que les 50 tests passent et que l'image se construit. Elle ne vérifie pas le déploiement réel (réseau, `.env`, modèle sur le PC), la qualité du modèle sur de vraies données, ni la dérive en service.
2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?
   Un tag donne un nom fixe à une version testée. À chaque push, on publierait des images non stables, on ne saurait plus quelle version tourne, et le retour arrière n'aurait pas de nom fiable.
3. Le mot de passe de ghcr.io n'apparaît nulle part dans `ci.yml`. D'où vient-il ?
   De `secrets.GITHUB_TOKEN` : GitHub crée ce jeton pour chaque run, avec seulement les droits donnés dans `permissions` (`packages: write`), et il expire à la fin du run.
4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?
   Le niveau 3, le modèle (journal des prédictions et `drift`), et seulement en partie : `drift` voit que les entrées changent, mais pour savoir que les prédictions sont fausses il faut connaître les vraies pannes.

## 8. Le rendu Git

- Lien de la pull request : https://github.com/BouthainaBoubou/tp7_devintelligent/pull/1 (sprints 1 et 2), https://github.com/BouthainaBoubou/tp7_devintelligent/pull/2 (version 0.5.1), https://github.com/BouthainaBoubou/tp7_devintelligent/pull/3 (compte rendu et ADR 006)
- La CI est verte sur la pull request : oui
- Le tag `tp7` existe sur GitHub : oui
- `git status` avant le commit : `.env`, `models/`, `logs/` ou `data/*.csv` apparaissaient-ils ? non

## 9. Ce qui reste flou

Le modèle est copié à la main depuis l'artefact de la CI : je ne sais pas encore comment l'automatiser sur un vrai serveur, ni combien de temps GitHub garde l'artefact.
