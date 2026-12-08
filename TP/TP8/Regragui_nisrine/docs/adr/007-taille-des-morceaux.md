# ADR 007 : Choix de la taille des morceaux du RAG

Date : 08/12/2026 · Auteurs : Nisrine Regragui

## Contexte

Le système RAG de MaintAI doit découper les documents techniques
en morceaux afin de faciliter la recherche sémantique.
La taille des morceaux influence la pertinence des résultats,
la conservation du contexte et la quantité de texte transmise au LLM.

## Options étudiées

Les expérimentations ont été réalisées avec le modèle
d'embedding `bge-m3:latest` sur un ensemble de 15 questions.

| Taille | Chevauchement | Morceaux | Indexation | Hit@1 | Hit@3 |
|---|---|---|---|---|---|
| 30 mots | 10 mots | 118 | 56 s | 73,33 % | 93,33 % |
| 60 mots | 15 mots | 55 | 44 s | 86,67 % | 100 % |
| 150 mots | 30 mots | 22 | 47 s | 80 % | 100 % |

1. **30 mots, chevauchement de 10 mots :**
   morceaux courts, mais risque de fragmentation des informations.
   Cette configuration produit davantage de vecteurs et obtient
   les résultats les plus faibles.

2. **60 mots, chevauchement de 15 mots :**
   bon équilibre entre précision et conservation du contexte.
   Cette configuration obtient le meilleur hit@1 et un hit@3 de 100 %.

3. **150 mots, chevauchement de 30 mots :**
   contexte plus riche et nombre de vecteurs réduit,
   mais augmentation du volume de texte transmis au LLM
   et risque de dilution des informations pertinentes.

## Décision

Nous retenons des morceaux de 60 mots avec un chevauchement
de 15 mots.

Cette configuration offre le meilleur hit@1 (86,67 %)
et un hit@3 de 100 %. Elle présente également le temps
d'indexation mesuré le plus faible, soit 44 secondes.

Elle constitue donc le meilleur compromis parmi
les configurations étudiées.

## Conséquences

- Toutes les réponses attendues sont retrouvées parmi
  les trois premiers morceaux sur notre jeu de test.
- Le contexte récupéré est limité à 180 mots pour k = 3,
  contre 450 mots avec des morceaux de 150 mots.
- La quantité maximale de texte récupéré est réduite de 60 %,
  ce qui peut réduire le coût et le temps de génération du LLM.
- Deux questions restent mal classées en première position.
- Les temps d'indexation n'ont été mesurés qu'une seule fois
  par configuration.
- Il faudra surveiller les performances du RAG lorsque
  le corpus documentaire évoluera et réévaluer la taille
  des morceaux si nécessaire.