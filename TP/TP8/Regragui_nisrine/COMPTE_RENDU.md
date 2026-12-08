# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :** G2 · **Membres :** Nisrine Regragui · **Date :** 08/12/2026
17:26
---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```
NAME                ID              SIZE      MODIFIED
qwen2.5:3b          357c53fb659c    1.9 GB    8 days ago
bge-m3:latest       790764642607    1.2 GB    5 weeks ago
```

Dernière ligne attendue de `python -m pytest` avant d'écrire le moindre code :

```
16 failed, 57 passed, 4 warnings
```

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

Sans : 2/5 · Avec : 5/5

Votre classe `Incident` et votre fonction `extraire_incident` :

```python
class Incident(BaseModel):
    machine: str

    symptome: Literal[
        "surchauffe",
        "vibration",
        "bruit",
        "fuite",
        "arret",
        "autre"
    ]

    urgence: int = Field(ge=1, le=3)

    temperature_c: float | None = Field(
        default=None, ge=-20, le=150
    )


def extraire_incident(message: str, llm: LLM) -> Incident:
    consigne = (
        "Extrais l'incident de ce message de technicien. "
        "Réponds uniquement en JSON "
        "avec les champs machine, symptome, urgence (1 à 3), "
        f"temperature_c.\n\n{message}"
    )

    for tentative in range(2):
        brut = llm(consigne)

        try:
            return Incident.model_validate_json(brut)

        except ValidationError as err:
            if tentative == 0:
                consigne += (
                    f"\nRéponse invalide : {err.errors()[0]['msg']}"
                )

    raise ValueError("Le LLM n'a pas produit de JSON valide")
```

Sortie de `python -m maintai.llm "..."` pour deux messages, et le temps de réponse :

```
> python -m maintai.llm "la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin"

{
    "machine": "la presse",
    "symptome": "fuite",
    "urgence": 2,
    "temperature_c": 85.0
}

Temps de réponse : 13.2009431 secondes
```

```
> python -m maintai.llm "Compresseur C2 : bruit métallique au démarrage, rien d'urgent"

{
    "machine": "Compresseur C2",
    "symptome": "bruit",
    "urgence": 1,
    "temperature_c": null
}

Temps de réponse : 9.2288604 secondes
```

Sur les cinq messages testés avec validation du schéma,
les cinq réponses sont structurellement valides.

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

Message :

> La presse 3 chauffe, 85 °C, et vibre fort depuis ce matin.

Réponse :

```json
{
  "machine": "la presse",
  "symptome": "fuite",
  "urgence": 2,
  "temperature_c": 85.0
}
```

La réponse est valide selon Pydantic, car tous les champs
respectent les contraintes du schéma.

Cependant, le symptôme « fuite » est incorrect, car le
technicien mentionne une surchauffe et une vibration,
mais aucune fuite.

Le modèle a également oublié le numéro 3 de la presse.

Cela montre que Pydantic garantit la validité structurelle
de la réponse, mais pas son exactitude sémantique.

## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

Nous prévoyons que les morceaux de 30 mots auront un meilleur
hit@1, car ils contiennent des informations plus précises
et ciblées.

Les morceaux de 150 mots devraient avoir un meilleur hit@3,
car ils conservent davantage de contexte et réduisent
le risque de séparer des informations liées.

Vos fonctions `decouper` et `chercher` :

```python
def decouper(
    texte: str,
    taille: int = 60,
    chevauchement: int = 15
) -> list[str]:

    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")

    mots = texte.split()
    morceaux = []
    pas = taille - chevauchement

    for debut in range(0, len(mots), pas):
        fin = debut + taille

        morceau = " ".join(mots[debut:fin])
        morceaux.append(morceau)

        if fin >= len(mots):
            break

    return morceaux


def chercher(
    question: str,
    index: Index,
    embed: Embedder,
    k: int = 3
) -> list[dict]:

    q = normaliser(embed([question]))[0]

    scores = index.vecteurs @ q

    indices = np.argsort(scores)[::-1][:k]

    resultats = []

    for i in indices:
        resultats.append({
            "source": index.morceaux[i]["source"],
            "texte": index.morceaux[i]["texte"],
            "score": round(float(scores[i]), 3)
        })

    return resultats
```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour vos deux tailles :

**Taille 30 mots, chevauchement 10 mots :**

```
> python -m maintai.rag.index --taille 30 --chevauchement 10

118 morceaux de 30 mots (chevauchement 10), vecteurs de 1024 nombres, 56 s

> python -m maintai.rag.evaluate

hit@3 = 0.93 (14/15 questions)
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?

> python -m maintai.rag.evaluate -k 1

hit@1 = 0.73 (11/15 questions)
  ratée : Que faire si la vibration dépasse 15 mm/s ?
  ratée : Le compresseur fait un bruit de métal quand il démarre, d'où ça vient ?
  ratée : Quelles sont les étapes pour mettre une machine en sécurité avant de la réparer ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
```

**Taille 150 mots, chevauchement 30 mots :**

```
> python -m maintai.rag.index --taille 150 --chevauchement 30

22 morceaux de 150 mots (chevauchement 30), vecteurs de 1024 nombres, 47 s

> python -m maintai.rag.evaluate

hit@3 = 1.00 (15/15 questions)

> python -m maintai.rag.evaluate -k 1

hit@1 = 0.80 (12/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Il y a une flaque d'huile sous le tour, que faire ?
  ratée : Où faut-il jeter les chiffons pleins d'huile ?
```

**Taille 60 mots, chevauchement 15 mots :**

```
> python -m maintai.rag.index --taille 60 --chevauchement 15

55 morceaux de 60 mots (chevauchement 15), vecteurs de 1024 nombres, 44 s

> python -m maintai.rag.evaluate

hit@3 = 1.00 (15/15 questions)

> python -m maintai.rag.evaluate -k 1

hit@1 = 0.87 (13/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Quelles sont les étapes pour mettre une machine en sécurité avant de la réparer ?
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
| --------------------- | -------- | -------------------- | ----- | ----- |
| 30, 10                | 118      | 56                   | 0.73  | 0.93  |
| 150, 30               | 22       | 47                   | 0.80  | 1.00  |
| 60, 15                | 55       | 44                   | 0.87  | 1.00  |

Notre prédiction est partiellement confirmée.

Les morceaux de 150 mots obtiennent effectivement un meilleur
hit@3 que ceux de 30 mots. Cependant, les morceaux de 30 mots
n'obtiennent pas le meilleur hit@1.

La configuration de 60 mots obtient les meilleurs résultats,
avec un hit@1 de 0.87 et un hit@3 de 1.00.

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

Question :

> Pourquoi la presse 3 est-elle tombée en panne en 2024 ?

```
> python -m maintai.rag.index --question "Pourquoi la presse 3 est-elle tombée en panne en 2024 ?"

0.647  rapport_incident_2024_03.md      # Rapport d'incident : presse 3, mars 2024 ## Faits Le 12 mars, la pre...
0.509  registre_maintenance_2025.md     : compresseur C2, remplacement du filtre à air et du filtre à huile (2...
0.488  registre_maintenance_2025.md     presse 3, remplacement d'un flexible hydraulique qui suintait au racco...
```

La recherche retrouve le bon document en première position,
avec un score de similarité de 0.647, mais le morceau
ne satisfait pas le critère de réponse attendu.

Cela peut s'expliquer par la taille réduite des morceaux.
Le découpage en 30 mots a probablement séparé la description
de l'incident de sa cause exacte.

Les deux autres morceaux concernent des interventions
de maintenance réalisées en 2025 et non la panne de 2024.

## 4. Décision : l'ADR 007 « taille des morceaux »

Le fichier `docs/adr/007-taille-des-morceaux.md` a été créé
à partir du modèle `docs/adr/000-modele.md`.

Nous retenons des morceaux de 60 mots avec un chevauchement
de 15 mots, car cette configuration obtient le meilleur
hit@1 (86,67 %) et un hit@3 de 100 %.

Elle constitue le meilleur compromis entre la pertinence
des résultats et la quantité de contexte transmis au LLM.

Pour k = 3, les morceaux de 60 mots représentent au maximum
180 mots de contexte récupéré, contre 450 mots pour
les morceaux de 150 mots.

Cela représente une réduction de 60 % du volume maximal
de texte récupéré, tout en conservant un hit@3 de 100 %.

## 5. Questions de compréhension

**1. Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI de GitHub sinon ?**

Cela permet d'utiliser l'injection de dépendances et de
remplacer le vrai LLM par un faux LLM pendant les tests.

Sans cette injection, la CI devrait disposer d'un serveur
Ollama et d'un modèle installé pour exécuter les tests.

Les tests pourraient donc échouer si le serveur ou le
modèle n'est pas disponible.

**2. Votre test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` passe. Prouve-t-il que le vrai modèle corrige ses erreurs ?**

Non. Le test utilise un faux LLM programmé pour retourner
une première réponse invalide, puis une deuxième réponse valide.

Il vérifie uniquement que la fonction détecte l'erreur,
transmet cette erreur au LLM et effectue une deuxième tentative.

Il ne garantit pas que le vrai LLM corrigera réellement
ses erreurs.

**3. Pourquoi faut-il le même modèle d'embedding pour l'index et pour les questions ?**

Les documents et les questions doivent être représentés
dans le même espace vectoriel pour pouvoir comparer
correctement leurs vecteurs.

Deux modèles différents peuvent produire des vecteurs
de dimensions différentes ou des représentations incompatibles,
même lorsque leurs dimensions sont identiques.

Si le modèle d'embedding change, il faut reconstruire l'index.

**4. Un score de 0,40 entre une question et un morceau : est-ce une bonne correspondance ?**

Pas nécessairement. La pertinence dépend du modèle d'embedding,
du corpus et des scores des autres morceaux.

Il faut comparer les résultats et vérifier si le morceau
contient réellement l'information recherchée.

Il n'existe pas de seuil universel permettant de garantir
la pertinence d'un résultat.

## 6. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?) :

- Branche : …
- Commits : …
- Lien de la pull request : …
- État de la CI : …

Résultat final de `python -m pytest` :

```
73 passed, 4 warnings in 28.92s
```

## 7. Ce qui reste flou

Comment déterminer un seuil de similarité optimal permettant
de distinguer les morceaux pertinents des morceaux non pertinents ?
