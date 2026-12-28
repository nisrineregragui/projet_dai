# ADR 000 : Taille et chevauchement des morceaux pour l'indexation RAG

Date : 08/12/2026 · Auteurs : Assiya MARZAK

## Contexte

Pour la recherche sémantique dans la documentation technique de MaintAI (`corpus/`), les fichiers Markdown doivent être découpés en segments avant le calcul des embeddings via Ollama (`qwen3-embedding:0.6b`). Il faut fixer la taille des morceaux (`taille`) et le chevauchement (`chevauchement`) afin d'obtenir une bonne pertinence (`hit@1` et `hit@3`) tout en maintenant une indexation rapide et un contexte exploitable.

## Options étudiées

1. **Morceaux courts (30 mots, chevauchement 5 mots)** : génère 98 morceaux en 3 s ; atteint `hit@1 = 0,67` (10/15) et `hit@3 = 0,80` (12/15). Avantages : passages très ciblés sur une notion précise. Inconvénients : 3 fois plus lent à indexer, fragmente les procédures multi-étapes et coupe fréquemment les phrases en deux (3 questions ratées sur 15 au top 3).
2. **Morceaux longs (150 mots, chevauchement 30 mots)** : génère 22 morceaux en 1 s ; atteint `hit@1 = 0,67` (10/15) et `hit@3 = 0,87` (13/15). Avantages : indexation 3 fois plus rapide (1 s), score `hit@3` supérieur (+7 points) et conservation d'un contexte complet (titre, cause et actions) dans un même morceau. Inconvénients : légère dilution sémantique lorsque plusieurs sujets cohabitent dans un même bloc (ex. question sur les chiffons souillés ratée avec un score de 0,437 car coupée à la frontière d'un bloc).

## Décision

Retenir l'option **150 mots avec un chevauchement de 30 mots** (`--taille 150 --chevauchement 30`), car elle offre le meilleur rappel dans le top 3 (`hit@3 = 0,87` contre `0,80`), un `hit@1` identique (`0,67`), et réduit le temps de reconstruction de l'index à 1 s (22 vecteurs de dimension 1024).

## Conséquences

- **Ce que cela facilite :** Reconstruction quasi instantanée de l'index en local et en CI, et fourniture de paragraphes suffisamment complets pour répondre aux questions des techniciens sans perdre la fin d'une procédure.
- **Ce que cela rend plus difficile :** La recherche de détails très ponctuels enfouis dans un long manuel généraliste (`manuel_atelier.md`), où le score cosinus est dilué par les phrases voisines.
- **Ce qu'il faudra surveiller :** Les coupures arbitraires en milieu de phrase aux frontières des 150 mots (comme constaté sur `manuel_atelier.md`), qui pourront être améliorées ultérieurement par un découpage respectant les paragraphes ou titres Markdown (`\n\n` ou `##`).
