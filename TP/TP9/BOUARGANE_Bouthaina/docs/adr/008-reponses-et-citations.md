# ADR 008 : réponses et citations de l'assistant

Date : 15/12/2026 · Auteurs : Bouthaina Bouargane

## Contexte
L'assistant de MaintAI répond aux techniciens à partir des documents de l'atelier et doit citer ses sources. Il faut choisir combien de morceaux donner au LLM (k), le score minimum (`SCORE_MIN`), le format des citations et la réponse quand rien n'est trouvé.

Mesures avec `qwen2.5:1.5b`, `qwen3-embedding:0.6b` et des morceaux de 150 mots :

| Question hors corpus | Meilleur cosinus | Passe le seuil de 0,35 ? |
|---|---|---|
| Couple de serrage de la presse 3 | 0,615 | Oui |
| Durée de vie d'une batterie de chariot | 0,494 | Oui |
| Prix d'un roulement 6205 (technicien) | 0,395 | Oui |
| Directeur de l'usine | 0,344 | Non |
| Capitale du Maroc | 0,199 | Non |

Sur mes 5 réponses jugées à la main : 1 juste, 1 juste en partie, 2 fausses mais citées, 1 « Je ne trouve pas » justifié.

## Options étudiées
1. k = 3 et `SCORE_MIN` = 0,35 : le bon passage est trouvé pour 13 questions sur 15 (mesuré au TP8). Mais 3 questions hors corpus sur 5 passent le seuil et arrivent au LLM.
2. k = 1 et `SCORE_MIN` = 0,45 : la consigne est plus courte et le prix du roulement est aussi écarté. Mais le bon passage est trouvé pour 10 questions sur 15 seulement (mesuré au TP8), et la question sur les chiffons (0,438), dont la réponse est dans le corpus, serait refusée.

## Décision
Je garde l'option 1 : k = 3 et `SCORE_MIN` = 0,35. La raison principale est de ne pas refuser une question dont la réponse est dans les documents.

Format des citations : le champ `sources` est obligatoire et contient le nom des documents utilisés. Le code retire les doublons et les documents qui n'ont pas été donnés au LLM.

Quand rien de pertinent n'est trouvé, l'assistant répond exactement : « Je ne trouve pas la réponse dans les documents. » Si aucun morceau n'atteint 0,35, le LLM n'est pas appelé. Si aucune source n'est vérifiable, la réponse du LLM n'est pas rendue.

## Conséquences
- Plus facile : le technicien sait quel document ouvrir pour vérifier la réponse.
- Plus difficile : le seuil ne sépare pas les deux types de questions. Une question hors corpus atteint 0,615, alors qu'une question du corpus est à 0,438.
- À surveiller : une source citée ne prouve pas que la réponse est vraie. La réponse sur la batterie cite `notice_convoyeur.md`, alors que l'information vient de `manuel_atelier.md`.
- Ces mesures portent sur peu de questions : il faudra les refaire avec un jeu plus grand.