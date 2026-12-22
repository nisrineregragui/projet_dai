
# Fiche du modèle : MaintAI, prédiction de panne

Version : 1.0.0 · Date : 22/12/2026 · Équipe : à renseigner

## Ce que fait le modèle

MaintAI utilise une régression logistique avec standardisation
des variables pour estimer la probabilité de panne d'une machine.

Il reçoit quatre mesures de capteurs et déclenche une alerte
lorsque la probabilité atteint le seuil choisi. Le technicien
reste responsable de la décision d'intervention.

## Données

Les données sont synthétiques et contiennent 5 000 relevés.

Les quatre variables utilisées sont :

- temperature_c : température en degrés Celsius.
- vibration_mm_s : vibration en mm/s.
- load_pct : charge de la machine en pourcentage.
- runtime_hours : nombre d'heures de fonctionnement.

La cible failure indique la présence ou l'absence d'une panne.
Le jeu de test contient 13,6 % de pannes.

Le découpage stratifié contient 4 000 relevés pour
l'entraînement et 1 000 pour le test.

## Performances

Résultats sur le jeu de test :

| Métrique | Modèle | Baseline sans alerte |
|---|---:|---:|
| Exactitude | 0,864 | 0,864 |
| Rappel | 0,875 | 0,000 |
| Précision | 0,500 | 0,000 |
| F1 | 0,636 | 0,000 |

Le modèle détecte 119 pannes sur 136, contrairement
à la baseline qui ne détecte aucune panne.

## Seuil d'alerte

Seuil utilisé : 0,15

Une panne ratée coûte 10 000 DH et une fausse alerte
coûte 1 500 DH.

Le seuil de 0,15 minimise le coût mesuré avec
348 500 DH pour 1 000 relevés, contre 433 000 DH
avec le seuil initial de 0,30.

## Ce qui compte pour le modèle

Les coefficients et les importances par permutation
donnent le même classement :

1. vibration_mm_s
2. temperature_c
3. load_pct
4. runtime_hours

La route /v1/explain permet de connaître la contribution
de chaque variable à une prédiction individuelle.

## Limites

- Les données sont synthétiques et ne représentent pas
  toutes les situations industrielles réelles.
- Le modèle utilise seulement quatre variables.
- Les valeurs hors des plages d'entraînement peuvent
  produire des prédictions peu fiables.
- Les performances doivent être confirmées sur de
  nouvelles données indépendantes.

## Usage prévu

Le modèle sert à aider les techniciens à détecter
les risques de panne et à organiser la maintenance.

Il ne doit pas remplacer une inspection technique
ou prendre seul une décision critique.
