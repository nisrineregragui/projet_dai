# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :**G2
**Membres :** ARRAS Wissal
**Date :** 22/12/2026

## 1. Mise en place

Dernière ligne de pytest avant toute modification du code :

```
27 failed, 106 passed, 4 warnings in 25.03s
```

Les tests échouent principalement parce que les fonctions des trois sprints ne sont pas encore implémentées.

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

### Prédiction

Je pense que le seuil le moins coûteux sera inférieur à 0,3, car une panne non détectée coûte beaucoup plus cher qu'une fausse alerte. Diminuer le seuil permet de détecter davantage de pannes.

### Fonctions implémentées

```python
def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    vp = fp = fn = vn = 0

    for y, p in zip(y_vrai, proba):
        if p >= seuil:
            if y == 1:
                vp += 1
            else:
                fp += 1
        else:
            if y == 1:
                fn += 1
            else:
                vn += 1

    return {"vp": vp, "fp": fp, "fn": fn, "vn": vn}


def metriques(m: dict) -> dict:
    vp = m["vp"]
    fp = m["fp"]
    fn = m["fn"]

    rappel = vp / (vp + fn) if vp + fn > 0 else 0.0
    precision = vp / (vp + fp) if vp + fp > 0 else 0.0

    f1 = (
        2 * rappel * precision / (rappel + precision)
        if rappel + precision > 0
        else 0.0
    )

    return {
        "rappel": round(rappel, 3),
        "precision": round(precision, 3),
        "f1": round(f1, 3),
    }


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def meilleur_seuil(lignes: list[dict]) -> dict:
    return min(lignes, key=lambda l: (l["cout"], -l["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    return cout_alerte / (cout_panne + cout_alerte)
```

### Sortie de python -m maintai.evaluation

```
 seuil   VP   FP   FN   VN  rappel précision     F1   coût (DH)
  0.05  132  229    4  635   0.971     0.366  0.531     383,500
  0.10  125  163   11  701   0.919     0.434  0.590     354,500
  0.15  119  119   17  745   0.875     0.500  0.636     348,500  <- le moins cher
  0.20  114   96   22  768   0.838     0.543  0.659     364,000
  0.25  108   78   28  786   0.794     0.581  0.671     397,000
  0.30  102   62   34  802   0.750     0.622  0.680     433,000
  0.35   98   53   38  811   0.721     0.649  0.683     459,500
  0.40   93   47   43  817   0.684     0.664  0.674     500,500
  0.45   87   37   49  827   0.640     0.702  0.669     545,500
  0.50   78   28   58  836   0.574     0.736  0.645     622,000
  0.55   72   22   64  842   0.529     0.766  0.626     673,000
  0.60   65   18   71  846   0.478     0.783  0.594     737,000
  0.65   62   15   74  849   0.456     0.805  0.582     762,500
  0.70   55   10   81  854   0.404     0.846  0.547     825,000
  0.75   49    5   87  859   0.360     0.907  0.516     877,500
  0.80   37    4   99  860   0.272     0.902  0.418     996,000
  0.85   33    2  103  862   0.243     0.943  0.386   1,033,000
  0.90   22    1  114  863   0.162     0.957  0.277   1,141,500
  0.95   13    0  123  864   0.096     1.000  0.174   1,230,000

Seuil théorique : 0.130 ; seuil mesuré le moins cher : 0.15
Pour l'adopter : python -m maintai.train --threshold 0.15
```

### Comparaison des seuils

| Indicateur | Seuil initial | Meilleur F1 | Le moins cher |
|---|---:|---:|---:|
| Seuil | 0,30 | 0,35 | 0,15 |
| Rappel | 0,750 | 0,721 | 0,875 |
| Précision | 0,622 | 0,649 | 0,500 |
| F1 | 0,680 | 0,683 | 0,636 |
| Coût pour 1 000 relevés (DH) | 433 000 | 459 500 | 348 500 |

### Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?

Le F1 équilibre le rappel et la précision sans tenir compte directement du coût des erreurs.

Une panne ratée coûte 10 000 DH alors qu'une fausse alerte coûte 1 500 DH. Le seuil de 0,15 accepte davantage de fausses alertes, mais réduit le nombre de pannes non détectées.

Il permet d'économiser 84 500 DH par rapport au seuil initial.

### Résultat des tests

```
9 passed, 2 warnings in 14.76s
```

## 3. Sprint 2 : expliquer le modèle

### Sortie de python -m maintai.explain

```
Coefficients (effet d'un écart-type sur le logit) :
{'temperature_c': 1.37, 'vibration_mm_s': 2.164,
 'load_pct': 1.248, 'runtime_hours': 0.718}

Importance par permutation (baisse de l'average precision) :
{'temperature_c': 0.171, 'vibration_mm_s': 0.519,
 'load_pct': 0.162, 'runtime_hours': 0.055}

Relevé : {'temperature_c': 72.5, 'vibration_mm_s': 6.1,
          'load_pct': 85.0, 'runtime_hours': 15000}

  base (relevé moyen) : -3.728
  vibration_mm_s   +3.125
  temperature_c    +1.733
  load_pct         +1.313
  runtime_hours    +0.619
  logit = +3.062  ->  probabilité 0.9553
  le modèle donne : 0.9553
```

### L'ordre des variables est-il le même ? Est-il celui attendu en lisant maintai/dataset.py ?

Oui, les coefficients et les importances par permutation donnent le même classement :

1. Vibrations.
2. Température.
3. Charge.
4. Heures de fonctionnement.

Dans dataset.py, le risque de panne est calculé avec la formule suivante :

```python
risk = (
    0.08 * (df.temperature_c - 60)
    + 0.6 * (df.vibration_mm_s - 3)
    + 0.03 * (df.load_pct - 60)
    + 0.00008 * (df.runtime_hours - 10000)
)
```

Pour comparer correctement les coefficients, il faut tenir compte des échelles et des écarts-types des variables.

| Variable | Coefficient brut | Effet approximatif d'un écart-type |
|---|---:|---:|
| vibration_mm_s | 0,6 | 1,273 |
| temperature_c | 0,08 | 0,800 |
| load_pct | 0,03 | 0,693 |
| runtime_hours | 0,00008 | 0,462 |

Le classement observé est donc conforme à celui attendu à partir de la génération des données.

Les quatre coefficients sont positifs, ce qui confirme qu'une augmentation de ces variables augmente le risque de panne.

### Fonctions implémentées

```python
def importance_globale(model) -> dict:
    clf = model.named_steps["clf"]

    return {
        f: round(float(v), 3)
        for f, v in zip(FEATURES, clf.coef_[0])
    }


def contributions(model, releve: dict) -> dict:
    clf = model.named_steps["clf"]
    scale = model.named_steps["scale"]

    z = scale.transform(pd.DataFrame([releve])[FEATURES])[0]

    valeurs = {
        f: float(coef * valeur)
        for f, coef, valeur in zip(FEATURES, clf.coef_[0], z)
    }

    base = float(clf.intercept_[0])
    logit = base + sum(valeurs.values())

    probabilite = 1 / (1 + math.exp(-logit))

    valeurs_triees = dict(
        sorted(
            valeurs.items(),
            key=lambda item: abs(item[1]),
            reverse=True,
        )
    )

    return {
        "base": round(base, 3),
        "contributions": {
            f: round(v, 3) for f, v in valeurs_triees.items()
        },
        "logit": round(logit, 3),
        "probabilite": round(probabilite, 4),
    }
```

### Route API /v1/explain

```python
@router.post("/explain", response_model=ExplicationOut)
def explain(reading: SensorReading) -> ExplicationOut:
    predictor = state.get("predictor")

    if predictor is None:
        raise HTTPException(
            status_code=503,
            detail="Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API",
        )

    resultat = contributions(
        predictor.model,
        reading.model_dump(),
    )

    return ExplicationOut(**resultat)
```

### Test de la route dans Swagger

Relevé envoyé :

```json
{
  "temperature_c": 72.5,
  "vibration_mm_s": 6.1,
  "load_pct": 85.0,
  "runtime_hours": 15000
}
```

Code HTTP : 200

Réponse :

```json
{
  "probabilite": 0.9553,
  "base": -3.728,
  "contributions": {
    "vibration_mm_s": 3.125,
    "temperature_c": 1.733,
    "load_pct": 1.313,
    "runtime_hours": 0.619
  }
}
```

Message au chef d'équipe :

Le modèle estime un risque de panne de 95,53 %, principalement lié aux vibrations élevées. Une inspection de la machine est recommandée.

### Résultat des tests

```
10 passed, 3 warnings in 14.17s
```

## 4. Sprint 3 : tester le comportement, documenter, livrer

### Tests de comportement

```python
def test_qualite_minimale_au_seuil_choisi(model, trained_model):
    from maintai.data import load_data, split

    _, X_test, _, y_test = split(
        load_data(trained_model / "sensors.csv")
    )

    p = model.predict_proba(X_test)[:, 1]

    m = metriques(
        matrice_confusion(
            list(y_test),
            list(p),
            get_settings().threshold,
        )
    )

    assert m["rappel"] >= 0.85
    assert m["precision"] >= 0.45


@pytest.mark.parametrize("variable", FEATURES)
def test_plus_d_usure_ne_fait_jamais_baisser_le_risque(model, variable):
    releve = NORMAL.copy()
    releve[variable] += HAUSSES[variable]

    assert proba(model, releve) > proba(model, NORMAL)


def test_l_ordre_des_champs_ne_change_rien(model):
    releve_inverse = dict(reversed(list(NORMAL.items())))

    assert proba(model, releve_inverse) == pytest.approx(
        proba(model, NORMAL)
    )


def test_une_machine_tres_usee_declenche_une_alerte(model):
    releve = {
        "temperature_c": 85.0,
        "vibration_mm_s": 9.0,
        "load_pct": 95.0,
        "runtime_hours": 19000,
    }

    assert proba(model, releve) >= get_settings().threshold
```

### Résultat des tests de comportement

```
7 passed, 2 warnings in 17.56s
```

### Classification des fichiers de tests

| Niveau | Fichiers |
|---|---|
| Données | test_data.py |
| Modèle | test_train.py, test_evaluation.py, test_comportement.py, test_explain.py, test_tracking.py |
| API | test_api.py, test_security.py, test_assistant_api.py, test_explain_api.py, test_monitoring.py, test_securite_rag.py |
| Client et interface | test_client.py, test_cli.py, test_ui.py |
| RAG et LLM | test_rag.py, test_llm.py, test_answer.py, test_securite_rag.py, test_assistant_api.py |
| Livraison | test_package.py, test_docker.py, test_ci.py, test_model_card.py, test_tracking.py |

### Model Card

La fiche docs/model_card.md est remplie : oui.

Résultat des tests :

```
5 passed in 0.05s
```

### Version finale

Le package MaintAI a été mis à jour vers la version 1.0.0.

Le modèle a été réentraîné avec le seuil de 0,15.

Résultat de l'entraînement :

```json
{
  "model": {
    "accuracy": 0.864,
    "recall": 0.875,
    "threshold": 0.15
  },
  "baseline": {
    "accuracy": 0.864,
    "recall": 0.0
  },
  "n_train": 4000,
  "n_test": 1000
}
```

### Validation finale

Commande :

```
python -m pytest
```

Résultat :

```
133 passed, 4 warnings in 25.59s
```

Commande :

```
ruff check .
```

Résultat :

```
All checks passed!
```

### Publication

Tag v1.0.0 : à compléter après publication.

Image GHCR : à compléter après publication.

## 5. Décision : ADR 009, le seuil par le coût

Le fichier docs/adr/009-seuil-par-le-cout.md contient la décision concernant le choix du seuil.

Les coûts retenus sont :

- Panne ratée : 10 000 DH.
- Fausse alerte : 1 500 DH.

Le seuil choisi est de 0,15. Il minimise le coût mesuré avec 348 500 DH pour 1 000 relevés.

| Indicateur | Avant | Après |
|---|---:|---:|
| Seuil | 0,30 | 0,15 |
| Nombre d'alertes | 164 | 238 |
| Pannes ratées | 34 | 17 |
| Fausses alertes | 62 | 119 |
| Coût total (DH) | 433 000 | 348 500 |

Le nouveau seuil permet une économie de 84 500 DH, soit environ 19,5 %.

Les techniciens devront traiter davantage d'alertes, mais le nombre de pannes non détectées est réduit.

## 6. Questions de compréhension

### Question 1

Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?

Non. La baseline ne détecte aucune panne alors que notre modèle détecte 119 pannes sur 136, avec un rappel de 0,875.

L'exactitude seule n'est pas suffisante, car les classes sont déséquilibrées.

### Question 2

Un collègue propose le seuil 0,5 parce que c'est le milieu. Que lui répondez-vous ?

Le seuil optimal dépend du coût des erreurs et non du milieu de l'intervalle.

Avec un seuil de 0,5, le coût est de 622 000 DH et 58 pannes sont ratées.

Avec un seuil de 0,15, le coût est de 348 500 DH et seulement 17 pannes sont ratées.

Le seuil de 0,15 permet donc d'économiser 273 500 DH par rapport au seuil de 0,5.

### Question 3

Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?

La régression logistique utilise une combinaison linéaire des variables standardisées avec des coefficients fixes.

Une forêt aléatoire utilise plusieurs arbres de décision et des relations non linéaires entre les variables. Elle ne possède donc pas un coefficient fixe par variable permettant d'appliquer directement la même formule.

### Question 4

Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?

Le code fonctionne toujours, mais le comportement du modèle a changé.

Cela peut venir des nouvelles données, des paramètres d'entraînement ou d'une diminution des performances du modèle.

Il faut analyser les nouvelles métriques avant de déployer le modèle.

## 7. Le rendu Git

- Branche : à compléter.
- Commits : à compléter.
- Pull request : à compléter.
- État de la CI : à vérifier.
- Tag : v1.0.0, publication à vérifier.
- Lien de l'image GHCR : à compléter.

## 8. Ce qui reste flou

La différence entre le seuil théorique de 0,130 et le seuil mesuré de 0,15 mérite d'être approfondie.

Il serait également intéressant de vérifier la calibration des probabilités et de valider le seuil choisi sur de nouvelles données indépendantes.