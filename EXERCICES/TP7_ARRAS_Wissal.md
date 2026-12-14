# TP7 — Intégrer, déployer et surveiller

**Nom :** ARRAS Wissal · **Groupe :** G2

## Exercice 1 — La CI en panne

### a) Prédictions

| Variante | Erreur | Conséquence |
|---|---|---|
| A | Chemin `TP/tp7` au lieu de `TP/TP7` | Dossier introuvable sous Linux |
| B | Absence de `needs: test` | Construction indépendante des tests |
| C | `refs/heads/v` au lieu de `refs/tags/v` | Publication ignorée sur les tags |
| D | Tabulation dans le YAML | Workflow invalide |

### b) Vérification

Commande : `python -m pytest tests/test_ci.py`.

Résultats attendus : A, B et C : 5 réussites et 1 échec chacun ; D : 1 réussite et 5 échecs. Résultats personnels : à vérifier.

### c) Analyse

B et C peuvent passer inaperçues sur une pull request. B est la plus dangereuse car une image défectueuse pourrait être publiée malgré l'échec des tests.

## Exercice 2 — Combien de relevés chauds pour l'alarme ?

### a) Calcul

Pour 50 relevés normaux et k relevés chauds, la moyenne est 59,8 + 15k/(50+k). L'écart normalisé est E(k) = 1,5k/(50+k).

E(k) > 0,5 implique 1,5k > 25 + 0,5k, donc k > 25. Le minimum théorique est **26 relevés**.

### b) Vérification

| k | Écart théorique | Alarme attendue |
|---:|---:|---|
| 25 | 0,500 | Non |
| 26 | 0,513 | Oui |

Mesures personnelles : à compléter.

### c) Analyse

Les fluctuations aléatoires expliquent les écarts entre théorie et expérience. Avec 500 relevés normaux, 1,5k/(500+k) > 0,5 donne k > 250, soit 251 relevés chauds au minimum. Un historique important dilue les anomalies récentes.

## Exercice 3 — Une fenêtre récente

### a) Prédiction

Pour 200 relevés normaux suivis de 40 relevés chauds :

| Fenêtre | Écart théorique |
|---|---:|
| Complète | 0,25 |
| 100 | 0,60 |
| 50 | 1,20 |
| 30 | 1,50 |

### b) Vérification

```bash
python -m maintai.drift
python -m maintai.drift --last 100
python -m maintai.drift --last 50
python -m maintai.drift --last 30
```

Une alarme est attendue pour les trois fenêtres récentes. Mesures personnelles : à compléter.

### c) Compromis

Je choisirais 60 relevés pour surveiller une heure à raison d'un relevé par minute. Une petite fenêtre réagit rapidement ; une grande fenêtre limite les alertes liées au bruit.

## Exercice 4 — Quelle version tourne ?

### a) Prédiction

Le test de `/health` peut échouer si le JSON est comparé intégralement après l'ajout de `version`. Ce champ devrait disparaître lors du retour à v0.5.0.

### b) Vérification

```bash
curl http://localhost:8000/health
docker compose ps
```

Réponses attendues :

- v0.5.2 : `{"status":"ok","model_loaded":true,"version":"0.5.2"}`
- v0.5.0 : `{"status":"ok","model_loaded":true}`

Déploiement et retour arrière : à vérifier expérimentalement.

### c) Analyse

Il est préférable d'adapter le test aux champs attendus. Ajouter un champ est généralement compatible avec les clients existants, contrairement au renommage de `status` qui peut casser le CLI et l'interface web.

## Exercice 5 — Un test de fumée pour l'image

### a) Prédiction

Une commande de démarrage incorrecte ou une dépendance oubliée dans l'image peuvent échapper aux tests Python.

### b) Vérification

Remplacer temporairement `maintai.api.main:app` par `maintai.main:app` dans le Dockerfile. Les tests Python peuvent réussir alors que le conteneur ne démarre pas. Résultats personnels : à compléter.

### c) Analyse

Le smoke test vérifie que l'image démarre réellement et répond aux requêtes. Le temps supplémentaire est justifié par la prévention des erreurs de déploiement.

## Exercice 6 — La requête la plus lente

### a) Prédiction

La latence maximale devrait dépasser la moyenne. La première prédiction peut être plus lente à cause des initialisations.

### b) Mesures

Après 100 prédictions, consulter `curl http://localhost:8000/stats`.

| Indicateur | Mesure personnelle |
|---|---|
| requests | À compléter |
| errors | À compléter |
| mean_latency_ms | À compléter |
| max_latency_ms | À compléter |

### c) Analyse

La moyenne peut masquer des pics. Le maximum révèle les ralentissements isolés. Le p95 indique une durée sous laquelle se situent environ 95 % des requêtes. Il nécessite un historique des mesures ou une méthode d'estimation.

## Exercice 7 — Préproduction, puis production

### a) Prédiction

La préproduction peut révéler des erreurs de configuration réseau, de permissions ou de ressources matérielles.

### b) Critères

| Vérification | Attendu | Mesure personnelle |
|---|---|---|
| /health | API disponible, version correcte | À compléter |
| Interface web | HTTP 200 | À compléter |
| Simulation de 50 relevés | Aucune erreur | À compléter |
| Drift | Aucune dérive | À compléter |

La décision GO dépend de la validation des quatre critères.

### c) Analyse

La préproduction permet de tester une nouvelle version sans arrêter la production. Une validation humaine avant publication en production correspond à la Continuous Delivery ; une mise en production automatique correspond au Continuous Deployment.

## Exercice 8 — Enquête sur un incident

### a) Hypothèses

Une usure mécanique peut entraîner une hausse progressive des vibrations. Un capteur défectueux peut produire une variation brutale isolée. Une surcharge peut entraîner une augmentation simultanée de la charge et de la température.

### b) Analyse

Les données du document de référence indiquent une augmentation des vibrations pendant la nuit, tandis que la charge et la température restent relativement stables. Vérifier avec `python -m maintai.drift --last 100`. Résultats personnels : à compléter.

### c) Diagnostic

Une dégradation mécanique paraît plausible, sans exclure totalement un problème de mesure.

**Note maintenance :** Une augmentation progressive des vibrations est signalée, sans évolution comparable des autres paramètres. Il est recommandé de contrôler les roulements, les fixations et l'équilibrage de la machine.
