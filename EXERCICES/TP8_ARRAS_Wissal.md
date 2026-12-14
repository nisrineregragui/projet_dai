# TP8 — Des phrases aux données

**Nom :** ARRAS Wissal · **Groupe :** G2

## Exercice 1 — Valide, mais juste ?

### a) Prédiction

| Machine | Symptôme | Urgence | Température |
|---|---|---:|---:|
| presse 3 | surchauffe | 3 | 85 |
| Compresseur C2 | bruit | 1 | null |
| tour T1 | fuite | 3 | null |
| convoyeur 4 | arret | 3 | null |
| pompe P7 | autre | 1 | 62 |

### b) Comparaison

Comparer les quatre champs pour chacun des cinq messages. Les difficultés concernent notamment le choix du symptôme principal, l'urgence et le nom exact de la machine.

Score personnel : à compléter sur 20.

### c) Analyse

Pydantic contrôle la structure et les types, mais ne garantit pas la fidélité au texte. Un niveau d'urgence de 1 peut être valide selon le schéma tout en étant inadapté à la situation réelle.

## Exercice 2 — Le JSON entouré de balises Markdown

### a) Prédiction

Les balises Markdown et les explications autour du JSON peuvent empêcher sa validation. Isoler l'objet JSON devrait résoudre les erreurs de format.

### b) Implémentation proposée

```python
def nettoyer(brut: str) -> str:
    brut = brut.strip()
    debut = brut.find("{")
    fin = brut.rfind("}")
    if debut != -1 and fin > debut:
        return brut[debut:fin + 1]
    return brut
```

```python
def test_nettoyer():
    brut = '```json\n{"urgence": 2}\n```'
    assert nettoyer(brut) == '{"urgence": 2}'
```

Cette approche suppose que la réponse contient un seul objet JSON. Nombre de réponses valides avant et après nettoyage : à mesurer.

### c) Analyse

Le nettoyage ne corrige pas les valeurs incompatibles avec le schéma, par exemple une chaîne à la place d'un entier. Le schéma JSON permet de mieux contraindre les réponses du modèle.

## Exercice 3 — La température

### a) Prédiction

Une température de 0 devrait produire des réponses plus stables. Une température de 1 devrait augmenter leur diversité.

### b) Mesures

| Température | Appels | Réponses distinctes |
|---|---:|---|
| 0 | 5 | À mesurer |
| 1 | 5 | À mesurer |

### c) Analyse

Une température faible est préférable pour une extraction reproductible. Une température élevée peut être utile pour générer des exemples d'incidents variés ou proposer différentes hypothèses de diagnostic.

## Exercice 4 — Plusieurs symptômes

### a) Prédiction

Une liste permet d'enregistrer plusieurs symptômes, mais le modèle risque d'en répéter ou d'en inventer.

### b) Modification proposée

```python
symptomes: list[Symptome] = Field(min_length=1, max_length=3)
```

`Symptome` représente le type des valeurs autorisées et doit être adapté au projet. Résultats des cinq messages : à compléter après exécution.

### c) Analyse

Les limites de taille empêchent les listes vides ou trop longues, mais ne garantissent pas l'unicité des éléments. Les tests doivent être adaptés au champ pluriel, par exemple :

```python
assert inc.symptomes == ["surchauffe", "vibration"]
```

## Exercice 5 — Le titre dans chaque morceau

### a) Prédiction

Le titre fournit un contexte supplémentaire aux morceaux. L'amélioration de la recherche devrait être particulièrement visible avec des morceaux de 30 mots. Pour 60 mots, le contexte est déjà plus riche et l'amélioration pourrait être moins importante.

*La suite de l'énoncé n'est pas disponible dans le document transmis.*
