# ADR 007 : taille des morceaux pour la recherche par le sens

Date : 08/12/2026 · Auteurs : Bouthaina Bouargane

## Contexte
La recherche rend les 3 morceaux de `corpus/` les plus proches de la question, et en séance 11 le LLM (qwen2.5:1.5b) lira ces 3 morceaux pour répondre au technicien. Il faut donc des morceaux qui contiennent la réponse sans donner trop de texte à lire à un petit modèle.

## Options étudiées
Mesures sur les 15 questions de `rag_eval/questions.jsonl` (embedding qwen3-embedding:0.6b). Les morceaux de 30 mots (chevauchement 10) ont été écartés : 118 morceaux, hit@1 = 0.53, hit@3 = 0.73, la réponse est trop souvent coupée.

1. 60 mots, chevauchement 15 (55 morceaux) : hit@3 = 0.87, le meilleur, à égalité ; environ 180 mots à lire pour 3 morceaux, chacun centré sur une idée. Inconvénient : hit@1 = 0.53 seulement, le bon passage n'est pas toujours le premier.

2. 150 mots, chevauchement 30 (22 morceaux) : hit@1 = 0.67, le meilleur, et hit@3 = 0.87 ; la plupart des documents tiennent dans un seul morceau. Inconvénients : environ 450 mots à lire pour 3 morceaux, et dans les longs documents un morceau mélange plusieurs sujets (« Où faut-il jeter les chiffons pleins d'huile ? » est ratée à 150 mots, trouvée à 60).

## Décision
Option 1 : 60 mots, chevauchement 15 (le réglage par défaut). En séance 11, le LLM lit les 3 premiers morceaux : c'est le hit@3 qui compte, et il est le même qu'à 150 mots (0.87), avec 2,5 fois moins de texte à lire pour un petit modèle.

## Conséquences
Le LLM reçoit des passages courts et ciblés : réponses plus rapides et moins de risque de mélanger deux sujets. En revanche, le bon passage n'est premier que pour 8 questions sur 15 : le LLM devra lire les 3 morceaux, pas seulement le premier. À surveiller : les 2 questions ratées même en hit@3 (moteur de la presse brûlant, vidange de la presse hydraulique), et refaire la mesure si le corpus grandit ou si l'on change de modèle d'embedding, en reconstruisant l'index.