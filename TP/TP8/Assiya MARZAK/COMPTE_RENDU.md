# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :** G2 · **Membres :** Assiya MARZAK · **Date :** 8/12/2026 **Heure** : 17h45

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP8.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```
(base) assiya@MacBook-Pro-2 ~ % ollama list
NAME                    ID              SIZE      MODIFIED
qwen2.5:7b              845dbda0ea48    4.7 GB    5 weeks ago
qwen2.5-coder:latest    dae161e27b0e    4.7 GB    3 months ago
qwen2.5-coder:7b        dae161e27b0e    4.7 GB    4 months ago
qwen3.5:cloud           a7bf6f7891c3    -         8 months ago
```

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
======================================= 16 failed, 57 passed, 4 warnings in 32.50s ========================================
```

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

Sans : 2/5 · Avec : 5/5

Votre classe `Incident` et votre fonction `extraire_incident` :

```python
class Incident(BaseModel):
    """Le formulaire que le LLM doit remplir."""

    machine: str
    # TODO sprint 1 : trois champs, avec leurs règles (voir le polycopié)
    #   symptome      : une seule des valeurs surchauffe, vibration, bruit, fuite, arret, autre (Literal)
    #   urgence       : un entier de 1 à 3 (Field)
    #   temperature_c : un nombre entre -20 et 150, ou absent (None par défaut)

    machine: str
    symptome: Literal["surchauffe", "vibration", "bruit", "fuite", "arret", "autre"]
    urgence: int = Field(ge=1, le=3)
    temperature_c: float | None = Field(default=None, ge=-20, le=150)


def extraire_incident(message: str, llm: LLM) -> Incident:
    """Demande au LLM de remplir le formulaire ; vérifie ; renvoie l'erreur une fois ; abandonne."""
    consigne = (
        "Extrais l'incident de ce message de technicien. Réponds uniquement en JSON "
        f"avec les champs machine, symptome, urgence (1 à 3), temperature_c.\n\n{message}"
    )
    # TODO sprint 1 : au plus deux essais.
    #   1. envoyer la consigne au LLM : brut = llm(consigne)
    #   2. lire ET vérifier la réponse : Incident.model_validate_json(brut) ; si elle passe, la rendre
    #   3. si Pydantic lève ValidationError : ajouter l'erreur à la consigne, et recommencer une fois
    #   après deux échecs : raise ValueError("Le LLM n'a pas produit de JSON valide")
    consigne = (
        "Extrais l'incident de ce message de technicien. Réponds uniquement en JSON "
        f"avec les champs machine, symptome, urgence (1 à 3), temperature_c.\n\n{message}"
    )
    for _ in range(2):
        brut = llm(consigne)
        try:
            return Incident.model_validate_json(brut)
        except ValidationError as exc:
            consigne += f"\n\nTa réponse précédente est invalide :\n{exc}\nCorrige le JSON."
    raise ValueError("Le LLM n'a pas produit de JSON valide")
```

Sortie de `python -m maintai.llm "..."` pour deux messages, et le temps de réponse :

```
(venv) assiya@MacBook-Pro-2 maintai-starter-tp8 % time python -m maintai.llm "la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin"
{"machine": "presse 3", "symptome": "vibration", "urgence": 2, "temperature_c": 85.0}
python -m maintai.llm   0,16s user 0,05s system 4% cpu 4,782 total

(venv) assiya@MacBook-Pro-2 maintai-starter-tp8 % time python -m maintai.llm "fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine"
{"machine": "T1", "symptome": "fuite", "urgence": 3, "temperature_c": null}
python -m maintai.llm   0,18s user 0,06s system 13% cpu 1,760 total
```

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

- **Message :** `"la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin"`
- **Réponse :** `{"machine": "presse 3", "symptome": "vibration", "urgence": 2, "temperature_c": 85.0}`
- **Ce qui est faux :** Le JSON respecte toutes les règles de types et de bornes de Pydantic (il est donc techniquement _valide_), mais il est incomplet et sous-évalué sur le plan métier :
  1. Le technicien signale **deux anomalies simultanées** (`surchauffe` à 85 °C et forte `vibration`), mais le modèle ne retient que `"vibration"` en occultant la surchauffe pourtant chiffrée.
  2. L'urgence est évaluée à `2` (moyenne) alors qu'une presse à 85 °C qui vibre fortement depuis le matin présente un risque de casse imminent nécessitant une urgence critique (`3`). Pydantic vérifie la **structure**, pas la **pertinence métier**.

## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

- **Meilleur `hit@1` :** Les morceaux de **30 mots**. Un segment court concentre son vecteur d'embedding sur une seule notion précise sans bruit contextuel autour, ce qui permet de faire remonter le passage exact en première position.
- **Meilleur `hit@3` :** Les morceaux de **150 mots**. Des segments plus longs conservent davantage de contexte complet (titre, cause, procédure) et évitent de couper une information en deux, ce qui augmente la probabilité que la bonne réponse figure dans le top 3 (même si son vecteur plus dilué la classe parfois en 2e ou 3e position).

Vos fonctions `decouper` et `chercher` :

```python

def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Des morceaux de `taille` mots ; deux morceaux voisins partagent `chevauchement` mots."""
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    # TODO sprint 2 : couper texte.split() en morceaux de `taille` mots, qui avancent de
    #   (taille - chevauchement) mots ; aucun mot ne doit être perdu ; un texte court donne un seul morceau

    mots = texte.split()
    if not mots:
        return []
    pas = taille - chevauchement
    morceaux: list[str] = []
    for i in range(0, len(mots), pas):
        morceaux.append(" ".join(mots[i : i + taille]))
        if i + taille >= len(mots):
            break
    return morceaux

def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Les k morceaux les plus proches de la question, du plus proche au moins proche."""
    # TODO sprint 2 :
    #   1. le vecteur de la question, ramené à la longueur 1 (embed, puis normaliser)
    #   2. un cosinus par morceau, en une seule opération (index.vecteurs @ ...)
    #   3. les indices des k plus grands scores, du plus grand au plus petit (np.argsort)
    #   4. pour chacun : la source et le texte du morceau, et son score arrondi à 3 chiffres
    q_vec = normaliser(embed([question]))[0]
    scores = index.vecteurs @ q_vec
    top_k = np.argsort(scores)[::-1][:k]
    return [
        {
            "source": index.morceaux[i]["source"],
            "texte": index.morceaux[i]["texte"],
            "score": round(float(scores[i]), 3),
        }
        for i in top_k
    ]
```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour vos deux tailles :

```
(venv) assiya@MacBook-Pro-2 maintai-starter-tp8 % python -m maintai.rag.index --taille 30 --chevauchement 5
python -m maintai.rag.evaluate
python -m maintai.rag.evaluate -k 1

python -m maintai.rag.index --taille 150 --chevauchement 30
python -m maintai.rag.evaluate
python -m maintai.rag.evaluate -k 1
98 morceaux de 30 mots (chevauchement 5), vecteurs de 1024 nombres, 3 s -> /Users/assiya/Documents/DAI/Session_10/maintai-starter-tp8/index
hit@3 = 0.80 (12/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
hit@1 = 0.67 (10/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Quelles sont les étapes pour mettre une machine en sécurité avant de la réparer ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?
22 morceaux de 150 mots (chevauchement 30), vecteurs de 1024 nombres, 1 s -> /Users/assiya/Documents/DAI/Session_10/maintai-starter-tp8/index
hit@3 = 0.87 (13/15 questions)
  ratée : Où faut-il jeter les chiffons pleins d'huile ?
  ratée : Quand a-t-on changé la courroie du compresseur C1 ?
hit@1 = 0.67 (10/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Le compresseur fait un bruit de métal quand il démarre, d'où ça vient ?
  ratée : Que se passe-t-il si la pompe tourne sans eau ?
  ratée : Où faut-il jeter les chiffons pleins d'huile ?
  ratée : Quand a-t-on changé la courroie du compresseur C1 ?
(venv) assiya@MacBook-Pro-2 maintai-starter-tp8 %
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1        | hit@3        |
| --------------------- | -------- | -------------------- | ------------ | ------------ |
| 30 mots, chev. 5      | 98       | 3                    | 0.67 (10/15) | 0.80 (12/15) |
| 150 mots, chev. 30    | 22       | 1                    | 0.67 (10/15) | 0.87 (13/15) |

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

- **Question ratée (index 150 mots) :** `"Où faut-il jeter les chiffons pleins d'huile ?"`
- **Morceau rendu en top 1 à la place :**

## 4. Décision : l'ADR 007 « taille des morceaux »

Copiez `docs/adr/000-modele.md` en `docs/adr/007-taille-des-morceaux.md` et remplissez-le avec **vos** mesures.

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

## 5. Questions de compréhension

1. **Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI de GitHub sinon ?**
   C'est le principe d'**injection de dépendance** : en passant une fonction `llm: LLM` en paramètre, les tests unitaires (`pytest`) peuvent injecter une fonction factice déterministe (_mock/stub_) renvoyant des réponses contrôlées sans dépendre d'un serveur externe. Sinon, la CI sur GitHub Actions échouerait systématiquement par erreur de connexion (`httpx.ConnectError`), car aucun serveur Ollama ni modèle de plusieurs gigaoctets n'est installé ni démarré sur les runners GitHub.

2. **Votre test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` passe. Prouve-t-il que le vrai modèle corrige ses erreurs ?**
   **Non.** Ce test prouve uniquement que notre **code Python** implémente correctement la boucle de rattrapage (intercepter `ValidationError`, concaténer le message d'erreur à la consigne et rappeler la fonction `llm` une seconde fois). Il ne prouve pas que le vrai modèle (`qwen2.5:7b`) comprendra l'erreur et parviendra à produire un JSON valide en conditions réelles.

3. **Pourquoi faut-il le même modèle d'embedding pour l'index et pour les questions ?**
   Chaque modèle d'embedding projette le texte dans son propre **espace vectoriel** (dimensions, axes sémantiques et métriques spécifiques). Calculer un produit scalaire (similarité cosinus) entre le vecteur d'un document produit par un modèle A et le vecteur d'une question produit par un modèle B n'a aucun sens géométrique (les coordonnées ne représentent pas les mêmes concepts), ce qui rendrait les scores et le classement aléatoires.

4. **Un score de 0,40 entre une question et un morceau : est-ce une bonne correspondance ?**
   **Probablement faible, mais impossible à juger dans l'absolu sans étalonnage.** La plage des scores de similarité cosinus dépend fortement du modèle d'embedding utilisé (certains modèles compressent les textes proches entre `0,6` et `0,9`, d'autres entre `0,1` et `0,6`). D'ailleurs, dans nos propres tests avec `qwen3-embedding:0.6b`, un score de `0,437` correspondait à un morceau hors-sujet coupé au milieu d'une phrase. Il faut donc toujours comparer ce score à la distribution empirique du modèle utilisé et à l'écart avec les autres morceaux classés.

## 6. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?) :
https://github.com/assia-marzak/projet_dai

## 7. Ce qui reste flou

Tout est clair.
