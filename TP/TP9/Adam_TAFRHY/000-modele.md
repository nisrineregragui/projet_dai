# ADR 008 : réponses et citations de l'assistant RAG

Date : 15/12/2026 · Auteurs : TAFRHY Adam

## Contexte

L'assistant de MaintAI génère ses réponses en local avec un petit modèle (`qwen2.5:1.5b` via Ollama) à partir de morceaux de 150 mots issus des 17 documents de maintenance (index de 23 morceaux calculé avec `bge-m3`)[cite: 2]. Sans garde-fous, ce modèle invente des réponses sur les questions hors corpus ou omet de citer ses sources.

## Options étudiées

Mesures sur les questions de `rag_eval/questions.jsonl` et `rag_eval/hors_corpus.jsonl`, modèle `qwen2.5:1.5b` et embeddings `bge-m3`.

1. **Schéma JSON libre avec `sources: list[str] = []` par défaut** :
   - Avantages : tolérant si le modèle ne trouve pas de source.
   - Inconvénients : `sources` est absent de `"required"` dans le schéma JSON ; `qwen2.5:1.5b` s'arrête après `"reponse"` et renvoie systématiquement `sources = []`.
2. **Schéma JSON strict (`sources` obligatoire) + filtrage par seuil `SCORE_MIN` et vérification des noms de fichiers** :
   - Avantages : impose au modèle de remplir `sources` et élimine toute citation inventée ; les questions hors domaine sous `SCORE_MIN` sont rejetées en `0.0 s` sans appeler le LLM.
   - Inconvénients : quelques faux négatifs (abandons prudents) lorsque la formulation de la question s'éloigne du texte exact des fiches.

## Décision

Retenir **k = 3 morceaux**, un seuil **`SCORE_MIN = 0.35`**, un **format de citation structuré (`sources: list[str]` obligatoire dans le schéma Pydantic `Reponse`)** vérifié contre les fichiers transmis au LLM, et le repli déterministe **`"Je ne trouve pas la réponse dans les documents."` (`sources = []`)** dès qu'aucun morceau n'atteint `SCORE_MIN`, que le JSON est invalide ou qu'aucune source valide n'est citée. Ce choix garantit l'absence de sources inventées et une latence nulle sur les questions manifestement hors corpus[cite: 3].

## Conséquences

- **Ce que cela facilite** : chaque réponse affichée aux techniciens est traçable vers un document réel du corpus ; les questions hors sujet (ex. capitale du Maroc) sont filtrées en `0.0 s` sans solliciter le LLM ; les documents réservés aux administrateurs sont écartés avant la recherche[cite: 3].
- **Ce que cela rend plus difficile** : un abandon prudent survient parfois sur des questions valides dont le vocabulaire diffère des notices (ex. chiffons pleins d'huile)[cite: 3].
- **Ce qu'il faudra surveiller** : la vérification des citations contrôle l'existence du nom de fichier mais pas la fidélité sémantique de la phrase générée (risque d'amalgame sur des questions proches du corpus, comme la durée de recharge vs durée de vie d'une batterie)[cite: 3].
