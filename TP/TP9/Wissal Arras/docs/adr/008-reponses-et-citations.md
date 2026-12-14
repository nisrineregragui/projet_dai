# ADR 008 : Réponses et citations

Date : 14/12/2026 · Auteurs : ARRAS WISSAL

## Contexte

MaintAI doit répondre aux questions des techniciens
à partir des documents de maintenance, en citant
ses sources et en limitant les réponses incorrectes.

## Options étudiées

1. Utiliser le LLM sans seuil de similarité :
   cette solution permet de répondre à davantage
   de questions, mais augmente le risque de réponses
   hors sujet.

2. Utiliser un RAG avec un seuil de similarité
   et une vérification des sources :
   cette solution permet de sélectionner les passages
   pertinents et de limiter les citations inventées.

## Décision

Nous avons retenu la deuxième option avec les
paramètres suivants :

- k = 3 morceaux.
- SCORE_MIN = 0.35.
- Taille des morceaux : 150 mots.
- Chevauchement : 30 mots.
- Réponse structurée au format JSON.
- Champ sources obligatoire.
- Suppression des sources inventées et des doublons.

### Mesures de similarité

| Question hors corpus (rôle technicien) | Cosinus maximal | LLM appelé |
|---|---:|---|
| Couple de serrage des boulons | 0.617 | Oui |
| Prix du roulement 6205 | 0.393 | Oui |
| Capitale du Maroc | 0.200 | Non |
| Durée de vie de la batterie | 0.488 | Oui |
| Directeur de l'usine | 0.342 | Non |

Le seuil de 0.35 permet d'écarter directement
deux questions sur cinq.

Cependant, certaines questions hors corpus obtiennent
un score élevé. Par exemple, la question sur le couple
de serrage obtient un score de 0.617, alors que le
document ne contient pas la valeur demandée.

Nous conservons donc le seuil de 0.35 proposé dans
le TP, sans considérer le score comme une garantie
de la présence de la réponse.

### Évaluation des réponses

Sur les cinq questions évaluées manuellement :

- 2 réponses globalement acceptables, dont un refus attendu.
- 1 réponse partiellement correcte.
- 1 réponse fausse mais citée.
- 1 abandon injustifié.

Le temps moyen des quatre mesures disponibles
est de 14,59 secondes.

Lorsque aucun morceau n'atteint le seuil de similarité,
le LLM n'est pas appelé.

L'assistant retourne :

« Je ne trouve pas la réponse dans les documents. »

Cette réponse est également utilisée lorsque le JSON
est invalide ou qu'aucune source vérifiable ne reste.

## Conséquences

Cette décision permet de limiter les réponses hors
sujet et de donner au technicien les sources utilisées.

Cependant, une citation valide ne garantit pas que
la réponse soit correcte ou fidèle au document.

Un seuil trop élevé pourrait éliminer des passages
utiles, tandis qu'un seuil trop faible pourrait
transmettre des passages non pertinents.

Il faudra surveiller la qualité des réponses,
les scores de similarité et le temps de réponse.

Les documents réservés restent filtrés selon le
rôle de l'utilisateur.

Les 102 tests automatisés sont validés localement.