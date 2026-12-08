# ADR 007 : Taille et chevauchement des morceaux pour l'indexation RAG

Date : 08/12/2026 · Auteurs : ARRAS Wissal

## Contexte

La recherche sémantique de MaintAI nécessite de découper la documentation technique en morceaux avant de calculer leurs embeddings. Il faut choisir une taille et un chevauchement qui garantissent une bonne pertinence des résultats (`hit@1` et `hit@3`), tout en réduisant le temps d'indexation et en conservant suffisamment de contexte.

## Options étudiées

1. **Morceaux courts (30 mots, chevauchement de 5 mots)** :
   - Avantages : passages précis et ciblés, adaptés à la recherche d'informations spécifiques.
   - Inconvénients : 98 morceaux générés, temps d'indexation de 3 secondes et risque de fragmentation du contexte. Résultats : `hit@1 = 0.67` et `hit@3 = 0.80`.

2. **Morceaux longs (150 mots, chevauchement de 30 mots)** :
   - Avantages : meilleur contexte, moins de morceaux (22), indexation plus rapide (1 seconde) et meilleur résultat en `hit@3 = 0.87`.
   - Inconvénients : risque de dilution sémantique lorsque plusieurs sujets sont regroupés dans un même morceau. Résultats : `hit@1 = 0.67` et `hit@3 = 0.87`.

## Décision

Retenir les morceaux de **150 mots avec un chevauchement de 30 mots** (`--taille 150 --chevauchement 30`).

Cette option offre le meilleur résultat en `hit@3`, conserve davantage de contexte et réduit le temps d'indexation. Elle répond donc mieux aux besoins de recherche documentaire de MaintAI.

## Conséquences

- **Ce que cela facilite :** Une indexation plus rapide, moins de vecteurs à calculer et une meilleure récupération des informations dans les trois premiers résultats.
- **Ce que cela rend plus difficile :** La recherche de détails très précis lorsque plusieurs informations différentes sont présentes dans un même morceau.
- **Ce qu'il faudra surveiller :** La qualité des résultats pour les questions très spécifiques et les coupures au milieu des phrases. Une amélioration possible serait d'utiliser un découpage basé sur les paragraphes et les titres Markdown.