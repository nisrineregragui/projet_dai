# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :**G2  ·  **Membres :**Bouthaina Bouargane  ·  **Date :** 8/12/2026 .**Heure :** 17:40

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP8.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```
NAME                    ID              SIZE      MODIFIED
qwen2.5:1.5b            65ec06548149    986 MB    21 minutes ago
qwen3-embedding:0.6b    ac6da0dfba84    639 MB    25 minutes ago

```

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
========== 16 failed, 57 passed, 4 warnings in 118.13s (0:01:58) ==========

```

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

Sans : 0/5   ·  Avec :  5/5


Votre classe `Incident` et votre fonction `extraire_incident` :

```python
class Incident(BaseModel):
    """Le formulaire que le LLM doit remplir."""

    machine: str
    # Le symptôme : une seule valeur parmi les six autorisées
    symptome: Literal["surchauffe", "vibration", "bruit", "fuite", "arret", "autre"]
    # L'urgence : un entier entre 1 et 3 (ge = supérieur ou égal, le = inférieur ou égal)
    urgence: int = Field(ge=1, le=3)
    # La température : un nombre entre -20 et 150 °C, ou None si le message n'en donne pas
    temperature_c: float | None = Field(default=None, ge=-20, le=150)


def extraire_incident(message: str, llm: LLM) -> Incident:
    """Demande au LLM de remplir le formulaire ; vérifie ; renvoie l'erreur une fois ; abandonne."""
    consigne = (
        "Extrais l'incident de ce message de technicien. Réponds uniquement en JSON "
        f"avec les champs machine, symptome, urgence (1 à 3), temperature_c.\n\n{message}"
    )
    # Au plus deux essais
    for _ in range(2):
        # 1. Envoyer la consigne au LLM et récupérer son texte brut
        brut = llm(consigne)
        try:
            # 2. Lire ET vérifier la réponse : si le JSON respecte Incident, on le rend
            return Incident.model_validate_json(brut)
        except ValidationError as err:
            # 3. Réponse refusée : on ajoute la première erreur à la consigne pour le second essai
            consigne += f"\n\nRéponse invalide : {err.errors()[0]['msg']}. Corrige et réponds en JSON."
    # Après deux échecs : on abandonne avec un message clair
    raise ValueError("Le LLM n'a pas produit de JSON valide")
```

Sortie de `python -m maintai.llm "..."` pour deux messages, et le temps de réponse :

```
> python -m maintai.llm "la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin"
{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}
TotalSeconds : 7,33 s   (premier appel : le modèle se charge en mémoire)

> python -m maintai.llm "pompe P7 un peu chaude (62 degrés) mais tourne normalement"
{"machine": "Pompe P7", "symptome": "autre", "urgence": 2, "temperature_c": 62.0}
TotalSeconds : 4,12 s
```

Les 5 messages de `messages.txt` donnent une réponse valide avec le schéma imposé (5/5), en 7,33 s pour le premier puis entre 3,98 s et 4,35 s pour les suivants (qwen2.5:1.5b, 100 % GPU). Ces durées comprennent aussi le démarrage de Python.

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

Message : « pompe P7 un peu chaude (62 degrés) mais tourne normalement »

Réponse : `{"machine": "Pompe P7", "symptome": "autre", "urgence": 2, "temperature_c": 62.0}`

Ce qui est faux : le message parle d'une machine qui chauffe, le symptôme attendu est donc `surchauffe` et non `autre`. L'urgence 2 est aussi trop haute : la pompe « tourne normalement », une urgence 1 convient. Pydantic accepte quand même la réponse, car `autre` fait partie des six valeurs autorisées et 2 est entre 1 et 3 : il vérifie la forme, pas le sens.

Autre cas : pour « la presse 3 chauffe, 85 °C, et vibre fort », le modèle a choisi `vibration`. Ce n'est pas faux, mais la surchauffe est perdue, parce que le formulaire n'a qu'une case `symptome`.

## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

Meilleur hit@3 : 150 mots. Meilleur hit@1 : 150 mots aussi.

Un « hit » demande que le morceau vienne du bon document **et** contienne la phrase attendue. La plupart des documents du corpus font moins de 150 mots : avec des morceaux de 150 mots, chacun devient un seul morceau qui contient toute sa réponse, et il suffit de trouver le bon document. Avec 30 mots, la phrase attendue risque d'être coupée entre deux morceaux, ou le morceau trouvé est voisin du bon sans contenir la réponse. En revanche, des morceaux de 150 mots sont moins précis : ils mélangent plusieurs idées, et le LLM de la séance 11 aura plus de texte à lire.

Vos fonctions `decouper` et `chercher` :

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Des morceaux de `taille` mots ; deux morceaux voisins partagent `chevauchement` mots."""
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()                        # la liste des mots du texte
    pas = taille - chevauchement                # de combien de mots avance chaque morceau
    morceaux = []
    debut = 0
    while True:
        # un morceau : au plus `taille` mots à partir de `debut`
        morceaux.append(" ".join(mots[debut:debut + taille]))
        # si ce morceau atteint la fin du texte, on s'arrête : aucun mot n'est perdu
        if debut + taille >= len(mots):
            break
        debut += pas
    return morceaux


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Les k morceaux les plus proches de la question, du plus proche au moins proche."""
    # 1. le vecteur de la question, ramené à la longueur 1
    q = normaliser(embed([question]))[0]
    # 2. un cosinus par morceau, en une seule opération (vecteurs déjà de longueur 1)
    scores = index.vecteurs @ q
    # 3. les indices des k plus grands scores, du plus grand au plus petit
    meilleurs = np.argsort(scores)[::-1][:k]
    # 4. pour chacun : la source, le texte et le score arrondi à 3 chiffres
    return [
        {"source": index.morceaux[i]["source"], "texte": index.morceaux[i]["texte"],
         "score": round(float(scores[i]), 3)}
        for i in meilleurs
    ]
```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour vos deux tailles :

```
> python -m maintai.rag.index --taille 30 --chevauchement 10
118 morceaux de 30 mots (chevauchement 10), vecteurs de 1024 nombres, 9 s -> ...\maintai-starter-tp8\index
> python -m maintai.rag.evaluate
hit@3 = 0.73 (11/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?
> python -m maintai.rag.evaluate -k 1
hit@1 = 0.53 (8/15 questions)
  ratée : Que faire si la vibration dépasse 15 mm/s ?
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Quelles sont les étapes pour mettre une machine en sécurité avant de la réparer ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?
  ratée : Combien de temps faut-il pour recharger un chariot élévateur ?

> python -m maintai.rag.index --taille 150 --chevauchement 30
22 morceaux de 150 mots (chevauchement 30), vecteurs de 1024 nombres, 3 s -> ...\maintai-starter-tp8\index
> python -m maintai.rag.evaluate
hit@3 = 0.87 (13/15 questions)
  ratée : Où faut-il jeter les chiffons pleins d'huile ?
  ratée : Quand a-t-on changé la courroie du compresseur C1 ?
> python -m maintai.rag.evaluate -k 1
hit@1 = 0.67 (10/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Le compresseur fait un bruit de métal quand il démarre, d'où ça vient ?
  ratée : Que se passe-t-il si la pompe tourne sans eau ?
  ratée : Où faut-il jeter les chiffons pleins d'huile ?
  ratée : Quand a-t-on changé la courroie du compresseur C1 ?
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| 30, 10 | 118 | 9 | 0.53 (8/15) | 0.73 (11/15) |
| 60, 15 (par défaut, référence) | 55 | 32 | 0.53 (8/15) | 0.87 (13/15) |
| 150, 30 | 22 | 3 | 0.67 (10/15) | 0.87 (13/15) |

Les 32 s de l'index à 60 mots comprennent le chargement du modèle d'embedding en mémoire (premier index construit) ; les deux index suivants ont été construits avec le modèle déjà chargé.

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

Question : « Où faut-il jeter les chiffons pleins d'huile ? » (morceaux de 150 mots, ratée en hit@1 et en hit@3 ; trouvée avec 30 et 60 mots).

Résultat obtenu :

    0.434  manuel_atelier.md           les poubelles ordinaires. Les huiles usagées sont vidées dans la cuve ...
    0.371  procedure_lubrification.md  # Procédure : lubrification des roulements Un roulement mal graissé ch...
    0.348  notice_tour.md              # Notice : tour à commande numérique TN-400 (tours T1 et T2) ## Descri...

Le premier morceau vient du bon document, `manuel_atelier.md`, mais il commence juste après la réponse : la phrase « Les chiffons et absorbants souillés d'huile vont dans le fût rouge du local technique, jamais dans les poubelles ordinaires » est coupée entre deux morceaux, et « fût rouge » se trouve dans le morceau précédent. Ce morceau précédent parle surtout du réseau d'air comprimé : son vecteur est loin de la question et il n'arrive pas dans le top 3.

Pourquoi selon moi : `manuel_atelier.md` est le plus long document (469 mots) et traite de nombreux sujets (permis de travail, air comprimé, déchets, outillage, secours). Avec des morceaux de 150 mots, chaque morceau mélange plusieurs sujets, et une réponse courte peut tomber à la frontière entre deux morceaux. Le chevauchement de 30 mots ne suffit pas toujours à garder la phrase entière. Les scores sont d'ailleurs faibles (0,434 au mieux) : aucun morceau ne correspond vraiment à la question.

## 4. Décision : l'ADR 007 « taille des morceaux »

Copiez `docs/adr/000-modele.md` en `docs/adr/007-taille-des-morceaux.md` et remplissez-le avec **vos** mesures.

## 5. Questions de compréhension

1. Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI de GitHub sinon ?

La fonction ne dépend pas d'un LLM précis : en service on lui passe `ollama_incident` (le vrai modèle), dans les tests un faux LLM qui rend des réponses écrites à l'avance. Sans ce paramètre, les tests appelleraient Ollama : la machine de GitHub n'a ni Ollama ni le modèle, les tests échoueraient (`ConnectError`) et la CI serait rouge, ou très lente si on y installait le modèle. Le paramètre permet aussi de passer à une API payante en changeant une seule fonction.


2. Votre test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` passe. Prouve-t-il que le vrai modèle corrige ses erreurs ?

Non. Le faux LLM rend d'abord une urgence de 7, puis une réponse valide écrite à l'avance, quoi qu'on lui dise. Le test prouve que notre code renvoie l'erreur une fois, avec « Réponse invalide », et accepte la seconde réponse. Il ne dit rien de ce que ferait qwen2.5:1.5b avec ce message d'erreur.


3. Pourquoi faut-il le même modèle d'embedding pour l'index et pour les questions ?

Chaque modèle range les textes dans son propre espace : deux modèles donnent des vecteurs qui ne se comparent pas, même s'ils ont la même taille. Le cosinus entre un vecteur de question et un vecteur de morceau calculés par deux modèles différents ne mesure plus le sens. Si l'on change de modèle d'embedding, il faut reconstruire tout l'index.

4. Un score de 0,40 entre une question et un morceau : est-ce une bonne correspondance ?

Non, c'est faible. Le polycopié donne 0,634 pour deux phrases de même sens et 0,38 pour une phrase sans rapport : 0,40 est proche de « sans rapport ». Dans mes mesures, les bons morceaux pour la question sur la vibration avaient 0,58 à 0,67, alors que la question ratée sur les chiffons pleins d'huile avait au mieux 0,434, et ce morceau ne contenait pas la réponse.

## 6. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?) :

- Dépôt : https://github.com/BouthainaBoubou/tp7_devintelligent, projet dans `TP/TP8` ; le `ci.yml` du TP8 remplace celui du TP7 à la racine (`.github/workflows/ci.yml`, `working-directory: TP/TP8`).
- Branche : `tp8`, créée depuis `main`.
- Commits : `ccbb142` « TP8 : sprints 1 et 2, compte rendu, ADR 007 » (73 fichiers), puis un second commit qui complète ce compte rendu (en-tête, sections 6 et 7).
- Pull request : #4 `tp8` → `main`, https://github.com/BouthainaBoubou/tp7_devintelligent/pull/4
- CI : verte, « All checks have passed » : `ci / test (pull_request)` réussi en 1 min (ruff, entraînement, 73 tests), `ci / image (pull_request)` réussi (docker build).
- Après relecture : fusion dans `main`, puis tag `tp8`.

## 7. Ce qui reste flou

Comment choisir le chevauchement : je n'ai mesuré que trois couples (30/10, 60/15, 150/30), sans savoir si un autre chevauchement aurait évité de couper la réponse sur les chiffons. Et je ne sais pas encore comment le LLM utilisera les 3 morceaux trouvés en séance 11.
