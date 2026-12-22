# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** À compléter · **Membres :** À compléter · **Date :** 22/12/2026

## 1. Mise en place (dans `TP/TP10`)

Dernière ligne de `python -m pytest` avant modification :

```text
27 failed, 106 passed, 6 warnings in 57.32s
```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Je prédis que le seuil le moins cher sera inférieur à 0,3, car une panne ratée coûte 10 000 DH, contre 1 500 DH pour une fausse alerte. Un seuil plus bas permettra de détecter davantage de pannes, même si cela augmente le nombre de fausses alertes.

### Fonctions implémentées

```python
def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    vp = fp = fn = vn = 0
    for y, p in zip(y_vrai, proba):
        alerte = p >= seuil
        if alerte and y == 1:
            vp += 1
        elif alerte and y == 0:
            fp += 1
        elif not alerte and y == 1:
            fn += 1
        else:
            vn += 1
    return {"vp": vp, "fp": fp, "fn": fn, "vn": vn}


def metriques(m: dict) -> dict:
    vp, fp, fn = m["vp"], m["fp"], m["fn"]
    rappel = vp / (vp + fn) if vp + fn else 0.0
    precision = vp / (vp + fp) if vp + fp else 0.0
    f1 = 2 * rappel * precision / (rappel + precision) if rappel + precision else 0.0
    return {"rappel": round(rappel, 3), "precision": round(precision, 3), "f1": round(f1, 3)}


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def meilleur_seuil(lignes: list[dict]) -> dict:
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    return cout_alerte / (cout_panne + cout_alerte)
```

### Sortie de `python -m maintai.evaluation`

```text
 seuil   VP   FP   FN   VN  rappel précision     F1   coût (DH)
  0.05  132  229    4  635   0.971     0.366  0.531     383,500
  0.10  125  163   11  701   0.919     0.434  0.590     354,500
  0.15  119  119   17  745   0.875     0.500  0.636     348,500 <-- moins cher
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

| Indicateur | Seuil 0,3 (avant) | Meilleur F1 | Le moins cher |
|---|---:|---:|---:|
| Seuil | 0,30 | 0,35 | 0,15 |
| Rappel / précision | 0,750 / 0,622 | 0,721 / 0,649 | 0,875 / 0,500 |
| F1 | 0,680 | 0,683 | 0,636 |
| Coût pour 1 000 relevés (DH) | 433 000 | 459 500 | 348 500 |

Le F1 ne tient pas compte du coût financier des erreurs. Le seuil 0,35 maximise le F1, tandis que 0,15 minimise le coût. Les pannes ratées passent de 34 à 17 et l'économie atteint 84 500 DH (19,5 %). Notre prédiction est confirmée.

```text
17 failed, 116 passed, 6 warnings in 100.30s (0:01:40)
```

## 3. Sprint 2 : expliquer le modèle

**Prédiction avant exécution :** vibration, température, charge, durée de fonctionnement, en tenant compte des coefficients de génération du risque et de la dispersion des variables.

### Sortie de `python -m maintai.explain`

```text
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

Les deux méthodes donnent le même classement, conforme à la prédiction initiale. La vibration domine, suivie de la température, de la charge et de la durée de fonctionnement. La probabilité reconstruite est identique à celle du modèle.

### Fonctions et route API

```python
def importance_globale(model) -> dict:
    clf = model.named_steps["clf"]
    return {variable: round(float(coef), 3) for variable, coef in zip(FEATURES, clf.coef_[0])}


def contributions(model, releve: dict) -> dict:
    clf = model.named_steps["clf"]
    scale = model.named_steps["scale"]
    z = scale.transform(pd.DataFrame([releve])[FEATURES])[0]
    valeurs = {variable: float(coef * valeur) for variable, coef, valeur in zip(FEATURES, clf.coef_[0], z)}
    base = float(clf.intercept_[0])
    logit = base + sum(valeurs.values())
    probabilite = 1 / (1 + math.exp(-logit))
    valeurs_triees = dict(sorted(valeurs.items(), key=lambda item: abs(item[1]), reverse=True))
    return {"base": round(base, 3),
            "contributions": {variable: round(valeur, 3) for variable, valeur in valeurs_triees.items()},
            "logit": round(logit, 3), "probabilite": round(probabilite, 4)}


@router.post("/explain", response_model=ExplicationOut)
def explain(reading: SensorReading) -> ExplicationOut:
    predictor = state.get("predictor")
    if predictor is None:
        raise HTTPException(status_code=503, detail="Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API")
    result = contributions(predictor.model, reading.model_dump())
    return ExplicationOut(**result)
```

### Relevé à envoyer dans Swagger (`POST /v1/explain`)

```json
{"temperature_c": 72.5, "vibration_mm_s": 6.1, "load_pct": 85, "runtime_hours": 15000}
```

Réponse attendue d'après la sortie réelle du modèle (test manuel Swagger à confirmer) :

```json
{"base": -3.728, "contributions": {"vibration_mm_s": 3.125, "temperature_c": 1.733, "load_pct": 1.313, "runtime_hours": 0.619}, "logit": 3.062, "probabilite": 0.9553}
```

**Au chef d'équipe :** Le modèle estime un risque de panne de 95,53 %, principalement associé à la vibration élevée ; une inspection préventive est recommandée. Cette explication ne démontre pas une causalité physique.

```text
10 passed, 4 warnings in 17.44s
10 failed, 123 passed, 6 warnings in 34.18s
```

## 4. Sprint 3 : tester le comportement, documenter, livrer

### Tests de comportement

```python
@pytest.mark.parametrize("variable", FEATURES)
def test_plus_d_usure_ne_fait_jamais_baisser_le_risque(model, variable):
    releve = NORMAL.copy()
    risque_initial = proba(model, releve)
    releve[variable] += HAUSSES[variable]
    risque_apres = proba(model, releve)
    assert risque_apres > risque_initial


def test_l_ordre_des_champs_ne_change_rien(model):
    releve_normal = NORMAL.copy()
    releve_inverse = dict(reversed(list(releve_normal.items())))
    assert proba(model, releve_normal) == pytest.approx(proba(model, releve_inverse))


def test_une_machine_tres_usee_declenche_une_alerte(model):
    releve_use = {"temperature_c": 85.0, "vibration_mm_s": 9.0,
                  "load_pct": 95.0, "runtime_hours": 19000}
    risque = proba(model, releve_use)
    assert risque >= get_settings().threshold
```

### Classement des tests

| Niveau | Fichiers |
|---|---|
| Données | `test_data.py` |
| Modèle | `test_train.py`, `test_evaluation.py`, `test_comportement.py`, `test_explain.py` |
| API | `test_api.py`, `test_explain_api.py`, `test_assistant_api.py`, `test_security.py`, `test_monitoring.py` |
| Client et interface | `test_client.py`, `test_ui.py`, `test_cli.py` |
| RAG et LLM | `test_rag.py`, `test_answer.py`, `test_llm.py`, `test_securite_rag.py`, `test_assistant_api.py` |
| Livraison | `test_package.py`, `test_docker.py`, `test_ci.py`, `test_model_card.py`, `test_tracking.py` |

Classement proposé selon les noms et les tests observés.

La fiche `docs/model_card.md` est remplie : **oui**, les tests passent.

```text
133 passed, 6 warnings in 33.01s
```

Tag `v1.0.0` et lien de l'image `ghcr.io` : à compléter après publication.

## 5. Décision : l'ADR 009 « le seuil par le coût »

Fichier prévu : `docs/adr/009-seuil-par-le-cout.md` (présence à vérifier avant le commit).

Une panne ratée coûte 10 000 DH et une fausse alerte 1 500 DH. Le seuil théorique est de 0,1304 ; le seuil empirique retenu est de 0,15. Le coût passe de 433 000 à 348 500 DH, soit 84 500 DH d'économie (19,5 %). Les alertes passent de 164 à 238, les pannes ratées de 34 à 17 et le rappel de 75 % à 87,5 %.

## 6. Questions de compréhension

**1. Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?**

Non. L'exactitude seule est insuffisante en présence de classes déséquilibrées. La baseline ne détecte aucune panne, alors que MaintAI en détecte 119 sur 136 (rappel de 87,5 %). Le coût diminue de 1 360 000 DH à 348 500 DH.

**2. Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?**

Le seuil 0,5 produit 58 pannes ratées et 28 fausses alertes, soit 622 000 DH. Le seuil 0,15 produit 17 pannes ratées et 119 fausses alertes, soit 348 500 DH. L'économie est de 273 500 DH, environ 44 %. Le seuil doit tenir compte du coût des erreurs.

**3. Pourquoi base + contributions = logit ne fonctionnerait-il pas tel quel pour une forêt aléatoire ?**

La régression logistique calcule une combinaison linéaire des variables standardisées. Une forêt aléatoire utilise plusieurs arbres avec des seuils et des interactions non linéaires. Elle ne possède pas de coefficient unique par variable. Une méthode adaptée comme TreeSHAP peut être utilisée.

**4. Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?**

Le code peut être correct mais le modèle appris a changé, par exemple à cause des données ou des hyperparamètres. Il peut avoir perdu en qualité ou appris une relation contraire aux attentes métier. Les tests de comportement détectent cette régression avant le déploiement.

## 7. Le rendu Git

- Branche prévue : `*main*.
- Dépôt : https://github.com/nisrineregragui/projet_dai
- Commits : à compléter après commit.
- Pull request : à compléter après création.
- CI distante : à vérifier.
- Tag `v1.0.0` : à confirmer après publication.
- Image Docker : lien à compléter après publication sur `ghcr.io`.

## 8. Ce qui reste flou
