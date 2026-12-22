
# ADR 009 : Le seuil par le coût

Date : 22/12/2026 · Auteurs : à renseigner

## Contexte

Une panne non détectée coûte 10 000 DH, tandis qu'une
fausse alerte coûte 1 500 DH. Le seuil doit donc tenir
compte du coût des erreurs et pas uniquement du F1.

## Options étudiées

1. Seuil 0,30 : coût de 433 000 DH et rappel de 0,750.
2. Seuil 0,35 : meilleur F1 de 0,683, mais coût
   de 459 500 DH.
3. Seuil 0,15 : coût minimal mesuré de 348 500 DH
   et rappel de 0,875.

## Décision

Nous retenons le seuil de 0,15, car il minimise
le coût mesuré sur les 1 000 relevés de test.

Le seuil théorique est de 0,130.

## Conséquences

- Le coût diminue de 84 500 DH, soit environ 19,5 %.
- Le nombre de pannes ratées passe de 34 à 17.
- Le nombre d'alertes passe de 164 à 238.
- Le nombre de fausses alertes passe de 62 à 119.
- Le rappel minimal attendu est de 0,85.
- La précision minimale attendue est de 0,45.

Les techniciens devront traiter davantage d'alertes,
mais moins de pannes passeront inaperçues. Il faudra
surveiller les performances sur de nouvelles données.
