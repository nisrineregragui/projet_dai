# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** G2 · **Membres :** TAFRHY Adam · **Date :** 22/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP10.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP10`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
======================================= 27 failed, 106 passed, 4 warnings in 44.46s =======================================
```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

Plus bas que 0,3. Une panne ratée coûte presque 7 fois plus cher qu'une fausse alerte (10 000 DH contre 1 500 DH) : pour minimiser le coût total, il faut accepter davantage de fausses alertes afin de réduire au maximum le nombre de pannes ratées (faux négatifs).

Vos fonctions `matrice_confusion`, `metriques`, `cout`, `meilleur_seuil` et `seuil_theorique` :

```python
def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    """Les quatre cases : vrais positifs, faux positifs, faux négatifs, vrais négatifs."""
    # TP10 · sprint 1 : une alerte, c'est p >= seuil.
    #   alerte et panne (y == 1) : vp ; alerte sans panne : fp ; pas d'alerte mais panne : fn ; sinon : vn
    #   rendre {"vp": ..., "fp": ..., "fn": ..., "vn": ...}
    vp = fp = fn = vn = 0
    for y, p in zip(y_vrai, proba):
        alerte = p >= seuil
        if y == 1 and alerte:
            vp += 1
        elif y == 0 and alerte:
            fp += 1
        elif y == 1 and not alerte:
            fn += 1
        else:
            vn += 1
    return {"vp": vp, "fp": fp, "fn": fn, "vn": vn}

def metriques(m: dict) -> dict:
    """Rappel, précision et F1 à partir de la matrice ; 0 quand la division est impossible."""
    # TP10 · sprint 1 :
    #   rappel = vp / (vp + fn)        la part des pannes que le modèle voit
    #   précision = vp / (vp + fp)     la part des alertes qui sont de vraies pannes
    #   F1 = 2 × rappel × précision / (rappel + précision)
    #   0.0 quand le dénominateur vaut 0 ; chaque valeur arrondie à 3 chiffres
    vp, fp, fn = m["vp"], m["fp"], m["fn"]
    rappel = vp / (vp + fn) if (vp + fn) > 0 else 0.0
    precision = vp / (vp + fp) if (vp + fp) > 0 else 0.0
    f1 = 2 * precision * rappel / (precision + rappel) if (precision + rappel) > 0 else 0.0
    return {
        "rappel": round(rappel, 3),
        "precision": round(precision, 3),
        "f1": round(f1, 3),
    }

def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    """Une panne ratée coûte cout_panne ; une fausse alerte coûte cout_alerte."""
    return m["fn"] * cout_panne + m["fp"] * cout_alerte

def meilleur_seuil(lignes: list[dict]) -> dict:
    """Le seuil de plus faible coût ; à coût égal, le plus haut (moins d'alertes)."""
    # TP10 · sprint 1 : min(lignes, key=...) avec une clé qui trie d'abord par coût, puis par seuil décroissant
    return min(lignes, key=lambda r: (r["cout"], -r["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    """Le seuil qui minimise le coût si les probabilités du modèle sont justes (bien calibrées)."""
    # TP10 · sprint 1 : alerter vaut la peine quand p × cout_panne > (1 - p) × cout_alerte. Résolvez pour p.
    return round(cout_alerte / (cout_alerte + cout_panne), 3)
```

Sortie de `python -m maintai.evaluation` :

```
(.venv) adam@MacBook-Pro-2 maintai-starter-tp10 % python -m maintai.evaluation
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

|                              | Seuil 0,3 (avant) | Meilleur F1   | Le moins cher |
| ---------------------------- | ----------------- | ------------- | ------------- |
| seuil                        | 0,30              | 0,35          | 0,15          |
| rappel / précision           | 0,750 / 0,622     | 0,721 / 0,649 | 0,875 / 0,500 |
| coût pour 1 000 relevés (DH) | 433 000           | 459 500       | 348 500       |

Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?

Parce que le score F1 donne le même poids au rappel et à la précision, comme si une fausse alerte (FP) et une panne ratée (FN) coûtaient la même chose. Or, dans notre atelier, une panne ratée coûte 10 000 DH contre 1 500 DH pour une fausse alerte. Le seuil du meilleur F1 (0,35) laisse passer 38 pannes (459 500 DH), alors que le seuil 0,15 n'en laisse passer que 17 (348 500 DH), soit une économie de 111 000 DH\*\* pour 1 000 relevés.

## 3. Sprint 2 : expliquer le modèle

Sortie de `python -m maintai.explain` :

```
(.venv) adam@MacBook-Pro-2 maintai-starter-tp10 % python -m maintai.explain
Coefficients (effet d'un écart-type sur le logit) : {'temperature_c': 1.37, 'vibration_mm_s': 2.164, 'load_pct': 1.248, 'runtime_hours': 0.718}
Importance par permutation (baisse de l'average precision) : {'temperature_c': 0.171, 'vibration_mm_s': 0.519, 'load_pct': 0.162, 'runtime_hours': 0.055}
Relevé : {'temperature_c': 72.5, 'vibration_mm_s': 6.1, 'load_pct': 85.0, 'runtime_hours': 15000}
  base (relevé moyen) : -3.728
  vibration_mm_s   +3.125
  temperature_c    +1.733
  load_pct         +1.313
  runtime_hours    +0.619
  logit = +3.062  ->  probabilité 0.9553
  le modèle donne : 0.9553
```

L'ordre des variables (coefficients, puis permutation) est-il le même ? Est-il celui que vous attendiez en lisant `maintai/dataset.py` ?

…
Oui, l'ordre est strictement identique pour les deux méthodes : **`vibration_mm_s`** en premier (`2,164` / `0,519`), suivi de **`temperature_c`** (`1,370` / `0,171`), **`load_pct`** (`1,248` / `0,162`) et enfin **`runtime_hours`** (`0,718` / `0,055`). C'est cohérent avec la règle de génération des pannes dans `maintai/dataset.py`, où la vibration est le signal le plus discriminant, suivie de la température, de la charge et de l'ancienneté en heures.

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
def importance_globale(model) -> dict:
    """Le coefficient de chaque variable standardisée : l'effet d'un écart-type sur le logit."""
    # TP10 · sprint 2 : le classifieur est model.named_steps["clf"] ; ses coefficients sont dans clf.coef_[0],
    #   dans l'ordre de FEATURES. Rendre {variable: coefficient arrondi à 3 chiffres}.
    coefs = model.named_steps["clf"].coef_[0]
    return {nom: round(float(c), 3) for nom, c in zip(FEATURES, coefs)}

def contributions(model, releve: dict) -> dict:
    """Valeurs SHAP exactes d'un relevé, sur l'échelle du logit."""
    # TP10 · sprint 2 :
    #   1. z : le relevé standardisé, model.named_steps["scale"].transform(pd.DataFrame([releve])[FEATURES])[0]
    #   2. la contribution de chaque variable : son coefficient × sa valeur standardisée
    #   3. base = clf.intercept_[0] ; logit = base + somme des contributions ; probabilité = 1 / (1 + e^(-logit))
    #   4. rendre {"base": ..., "contributions": {...}, "logit": ..., "probabilite": ...}
    #      contributions triées de la plus forte à la plus faible en valeur absolue ;
    #      base, contributions et logit arrondis à 3 chiffres, probabilité à 4
    scale = model.named_steps["scale"]
    clf = model.named_steps["clf"]

    z = scale.transform(pd.DataFrame([releve])[FEATURES])[0]
    coefs = clf.coef_[0]

    base = float(clf.intercept_[0])
    brutes = {f: float(c * zi) for f, c, zi in zip(FEATURES, coefs, z)}
    contribs = {
        f: round(v, 3)
        for f, v in sorted(brutes.items(), key=lambda kv: abs(kv[1]), reverse=True)
    }

    logit = base + sum(brutes.values())
    proba = 1.0 / (1.0 + math.exp(-logit))

    return {
        "base": round(base, 3),
        "contributions": contribs,
        "logit": round(logit, 3),
        "probabilite": round(proba, 4),
    }


@router.post("/explain", response_model=ExplicationOut)
def explain(reading: SensorReading) -> ExplicationOut:
    """TP10 : la probabilité, et ce que chaque variable y a contribué."""
    # Comme /v1/predict : 503 si le modèle n'est pas chargé (state["predictor"] vaut None).
    # Sinon : contributions(predictor.model, reading.model_dump()), rendue dans un ExplicationOut.
    predictor = state.get("predictor")
    if predictor is None:
        raise HTTPException(
            status_code=503,
            detail="Modèle non chargé : lancez python -m maintai.train",
        )
    return ExplicationOut(**contributions(predictor.model, reading.model_dump()))
```

Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :

````
```json
{
  "base": -3.728,
  "contributions": {
    "vibration_mm_s": 3.125,
    "temperature_c": 1.733,
    "load_pct": 1.313,
    "runtime_hours": 0.619
  },
  "logit": 3.062,
  "probabilite": 0.9553
}
````

Cette machine est en alerte critique avec un risque de panne estimé à **95,5 %**, principalement à cause de sa **vibration anormalement élevée (6,1 mm/s)**, aggravée par une forte température (72,5 °C) et une charge importante (85 %) : il faut la contrôler en priorité.

## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

```python
@pytest.mark.parametrize("variable", FEATURES)
def test_plus_d_usure_ne_fait_jamais_baisser_le_risque(model, variable):
    # Partir de NORMAL, augmenter seulement `variable` de HAUSSES[variable] : la probabilité doit monter.
    hausse = dict(NORMAL)
    hausse[variable] += HAUSSES[variable]
    p_normal = model.predict_proba(pd.DataFrame([NORMAL])[FEATURES])[0, 1]
    p_hausse = model.predict_proba(pd.DataFrame([hausse])[FEATURES])[0, 1]
    assert p_hausse > p_normal


def test_l_ordre_des_champs_ne_change_rien(model):
    # Le même relevé, avec ses champs dans l'ordre inverse : la même probabilité (pytest.approx).
    inverse = dict(reversed(list(NORMAL.items())))
    p1 = model.predict_proba(pd.DataFrame([NORMAL])[FEATURES])[0, 1]
    p2 = model.predict_proba(pd.DataFrame([inverse])[FEATURES])[0, 1]
    assert p1 == pytest.approx(p2)


def test_une_machine_tres_usee_declenche_une_alerte(model):
    # 85 °C, 9 mm/s, 95 % de charge, 19 000 h : la probabilité doit atteindre le seuil de get_settings().
    critique = {
        "temperature_c": 85.0,
        "vibration_mm_s": 9.0,
        "load_pct": 95.0,
        "runtime_hours": 19000.0,
    }
    p = model.predict_proba(pd.DataFrame([critique])[FEATURES])[0, 1]
    assert p >= get_settings().threshold
```

Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :

| Niveau                                                                                   | Fichiers                                                                                             |
| ---------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| données (colonnes attendues, fichier refusé, découpage stratifié)                        | `test_data.py`, `test_monitoring.py`                                                                 |
| modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | `test_train.py`, `test_tracking.py`, `test_evaluation.py`, `test_explain.py`, `test_comportement.py` |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503)                 | `test_api.py`, `test_security.py`, `test_assistant_api.py`, `test_explain_api.py`                    |
| client et interface (le client Python, l'application Streamlit)                          | `test_client.py`, `test_ui.py`, `test_cli.py`                                                        |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM)                    | `test_rag.py`, `test_answer.py`, `test_llm.py`, `test_securite_rag.py`                               |
| livraison (paquet, Docker, CI, fiche du modèle)                                          | `test_package.py`, `test_docker.py`, `test_ci.py`, `test_model_card.py`                              |

La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) : oui.

Le tag `v1.0.0` et l'image publiée sur `ghcr.io` (lien) :

ghcr.io/adamtaf/maintai:v1.0.0

## 5. Décision : l'ADR 009 « le seuil par le coût »

Copiez `docs/adr/000-modele.md` en `docs/adr/009-seuil-par-le-cout.md`. Les coûts retenus, le seuil choisi, ce qu'il coûte et ce qu'il change pour l'atelier (nombre d'alertes, pannes encore ratées).

## 6. Questions de compréhension

1. Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?
   **Non, il n'est pas inutile.** Les classes sont fortement déséquilibrées : sur le jeu de test (1 000 relevés), il n'y a que **136 pannes réelles** (13,6 %) contre 864 relevés normaux (86,4 %).

- La méthode naïve (« jamais de panne ») obtient 0,864 d'exactitude, mais son **rappel est de 0,000** : elle rate 100 % des pannes (136 faux négatifs), ce qui coûte **1 360 000 DH** par 1 000 relevés.
- Le modèle MaintAI au seuil `0,15` obtient aussi 0,864 d'exactitude (les fausses alertes compensent les pannes détectées), mais son **rappel est de 0,875** (119 pannes détectées sur 136, seulement 17 pannes ratées) pour un coût total de **348 500 DH**. L'exactitude est simplement une métrique trompeuse sur un jeu de données déséquilibré.

2. Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?

Le seuil `0,5` n'est optimal que lorsque les deux types d'erreurs (faux négatif et faux positif) ont **le même coût**, ce qui n'est pas le cas ici :

- Une panne ratée (FN) coûte **10 000 DH**, alors qu'une fausse alerte (FP) coûte **1 500 DH** (près de 7 fois moins).
- Le seuil théorique qui minimise l'espérance de coût pour un modèle calibré est :
  $$\frac{c_{\text{alerte}}}{c_{\text{alerte}} + c_{\text{panne}}} = \frac{1\,500}{1\,500 + 10\,000} \approx \mathbf{0,130}$$
- Sur nos données, le seuil mesuré minimal est **`0,15`** (coût : **348 500 DH**, rappel : **0,875**).
- Même à des seuils plus bas que `0,5` comme `0,30` (**433 000 DH**) ou `0,35` (**459 500 DH**), le coût explose déjà par rapport à `0,15`. À `0,5`, le modèle laisserait passer encore plus de pannes à 10 000 DH pièce pour économiser quelques inspections à 1 500 DH.

3. Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?

Parce que notre modèle est une **régression logistique**, qui est **linéaire et additive** dans l'espace du logit :
$$\text{logit}(p) = b + \sum_{i} w_i x_i$$

Chaque variable apporte une contribution indépendante $w_i (x_i - \mu_i)$, donc la somme exacte `base + contributions` retombe toujours sur le logit.

Une **forêt aléatoire** (_Random Forest_) est un ensemble d'arbres de décision :

- Elle n'est **ni linéaire ni additive** (elle modélise des seuils successifs et des interactions complexes entre variables).
- Elle ne produit pas de logit ni de coefficients $w_i$ fixes.
- Pour obtenir une décomposition additive équivalente, il faudrait utiliser une méthode post-hoc dédiée comme **SHAP (TreeSHAP)**.

4. Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?

Le **code** fonctionne toujours correctement (pas de bug de syntaxe, de schéma d'API ou de fonction utilitaire : c'est ce que vérifient les tests unitaires), mais le **comportement du modèle entraîné** a régressé. Les causes les plus probables sont :

- **Données d'entraînement modifiées ou biaisées** (nouveau jeu de données, dérive / _data drift_, capteurs manquants ou valeurs aberrantes).
- **Changement d'hyperparamètres, de prétraitement ou de graine aléatoire** (_seed_) qui a dégradé le rappel sous le seuil minimal (par exemple `< 0,85`), cassé la monotonie/direction attendue d'une variable, ou rendu le modèle trop instable sur des cas invariants ou critiques.
- **Mauvais seuil d'alerte** (par exemple un seuil trop élevé qui fait chuter le rappel sur le jeu de test).

## 7. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?), tag :

CI verte, lien: https://github.com/adamtaf/maintai-tp10

## 8. Ce qui reste flou

Tout est clair.
