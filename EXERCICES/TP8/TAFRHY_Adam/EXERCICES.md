# Exercices · TP8 : Des phrases aux données

**Groupe :** G2 · **Membres :** TAFRHY Adam · **Date :** 08/12/2026 ·

---

## Exercice 1. Valide, mais juste ?

### (a) Prédiction : incidents attendus sur les 5 messages de `messages.txt`

| #   | Message                                                                    | `machine`        | `symptome`   | `urgence` | `temperature_c` |
| --- | -------------------------------------------------------------------------- | ---------------- | ------------ | --------- | --------------- |
| 1   | `la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin`                | `presse 3`       | `surchauffe` | `3`       | `85.0`          |
| 2   | `Compresseur C2 : bruit métallique au démarrage, rien d'urgent`            | `Compresseur C2` | `bruit`      | `1`       | `None`          |
| 3   | `fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine` | `tour T1`        | `fuite`      | `3`       | `None`          |
| 4   | `convoyeur 4 à l'arrêt complet, la ligne est bloquée`                      | `convoyeur 4`    | `arret`      | `3`       | `None`          |
| 5   | `pompe P7 un peu chaude (62 degrés) mais tourne normalement`               | `pompe P7`       | `autre`      | `1`       | `62.0`          |

### (b) Mesure et comparaison champ par champ

```text
{"machine":"presse 3","symptome":"vibration","urgence":2,"temperature_c":85.0}
{"machine":"Compresseur C2","symptome":"bruit","urgence":1,"temperature_c":null}
{"machine":"T1","symptome":"fuite","urgence":3,"temperature_c":null}
{"machine":"convoyeur 4","symptome":"arret","urgence":3,"temperature_c":null}
{"machine":"pompe P7","symptome":"surchauffe","urgence":2,"temperature_c":62.0}
```

- **Score obtenu :** **15 / 20 champs justes** (ou 16/20 si l'on accepte `"T1"`).
- **Comparaison et écart avec la prédiction :**
  - **Message 1 (2/4 justes) :** `machine` (`presse 3`) et `temperature_c` (`85.0`) sont exacts, mais le modèle a retenu `"vibration"` au lieu de `"surchauffe"` et a sous-évalué l'urgence à `2` au lieu de `3` alors que la machine surchauffe à 85 °C et vibre fortement.
  - **Message 2 (4/4 justes) :** Tous les champs correspondent exactement à l'attendu.
  - **Message 3 (3/4 justes) :** Le modèle a tronqué le nom de la machine en `"T1"` (omettant `"tour"`).
  - **Message 4 (4/4 justes) :** Tous les champs correspondent exactement à l'attendu.
  - **Message 5 (2/4 justes) :** Le modèle a classé `"un peu chaude (62 degrés) mais tourne normalement"` en `"surchauffe"` avec une `urgence: 2`, alors que la machine fonctionne normalement (`urgence: 1` attendue).

### (c) Origine des erreurs et test unitaire aveugle

- **Erreurs venant du modèle :** L'évaluation subjective de l'`urgence` (sous-évaluée à `2` sur le message 1, surévaluée à `2` sur le message 5) et l'omission du nom commun de la machine (`"T1"` au lieu de `"tour T1"`).
- **Erreurs venant du formulaire (`Incident`) lui-même :** Le champ `symptome` est un `Literal` unique, ce qui empêche structurellement d'enregistrer les deux pannes du message 1 (`surchauffe` + `vibration`). De plus, la liste ne contient aucune valeur `"normal"` ou `"ras"` pour le message 5 (forçant le modèle à choisir `"surchauffe"`).
- **Test unitaire (faux LLM) qui ne peut pas attraper ces erreurs :**
  ```python
  def test_valide_mais_faux():
      # JSON syntaxiquement et structurellement conforme au schéma Pydantic,
      # mais sémantiquement faux sur le message ("presse 3 chauffe, 85 °C, et vibre fort").
      faux_llm = lambda _: '{"machine": "T1", "symptome": "vibration", "urgence": 1, "temperature_c": null}'
      inc = extraire_incident("la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin", faux_llm)
      assert inc.urgence == 1
  ```
  **Pourquoi :** Pydantic et les tests sur faux LLM ne contrôlent que le **contrat de structure et de types** (présence des clés, types `str`/`int`/`float`, bornes `1..3`, appartenance au `Literal`), jamais la **vérité sémantique** entre la phrase d'entrée et les valeurs extraites.

---

## Exercice 2. Le JSON entouré de ` ```json `

### (a) Prédiction

- **Comportement actuel de `extraire_incident` :** `Incident.model_validate_json(brut)` lève une `ValidationError` dès qu'il rencontre les backticks ` ```json ` ou du texte explicatif autour du JSON. La fonction renvoie l'erreur une fois au LLM ; si celui-ci répète le formatage Markdown, elle échoue avec `ValueError`.
- **Prédiction après retrait des backticks :** **3 à 4 messages sur 5** deviendront valides, mais 1 ou 2 risquent encore d'échouer si le modèle invente des valeurs hors schéma (ex. texte dans `urgence` ou `symptome` libre) ou ajoute une note explicative sous le bloc JSON.

### (b) Implémentation de `nettoyer(brut)`, test et mesure sans `schema`

````python
def nettoyer(brut: str) -> str:
    """Extrait le bloc JSON entouré de ```json ... ``` et ignore le texte autour."""
    texte = brut.strip()
    if "```" in texte:
        parties = texte.split("```")
        if len(parties) >= 3:
            bloc = parties[1]
            if bloc.startswith("json"):
                bloc = bloc[4:]
            return bloc.strip()
    return texte


def test_nettoyer_json_markdown():
    brut = 'Voici le JSON :\n```json\n{"machine": "presse 3", "symptome": "surchauffe", "urgence": 3, "temperature_c": 85.0}\n```\nNote : ...'
    inc = extraire_incident("presse 3", lambda _: nettoyer(brut))
    assert inc.machine == "presse 3"
    assert inc.urgence == 3
````

Sorties brutes obtenues sur les 5 messages avec `ollama(consigne)` **sans** `schema` :

````text
[1] 'Voici l\'incident formaté en JSON basé sur les informations fournies :\n\n```json\n{\n  "machine": "presse",\n  "symptome": "chauffe, vibre fort",\n  "urgence": "oui",\n  "temperature_c": 85\n}\n```'
[2] 'Voici l\'incident formaté en JSON basé sur les informations fournies :\n\n```json\n{\n  "machine": "Compresseur C2",\n  "symptome": "bruit métallique au démarrage",\n  "urgence": "pas urgent",\n  "temperature_c": null\n}\n```\n\nNotez que la température (`temperature_c`) n\'a pas été fournie...'
[3] 'Voici l\'incident formaté en JSON basé sur les informations fournies :\n\n```json\n{\n  "machine": "T1",\n  "symptome": "fuite d\'huile",\n  "urgence": "oui",\n  "temperature_c": null\n}\n```\n\nNotez que la température en Celsius...'
[4] 'Voici l\'incident formaté en JSON basé sur les informations fournies :\n\n```json\n{\n  "machine": "convoyeur 4",\n  "symptome": "arrêt complet",\n  "urgence": "oui",\n  "temperature_c": null\n}\n```\n\nNotez que j\'ai supposé...'
[5] 'Voici l\'incident formaté en JSON basé sur les informations fournies :\n\n```json\n{\n  "machine": "pompe P7",\n  "symptome": "un peu chaude",\n  "temperature_c": 62,\n  "urgence": "normalement tourne normalement"\n}\n```\n\nNotez que "urgence" a été interprété...'
````

- **Résultat :** **0 / 5 valides** avant nettoyage, et **encore 0 / 5 valides après `nettoyer()`** !
- **Écart avec la prédiction :** J'avais prédit 3 à 4/5 valides après nettoyage, mais en réalité **aucun des 5 messages ne passe `Incident.model_validate_json()`** même une fois le bloc JSON isolé : sans le schéma, le modèle met des chaînes libres dans `urgence` (`"oui"`, `"pas urgent"`, `"normalement tourne normalement"` au lieu d'un entier `1..3`) et recopie le texte libre dans `symptome` (`"chauffe, vibre fort"`, `"fuite d'huile"` au lieu des 6 valeurs du `Literal`).

### (c) Limites du nettoyage et garanties du schéma

- **Pourquoi le nettoyage ne suffit pas :** Retirer les balises ` ```json ` et le bavardage autour ne corrige que la **syntaxe de surface** (enveloppe JSON). Le contenu des champs reste totalement libre : types erronés (`str` au lieu de `int` pour `urgence`) et valeurs hors énumération (`symptome`).
- **Ce que garantit le schéma (`format`) que la consigne ne garantit pas :** Une consigne en langage naturel reste une suggestion probabiliste que le modèle peut ignorer. Le paramètre `format=Incident.model_json_schema()` impose une **grammaire contrainte au niveau du décodage token par token** dans Ollama : tout token qui violerait la structure JSON, le type entier `1..3` ou l'une des 6 chaînes du `Literal` voit sa probabilité mise à zéro, garantissant 100 % de conformité structurelle.

---

## Exercice 3. La température

### (a) Prédiction

- **`temperature = 0` (5 appels) :** **1 seule réponse unique** (5 sorties strictement identiques), grâce au décodage glouton (_greedy decoding_).
- **`temperature = 1` (5 appels) :** **3 à 5 réponses différentes**, car le tirage aléatoire pondéré fait varier le nom de la machine, le symptôme choisi (`surchauffe` vs `vibration`) et le niveau d'urgence.

### (b) Mesures (5 appels à `temperature=0`, puis 5 appels à `temperature=1`)

```text
temp=0 (1 uniques):
  1..5: '{"machine": "presse", "symptome": "surchauffe", "urgence": 1, "temperature_c": 85}'

temp=1 (4 uniques):
  1: '{"machine": "Presse", "symptome": "surchauffe", "urgence": 1, "temperature_c": 85}'
  2: '{"machine": "presse", "symptome": "surchauffe", "urgence": 1, "temperature_c": 85}'
  3: '{"machine": "3 chauffeurs", "symptome": "vibration", "urgence": 1, "temperature_c": 85}'
  4: '{"machine": "3 chauffe", "symptome": "vibration", "urgence": 2, "temperature_c": 85}'
  5: '{"machine": "presse", "symptome": "surchauffe", "urgence": 1, "temperature_c": 85}'
```

- **Écart avec la prédiction :** Prédiction parfaitement confirmée (**1 unique** à `temperature=0` et **4 uniques** sur 5 à `temperature=1`). On observe même à `temperature=1` une hallucination grave sur le nom de machine (`"machine": "3 chauffeurs"` à l'essai 3 et `"3 chauffe"` à l'essai 4) dès que le modèle s'écarte des tokens les plus probables.

### (c) Pourquoi `temperature = 0` pour l'extraction ? Cas d'usage à température plus haute

- **Pourquoi `0` pour l'extraction :** L'extraction vers une base de données exige du **déterminisme**, de la **reproductibilité** et une **fidélité maximale** aux tokens les plus probables (évitant les dérives comme `"3 chauffeurs"`).
- **Tâche de MaintAI où une température plus haute (ex. `0,7`) a du sens :** La **génération de messages d'incidents synthétiques variés** pour tester le système, ou la **suggestion d'hypothèses de diagnostic exploratoires** lorsque la cause d'une panne complexe n'est pas évidente.

---

## Exercice 4. Plusieurs symptômes

### (a) Prédiction

- **Comportement du petit modèle :** Il extraira les deux symptômes sur les cas doubles (ex. `["surchauffe", "vibration"]`), mais risque de dupliquer un même symptôme ou d'ajouter un symptôme parasite sur les messages simples.
- **Risque d'une liste sans limite de longueur :** Une liste vide `[]` (aucun symptôme extrait) ou une boucle infinie répétant le même symptôme (`["bruit", "bruit", "bruit", ...]`) jusqu'à saturation de la fenêtre de contexte.

### (b) Mesures avec `min_length=1, max_length=3`

```text
[1] (1.9s) {"machine": "3 chauffe", "symptomes": ["vibration", "vibration"], "urgence": 1, "temperature_c": 85}
[2] (1.8s) {"machine": "Compresseur C2", "symptomes": ["bruit", "bruit", "bruit"], "urgence": 1, "temperature_c": null}
[3] (1.9s) {"machine": "T1", "symptomes": ["fuite", "fuite", "fuite"], "urgence": 1, "temperature_c": null}
[4] (1.7s) {"machine": "convoyeur 4", "symptomes": ["arret", "bruit"], "urgence": 2, "temperature_c": null}
[5] (2.0s) {"machine": "pompe P7", "symptomes": ["surchauffe", "vibration"], "urgence": 2, "temperature_c": 62}
```

- **Écart avec la prédiction :** Le risque de répétition prédit s'est produit de façon spectaculaire ! Sans contrainte d'unicité (`uniqueItems`), le modèle remplit systématiquement la liste jusqu'à `max_length=3` en dupliquant le symptôme (`["bruit", "bruit", "bruit"]`, `["fuite", "fuite", "fuite"]`), et hallucine même un deuxième symptôme absent du texte sur les messages 4 (`"bruit"`) et 5 (`"vibration"`).

### (c) Impact sur le schéma JSON envoyé à Ollama et tests à modifier

- **Ce que la limite change dans le schéma (`Incident.model_json_schema()`) :** Pydantic ajoute `"minItems": 1` et `"maxItems": 3` sur le champ `"symptomes"` (`"type": "array"`), ce qui force la grammaire d'Ollama à fermer le tableau `]` dès qu'il contient 3 éléments.
- **Tests de `tests/test_llm.py` à modifier :** Tous les tests qui instancient `Incident` avec `"symptome": "..."` (chaîne singulière) ou vérifient `inc.symptome == "..."` doivent être adaptés au pluriel sous forme de liste (`"symptomes": ["..."]` et `inc.symptomes == [...]`).

---

## Exercice 5. Le titre dans chaque morceau

### (a) Prédiction

- **30 mots :** `hit@1` et `hit@3` vont **monter nettement**, car à 30 mots la plupart des morceaux sont coupés loin de l'en-tête du document et perdent le nom de la machine concernée.
- **60 mots :** `hit@1` et `hit@3` vont \*\*monter
