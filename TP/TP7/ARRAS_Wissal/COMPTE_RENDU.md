# Compte rendu – TP7 : Intégration continue, surveillance et déploiement

**Groupe :** G2  
**Membre :** WISSAL ARRAS  
**Date :** 01/12/2026  
**Heure :** 20:05

## 1. Mise en place

**Emplacement du fichier `ci.yml` dans le dépôt :**

Le fichier se trouve dans `.github/workflows/ci.yml`, à la racine du dépôt `tp7_devintelligent`. Le projet lui-même est situé dans le dossier `TP/TP7`.

**Dernière ligne de l'exécution de `python -m pytest` après la mise en place :**

```text
8 failed, 42 passed, 4 warnings in 95.61s (0:01:35)
```

## 2. Sprint 1 : intégration continue

### Fichier `ci.yml` – Les deux jobs

Le workflow CI de MaintAI est configuré pour être exécuté lors de chaque push sur la branche `main` et à chaque pull request. Il permet de vérifier le code, d'entraîner le modèle, d'exécuter les tests et de construire l'image Docker.

Lorsqu'un tag commençant par `v` est créé (par exemple `v0.5.0` ou `v0.5.1`), l'image Docker est également publiée sur GitHub Container Registry (GHCR).

Le fichier doit obligatoirement se trouver à l'emplacement suivant :

```text
.github/workflows/ci.yml
```

Le projet étant situé dans `TP/TP7`, le répertoire de travail est défini à ce niveau.

### Job `test`

Le job `test` s'exécute sur une machine Linux fournie par GitHub Actions. Les différentes étapes permettent de récupérer le code, d'installer Python 3.11 et les dépendances, de vérifier la qualité du code, de générer les données, d'entraîner le modèle et d'exécuter les tests.

Les commandes exécutées sont les suivantes :

- Installation des dépendances avec `pip install -r requirements.txt`.
- Installation du package MaintAI en mode éditable avec `pip install -e .`.
- Vérification du code à l'aide de Ruff : `ruff check maintai tests ui`.
- Génération des données avec `python -m maintai.dataset`.
- Entraînement du modèle avec `python -m maintai.train`.
- Exécution des tests avec `python -m pytest`.

À la fin du job, le modèle généré ainsi que le fichier `data/sensors.csv` sont sauvegardés sous forme d'artefact téléchargeable depuis la page du run.

### Job `image`

Le job `image` dépend du succès du job `test` grâce à la directive `needs: test`. Il ne peut donc être exécuté que si les vérifications précédentes sont validées.

Il dispose des permissions nécessaires pour lire le dépôt et publier les packages sur GHCR. Il construit l'image Docker à partir du Dockerfile, puis la publie uniquement lorsqu'un tag de version `v*` est détecté.

L'image est nommée selon le format :

```text
ghcr.io/wiss-byte/maintai:<version>
```

L'authentification auprès de GHCR utilise le secret `GITHUB_TOKEN` fourni par GitHub Actions.

### Premier run de la pull request

**Lien du run :**  
https://github.com/Wiss-byte/tp7_devintelligent/actions/runs/46697612651

| Élément | Résultat |
|---|---|
| Durée du job `test` | 1 min 10 s |
| Étape en échec | `Run python -m pytest` |
| Durée de l'étape | 12 s |
| Résultat des tests | 5 failed, 45 passed, 4 warnings |
| Erreur finale | `Error: Process completed with exit code 1` |

Les cinq tests en échec appartiennent au fichier `test_monitoring.py` :

- `test_each_request_is_logged_with_its_status_and_duration`
- `test_stats_count_requests_and_server_errors`
- `test_each_prediction_is_written_to_the_log`
- `test_hotter_machines_drift_on_temperature_only`
- `test_drift_command_exit_code`

Les étapes suivantes, notamment `upload-artifact`, ont été ignorées, tout comme le job `image`, qui dépend de la réussite du job `test`.

### Pourquoi l'onglet Actions reste-t-il vide lorsque `ci.yml` est placé dans `TP/TP7/.github/workflows/` ?

L'onglet Actions reste vide car GitHub ne détecte pas le workflow. Les fichiers de configuration GitHub Actions doivent être placés dans le dossier `.github/workflows/` situé à la racine du dépôt.

Le placement du fichier dans un sous-dossier empêche donc le démarrage du workflow. Les tests signalent également cette erreur, avec 10 échecs au lieu de 8.

### Pourquoi ne faut-il pas fusionner une pull request dont les tests sont en échec ?

Une pull request rouge ne doit pas être fusionnée, car la branche `main` doit contenir uniquement du code validé et fonctionnel.

Cette branche sert également de base à la création des tags utilisés pour publier les images Docker destinées au déploiement. Fusionner du code défectueux pourrait donc compromettre la version mise en production.

---

## 3. Sprint 2 : surveillance

### Extraits des logs de Docker Compose

Trois lignes extraites de la commande `docker compose logs api` :

```text
api-1 | 2026-12-01 17:16:28,889 INFO POST /v1/predict 200 56.5 ms
api-1 | 2026-12-01 17:16:29,069 INFO POST /v1/predict 200 54.9 ms
api-1 | 2026-12-01 17:16:41,193 INFO GET /stats 200 3.8 ms
```

### Résultat de la requête `GET /stats`

Après les différents essais, la requête retourne les statistiques suivantes :

```json
{
  "requests": 101,
  "errors": 0,
  "mean_latency_ms": 53.6,
  "by_status": {
    "200": 101
  }
}
```

### Résultats des tests de dérive

Les essais ont été réalisés à l'aide de la commande `python -m maintai.drift`.

| Commande | Relevés envoyés | Température | Vibration | Charge | Durée de fonctionnement | Code de sortie |
|---|---:|---|---|---|---|---:|
| `simulate --key ...` | 50 (10 alertes) | 0.02 – OK | 0.06 – OK | 0.02 – OK | 0.12 – OK | 0 |
| `simulate --key ... --hotter 15 --seed 2` | 100 (19 alertes) | 0.76 – DÉRIVE | 0.03 – OK | 0.04 – OK | 0.13 – OK | 1 |

Dans le premier cas, aucune dérive n'est détectée. Dans le second, l'augmentation de la température entraîne une dérive significative, tandis que les autres variables restent dans les limites normales.

### Run de la pull request après le sprint 2

**Lien :**  
https://github.com/Wiss-byte/tp7_devintelligent/actions/runs/46699801800

Le workflow s'est exécuté en 2 min 55 s, dont 1 min 49 s pour le job `test` et 1 min pour le job `image`.

Le résultat est positif : tous les contrôles ont été validés et l'artefact `maintai-modele`, d'une taille de 45,5 KB, a été généré.

---

## 4. Sprint 3 : publication et déploiement

### Publication de l'image Docker

L'image publiée sur GitHub Container Registry est :

```text
ghcr.io/wiss-byte/maintai:v0.5.0
```

### Déploiement sur le PC de Wissal Arras

La commande `docker compose ps` affiche les conteneurs suivants :

| Nom | Image | Service | Statut | Ports |
|---|---|---|---|---|
| `maintai-prod-api-1` | `ghcr.io/wiss-byte/maintai:v0.5.0` | api | Up 14 seconds | 8000 |
| `maintai-prod-ui-1` | `ghcr.io/wiss-byte/maintai:v0.5.0` | ui | Up 14 seconds | 8501 |

Les deux services sont opérationnels et les ports 8000 et 8501 sont accessibles depuis le réseau.

### Tests depuis un autre PC

Les tests ont été effectués depuis un téléphone.

**Adresse utilisée pour vérifier l'API :**

```text
http://10.132.61.113:8000/health
```

**Réponse obtenue :**

```json
{
  "status": "ok",
  "model_loaded": true
}
```

L'API fonctionne correctement et le modèle est bien chargé.

**Interface Streamlit :**

```text
http://10.132.61.113:8501
```

La page « MaintAI · prédiction de panne » affiche les informations suivantes :

- 5 000 relevés ;
- taux de panne de 13,6 % ;
- température moyenne de 59,8 °C.

### Test de simulation avec température élevée

La commande suivante a été exécutée :

```text
simulate --url ... --hotter 15
```

Résultat :

```text
50 relevés envoyés à http://10.132.61.113:8000 : 16 alertes
```

### Détection de dérive sur le PC de déploiement

La commande exécutée est :

```bash
docker compose exec api python -m maintai.drift
```

Le système a comparé les 50 relevés reçus aux 5 000 relevés utilisés pour l'entraînement.

| Variable | Écart | Résultat |
|---|---:|---|
| `temperature_c` | 1.48 | DÉRIVE |
| `vibration_mm_s` | 0.06 | OK |
| `load_pct` | 0.02 | OK |
| `runtime_hours` | 0.12 | OK |

Le système détecte une dérive uniquement sur la température et recommande de vérifier les capteurs puis de réentraîner le modèle si nécessaire.

### Pourquoi l'écart de température est-il plus important qu'au sprint 2, malgré des relevés aussi chauds ?

Au sprint 2, les données contenaient 50 relevés normaux et 50 relevés chauds. La présence des relevés normaux réduisait l'augmentation moyenne de température, ce qui expliquait un écart de 0,76.

Dans le cas du déploiement, le journal ne contient que les 50 relevés chauds. La totalité du décalage de température de +15 °C est donc prise en compte, ce qui correspond à environ 1,5 écart-type et explique l'écart mesuré de 1,48.

### Mise à jour et retour arrière

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| Version 1 | `ghcr.io/wiss-byte/maintai:v0.5.0` | 0.5.0 | 20,0 s |
| Version 2 | `ghcr.io/wiss-byte/maintai:v0.5.1` | 0.5.1 | 27,5 s |
| Retour arrière | `ghcr.io/wiss-byte/maintai:v0.5.0` | 0.5.0 | 7,1 s |

La première version a nécessité 20 secondes pour son lancement, principalement en raison du téléchargement de l'image. La mise à jour vers la version 0.5.1 a pris 27,5 secondes, dont 20,2 secondes consacrées au téléchargement de l'image. Le retour vers la version 0.5.0 a été effectué en 7,1 secondes, puisque l'image était déjà présente sur la machine.

### Quels éléments sont nécessaires sur le PC de déploiement et lesquels ne sont pas nécessaires ?

Le PC de déploiement doit disposer de Docker, du fichier `compose.yaml` présent dans `deploy/`, d'un fichier `.env` créé manuellement contenant `MAINTAI_IMAGE` et la clé, ainsi que des dossiers `models/` et `data/` récupérés depuis l'artefact `maintai-modele`.

En revanche, l'installation de Python, du code source, de Git ou d'un environnement virtuel n'est pas nécessaire sur cette machine.

---

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow et Azure ML

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne ? | Sur nos PC, GitHub Actions et GHCR | Sur un cluster Kubernetes, cloud ou local | Sur le cloud Microsoft Azure |
| Installation et coût | Gratuit pour un dépôt public ; Docker Desktop sur le PC | Logiciel gratuit, mais nécessite un cluster Kubernetes à installer et maintenir | Abonnement Azure, avec facturation du calcul et du stockage utilisés |
| Suivi des expériences | MLflow avec `mlflow.db` en local | Métadonnées et artefacts de Kubeflow Pipelines | Suivi intégré et compatibilité avec MLflow |
| Pipeline d'entraînement planifié | Aucun : réentraînement uniquement lors d'un push en CI | Pipelines avec exécutions récurrentes | Pipelines avec planification |
| Mise en service du modèle | Image Docker et Compose sur un PC, avec version choisie dans `.env` | KServe sur Kubernetes | Endpoints gérés par Azure |
| Surveillance | `/health`, `/stats`, logs et commande `python -m maintai.drift` lancée manuellement | Solutions à ajouter, comme Prometheus et Grafana | Surveillance du modèle et de la dérive intégrée |
| Quand choisir cette solution ? | Un modèle, une petite équipe et peu de trafic | Plusieurs modèles et une équipe disposant déjà de Kubernetes | Une entreprise utilisant déjà Azure et souhaitant un service managé |

### Quelle solution recommander pour MaintAI et dans quelles conditions changer d'avis ?

Pour MaintAI, notre chaîne actuelle reste la solution la plus adaptée. Elle permet de gérer un modèle unique, avec peu de requêtes, tout en offrant la possibilité de revenir à une version précédente en seulement 7,1 secondes.

Nous envisagerions une autre solution si le projet nécessitait un réentraînement automatique, l'exécution de plusieurs modèles sur différentes machines ou une garantie de disponibilité du service. Dans ce cas, Azure ML serait privilégié si l'entreprise utilise déjà Azure, tandis que Kubeflow serait plus pertinent si elle dispose déjà d'un cluster Kubernetes.

---

## 6. Décision : ADR 006 – Déploiement

Dans le document `docs/adr/006-deploiement.md`, la décision concerne le mécanisme de publication de l'image Docker, le transfert du modèle vers le PC de déploiement et la procédure de retour à une version précédente.

L'image Docker est publiée par la CI sur GHCR à chaque création d'un tag `v*`, puis téléchargée sur le PC de déploiement à l'aide de Docker Compose. Le modèle est récupéré depuis l'artefact `maintai-modele` généré lors du même run.

En cas de problème, le retour arrière consiste à remplacer l'ancien tag dans `MAINTAI_IMAGE` du fichier `.env`, puis à relancer `docker compose up -d`. Cette opération a été réalisée en 7,1 secondes.

---

## 7. Questions de compréhension

### Intégration continue : que vérifie-t-elle et que ne vérifie-t-elle pas ?

L'intégration continue vérifie que le projet peut être installé sur une machine neuve, que le code respecte les règles de style définies par Ruff, que le modèle peut être entraîné, que les 50 tests sont exécutés avec succès et que l'image Docker peut être construite.

Cependant, elle ne valide pas le déploiement réel, notamment la configuration réseau, le fichier `.env` ou la présence du modèle sur le PC de déploiement. Elle ne permet pas non plus de vérifier la qualité du modèle sur des données réelles ni de détecter une dérive en conditions d'utilisation.

### Pourquoi l'image Docker est-elle publiée uniquement lors d'un tag `v*` et non à chaque push ?

Un tag permet d'identifier précisément une version validée du projet. Il garantit que l'image publiée correspond à une version stable et facilite son identification lors du déploiement.

Publier une image à chaque push risquerait de produire des versions non validées, compliquerait le suivi des versions en service et rendrait le retour arrière moins fiable.

### Pourquoi le mot de passe de GHCR n'apparaît-il pas dans `ci.yml` ? D'où provient-il ?

Le mot de passe n'est pas directement inscrit dans le fichier `ci.yml`. L'authentification utilise le secret `secrets.GITHUB_TOKEN`, généré automatiquement par GitHub pour chaque exécution du workflow.

Ce jeton possède uniquement les permissions définies dans la configuration, notamment `packages: write` pour permettre la publication de l'image. Il est temporaire et expire à la fin du run.

### Si `/health` retourne `ok` mais que les prédictions sont incorrectes, quel niveau de surveillance peut le détecter ?

Le troisième niveau de surveillance, consacré au modèle, peut partiellement détecter ce problème grâce au journal des prédictions et à la détection de dérive.

La dérive permet d'identifier un changement dans les données d'entrée, mais elle ne suffit pas à déterminer si les prédictions sont réellement erronées. Pour confirmer leur exactitude, il est nécessaire de disposer des résultats réels des pannes afin de les comparer aux prédictions du modèle.

---

## 8. Rendu Git

| Élément | Résultat |
|---|---|
| Pull request des sprints 1 et 2 | `Wiss-byte/tp7_devintelligent#1` |
| Pull request version 0.5.1 | `Wiss-byte/tp7_devintelligent#2` |
| Pull request compte rendu et ADR 006 | `Wiss-byte/tp7_devintelligent#3` |
| CI verte sur la pull request | Oui |
| Tag `tp7` présent sur GitHub | Oui |
| Fichiers `.env`, `models/`, `logs/` ou `data/*.csv` présents dans `git status` avant commit | Non |

---

## 9. Points restant à clarifier

Le transfert du modèle vers le PC de déploiement est actuellement effectué manuellement à partir de l'artefact généré par la CI.

Il reste à déterminer comment automatiser ce transfert sur un serveur réel et à vérifier la durée de conservation des artefacts par GitHub.

---

**Fin du compte rendu.**
