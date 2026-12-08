# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :**G2  ·  **Membres :**Bouthaina Bouargane  ·  **Date :** 8/12/2026 .**Heure :** 17:39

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

…

Vos fonctions `decouper` et `chercher` :

```python
(collez ici)
```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour vos deux tailles :

```
(collez ici)
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| … | … | … | … | … |
| … | … | … | … | … |

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

…

## 4. Décision : l'ADR 007 « taille des morceaux »

Copiez `docs/adr/000-modele.md` en `docs/adr/007-taille-des-morceaux.md` et remplissez-le avec **vos** mesures.

## 5. Questions de compréhension

1. Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI de GitHub sinon ?
2. Votre test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` passe. Prouve-t-il que le vrai modèle corrige ses erreurs ?
3. Pourquoi faut-il le même modèle d'embedding pour l'index et pour les questions ?
4. Un score de 0,40 entre une question et un morceau : est-ce une bonne correspondance ?

## 6. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?) :

…

## 7. Ce qui reste flou

…
