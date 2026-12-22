# Fiche du modèle : MaintAI, prédiction de panne

Version : 1.0.0 · Date : 22/12/2026 · Équipe : G2 — TAFRHY Adam

## Ce que fait le modèle

Le modèle reçoit quatre mesures de capteur d'une machine (température, vibration, charge et heures de fonctionnement) et renvoie une probabilité de panne ainsi qu'une alerte binaire lorsque cette probabilité atteint le seuil configuré. Il s'agit d'un **classifieur par régression logistique** précédé d'une standardisation des variables (`StandardScaler` + `LogisticRegression` dans un pipeline scikit-learn). Le modèle ne déclenche aucun arrêt automatique : il sert d'aide à la décision, et le chef d'équipe décide de l'intervention à mener.

## Données

- **Origine** : données **synthétiques** générées par `maintai/dataset.py` pour les besoins du projet.
- **Variables d'entrée** :
  - `temperature_c` : température en degrés Celsius (°C)
  - `vibration_mm_s` : vibration en millimètres par seconde (mm/s)
  - `load_pct` : charge de la machine en pourcentage (%)
  - `runtime_hours` : durée de fonctionnement cumulée en heures (h)
- **Cible et taux** : indicateur binaire de panne (`1` = panne, `0` = fonctionnement normal), avec un taux de panne de **13,6 %** sur le jeu de test (136 pannes sur 1 000 relevés).
- **Découpage** : découpage stratifié entraînement / test effectué par `maintai.data.split` (jeu de test de 1 000 relevés).

## Performances

Mesures sur le jeu de test (1 000 relevés, dont 136 pannes réelles), comparées à la baseline « jamais de panne » :

| Métrique   | Modèle MaintAI (seuil 0,15)              | Baseline « jamais de panne » |
| ---------- | ---------------------------------------- | ---------------------------- |
| Rappel     | **0,875** (119 / 136 pannes détectées)   | 0,000                        |
| Précision  | **0,500** (119 / 238 alertes justifiées) | 0,000                        |
| F1         | **0,636**                                | 0,000                        |
| Exactitude | **0,864** (864 / 1 000)                  | 0,864                        |

Métriques indépendantes du seuil : **AUC = 0,944** et **Average Precision (AP) = 0,76**.

## Seuil d'alerte

Seuil utilisé : 0,15

Le seuil a été choisi par minimisation du **coût métier** (voir `docs/adr/009-seuil-par-le-cout.md`), avec une panne ratée (FN) estimée à **10 000 DH** et une fausse alerte (FP) à **1 500 DH**. Le seuil théorique optimal pour des probabilités bien calibrées est de `0,130` ; sur la grille mesurée de `0,05` à `0,95`, le seuil **`0,15`** est le moins cher avec un coût total de **348 500 DH** pour 1 000 relevés (17 pannes ratées = 170 000 DH et 119 fausses alertes = 178 500 DH), contre **433 000 DH** au seuil `0,30` et **459 500 DH** au seuil du meilleur F1 (`0,35`).

## Ce qui compte pour le modèle

L'ordre d'importance globale des variables est identique selon les deux méthodes :

1. **`vibration_mm_s`** : coefficient `2,164` / baisse d'AP par permutation `0,519`
2. **`temperature_c`** : coefficient `1,370` / baisse d'AP par permutation `0,171`
3. **`load_pct`** : coefficient `1,248` / baisse d'AP par permutation `0,162`
4. **`runtime_hours`** : coefficient `0,718` / baisse d'AP par permutation `0,055`

La route `POST /v1/explain` fournit une **explication locale exacte** (valeurs SHAP exactes sur l'échelle du logit) : la valeur de base (`-3,728` pour un relevé moyen) plus la contribution de chaque capteur (`coefficient × valeur standardisée`) donne exactement le logit, dont la sigmoïde reproduit la probabilité retournée par `/v1/predict`.

## Limites

- **Données synthétiques** : le modèle a été entraîné sur des données simulées (`maintai/dataset.py`) ; ses performances et son calibrage doivent être réévalués sur de vraies données terrain avant une mise en production industrielle.
- **Variables absentes** : le modèle ignore l'historique d'entretien, le modèle exact de la machine, l'âge des pièces détachées ou les conditions ambiantes de l'atelier (humidité, poussière).
- **Valeurs hors plage d'entraînement** : une régression logistique extrapole de manière linéaire sur le logit ; des relevés extrêmes ou issus d'un capteur défectueux peuvent produire des probabilités excessives.
- **Corrélation vs causalité** : les explications de `/v1/explain` décrivent le fonctionnement mathématique du modèle, pas la cause physique exacte d'une panne.

## Usage prévu

- **À quoi il sert** : prioriser les contrôles de maintenance préventive dans l'atelier, repérer les machines à risque à partir de relevés capteurs standards et fournir au chef d'équipe une explication chiffrée de chaque alerte.
- **À quoi il ne doit pas servir** : piloter un arrêt d'urgence automatisé sans validation humaine, remplacer l'expertise d'un technicien de maintenance, ou être appliqué directement à des équipements hors du périmètre des capteurs modélisés sans réentraînement.
