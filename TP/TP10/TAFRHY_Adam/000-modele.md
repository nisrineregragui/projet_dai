# ADR 009 : choix du seuil d'alerte par le coût métier

Date : 22/12/2026 · Auteurs : TAFRHY Adam

## Contexte

L'atelier subit trop de pannes imprévues et souhaite un seuil d'alerte qui reflète l'impact financier réel des erreurs du modèle. Une panne ratée (faux négatif) coûte **10 000 DH**, soit près de 7 fois plus qu'une fausse alerte (faux positif) à **1 500 DH**, ce qui rend l'exactitude et le score F1 inadaptés pour choisir le seuil.

## Options étudiées

Mesures sur le jeu de test (1 000 relevés, dont 136 pannes réelles) avec la matrice de confusion et la fonction de coût `FN × 10 000 + FP × 1 500` :

1. **Seuil `0,30` (ancien choix par défaut)** :
   - Avantages : nombre d'alertes modéré (164 alertes au total, dont 62 fausses alertes) et précision correcte (`0,622`).
   - Inconvénients : laisse passer 34 pannes (rappel de `0,750`), pour un coût total de **433 000 DH** par 1 000 relevés.
2. **Seuil `0,35` (meilleur F1 : `0,683`)** :
   - Avantages : bon équilibre statistique entre rappel (`0,721`) et précision (`0,649`), avec seulement 53 fausses alertes.
   - Inconvénients : le F1 pénalise de manière identique les faux positifs et les faux négatifs ; ce seuil laisse passer 38 pannes et coûte **459 500 DH** par 1 000 relevés.
3. **Seuil `0,15` (coût minimal mesuré, proche du seuil théorique `0,130`)** :
   - Avantages : détecte **87,5 %** des pannes (119 sur 136, seulement 17 pannes ratées) et minimise le coût total à **348 500 DH** (soit **84 500 DH** économisés par rapport à `0,30` et **111 000 DH** par rapport au meilleur F1).
   - Inconvénients : génère davantage d'alertes pour l'atelier (238 alertes au total, dont 119 fausses alertes, précision de `0,500`).

## Décision

Retenir le seuil **`0,15`** (configuré par défaut via `MAINTAI_THRESHOLD = 0.15` dans `maintai/config.py`), car c'est l'option la moins coûteuse pour l'atelier (**348 500 DH** pour 1 000 relevés) et la plus cohérente avec la contrainte métier d'une panne ratée à 10 000 DH face à une fausse alerte à 1 500 DH.

## Conséquences

- **Ce que cela facilite** : réduction de moitié du nombre de pannes imprévues par rapport au seuil `0,30` (17 pannes ratées contre 34) et baisse directe du coût total d'exploitation.
- **Ce que cela rend plus difficile** : l'équipe de maintenance doit absorber **238 alertes pour 1 000 relevés** (dont la moitié sont des contrôles préventifs sans panne avérée). Les explications locales de `POST /v1/explain` deviennent essentielles pour prioriser les interventions.
- **Ce qu'il faudra surveiller** : la stabilité de la calibration du modèle et l'évolution réelle des coûts de panne et d'inspection ; si ces coûts changent ou si le modèle est réentraîné sur de vraies données terrain, il faudra recalculer le seuil via `python -m maintai.evaluation`.
