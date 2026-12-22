# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** G2  ·  **Membres :** Bouthaina Bouargane  ·  **Date :** 22/12/2026  ·  **Heure :** 18:08

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP10.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP10`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
=============== 27 failed, 106 passed, 4 warnings in 50.87s ================
```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

Je pense que le seuil le moins cher sera plus bas que 0,3. Une panne ratée coûte 10 000 DH et une fausse alerte 1 500 DH, donc rater une panne coûte presque 7 fois plus cher. Il vaut mieux baisser le seuil pour voir plus de pannes, même si on reçoit plus de fausses alertes.

Vos fonctions `matrice_confusion`, `metriques`, `cout`, `meilleur_seuil` et `seuil_theorique` :

```python
def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    """Les quatre cases : vrais positifs, faux positifs, faux négatifs, vrais négatifs."""
    vp = fp = fn = vn = 0
    for y, p in zip(y_vrai, proba):
        alerte = p >= seuil
        if alerte and y == 1:
            vp += 1  # alerte et vraie panne
        elif alerte:
            fp += 1  # alerte sans panne : fausse alerte
        elif y == 1:
            fn += 1  # pas d'alerte mais panne : panne ratée
        else:
            vn += 1  # pas d'alerte et pas de panne
    return {"vp": vp, "fp": fp, "fn": fn, "vn": vn}


def metriques(m: dict) -> dict:
    """Rappel, précision et F1 à partir de la matrice ; 0 quand la division est impossible."""
    pannes = m["vp"] + m["fn"]
    alertes = m["vp"] + m["fp"]
    rappel = m["vp"] / pannes if pannes else 0.0
    precision = m["vp"] / alertes if alertes else 0.0
    somme = rappel + precision
    f1 = 2 * rappel * precision / somme if somme else 0.0
    return {"rappel": round(rappel, 3), "precision": round(precision, 3), "f1": round(f1, 3)}


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    """Une panne ratée coûte cout_panne ; une fausse alerte coûte cout_alerte."""
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def meilleur_seuil(lignes: list[dict]) -> dict:
    """Le seuil de plus faible coût ; à coût égal, le plus haut (moins d'alertes)."""
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    """Le seuil qui minimise le coût si les probabilités du modèle sont justes (bien calibrées)."""
    return cout_alerte / (cout_alerte + cout_panne)
```

Sortie de `python -m maintai.evaluation` :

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

| | Seuil 0,3 (avant) | Meilleur F1 | Le moins cher |
|---|---|---|---|
| seuil | 0,30 | 0,35 (F1 = 0,683) | 0,15 |
| rappel / précision | 0,750 / 0,622 | 0,721 / 0,649 | 0,875 / 0,500 |
| coût pour 1 000 relevés (DH) | 433 000 | 459 500 | 348 500 |

Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?

Le F1 compte une panne ratée et une fausse alerte comme si elles coûtaient pareil, alors qu'ici une panne ratée coûte 10 000 DH et une fausse alerte 1 500 DH, soit presque 7 fois moins. Au seuil 0,35 (meilleur F1), il y a 38 pannes ratées et 53 fausses alertes : 380 000 + 79 500 = 459 500 DH. Au seuil 0,15, il n'y a plus que 17 pannes ratées pour 119 fausses alertes : 170 000 + 178 500 = 348 500 DH. On paie 66 fausses alertes de plus (99 000 DH) pour éviter 21 pannes (210 000 DH), soit 111 000 DH de moins. Le seuil mesuré (0,15) est proche du seuil théorique (0,130), ce qui montre que les probabilités du modèle sont assez justes.

## 3. Sprint 2 : expliquer le modèle

Sortie de `python -m maintai.explain` :

```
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

Je m'attends à l'ordre vibration, température, charge, heures de fonctionnement. Dans `maintai/dataset.py`, le risque vaut 0,08 × (température − 60) + 0,6 × (vibration − 3) + 0,03 × (charge − 60) + 0,00008 × (heures − 10 000). Le modèle compte l'effet d'un écart-type, donc il faut multiplier chaque coefficient par l'écart-type de la variable : vibration 0,6 × 2,1 ≈ 1,27 ; température 0,08 × 10 = 0,8 ; charge 0,03 × 23 ≈ 0,69 ; heures 0,00008 × 5 774 ≈ 0,46.

Résultat : l'ordre est le même avec les coefficients et avec la permutation : vibration (2,164 et 0,519), température (1,37 et 0,171), charge (1,248 et 0,162), heures (0,718 et 0,055). C'est bien l'ordre que j'attendais. La température et la charge sont proches, comme dans mon calcul. La permutation montre en plus que la vibration compte trois fois plus que la température pour trouver les pannes.

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
# maintai/explain.py

def importance_globale(model) -> dict:
    """Le coefficient de chaque variable standardisée : l'effet d'un écart-type sur le logit."""
    # le classifieur est la 2e étape du pipeline
    clf = model.named_steps["clf"]
    # un coefficient par variable, dans l'ordre de FEATURES, arrondi à 3 chiffres
    return {f: round(float(c), 3) for f, c in zip(FEATURES, clf.coef_[0])}


def contributions(model, releve: dict) -> dict:
    """Valeurs SHAP exactes d'un relevé, sur l'échelle du logit."""
    clf = model.named_steps["clf"]
    # 1. le relevé standardisé par le scale du modèle, dans l'ordre de FEATURES
    z = model.named_steps["scale"].transform(pd.DataFrame([releve])[FEATURES])[0]
    # 2. contribution = coefficient × valeur standardisée
    contrib = {f: float(c * v) for f, c, v in zip(FEATURES, clf.coef_[0], z)}
    # triées de la plus forte à la plus faible, en valeur absolue
    contrib = dict(sorted(contrib.items(), key=lambda kv: abs(kv[1]), reverse=True))
    # 3. base = l'intercept ; logit = base + somme ; probabilité = sigmoïde du logit
    base = float(clf.intercept_[0])
    logit = base + sum(contrib.values())
    probabilite = 1 / (1 + math.exp(-logit))
    # 4. le résultat arrondi : 3 chiffres, et 4 pour la probabilité
    return {"base": round(base, 3), "contributions": {f: round(v, 3) for f, v in contrib.items()},
            "logit": round(logit, 3), "probabilite": round(probabilite, 4)}


# maintai/api/main.py

@router.post("/explain", response_model=ExplicationOut)
def explain(reading: SensorReading) -> ExplicationOut:
    """TP10 : la probabilité, et ce que chaque variable y a contribué."""
    predictor = state.get("predictor")
    # comme /v1/predict : 503 si le modèle n'est pas chargé
    if predictor is None:
        raise HTTPException(
            status_code=503,
            detail="Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API",
        )
    # les contributions du relevé, rendues dans un ExplicationOut
    return ExplicationOut(**contributions(predictor.model, reading.model_dump()))

```

Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :

```
POST /v1/explain  (en-tête x-api-key)
{"temperature_c": 68, "vibration_mm_s": 4.5, "load_pct": 70, "runtime_hours": 12000}

Code 200
{
  "probabilite": 0.4144,
  "base": -3.728,
  "contributions": {
    "vibration_mm_s": 1.506,
    "temperature_c": 1.116,
    "load_pct": 0.514,
    "runtime_hours": 0.246
  }
}
```

Cette machine a 41 % de risque de panne, au-dessus de notre seuil de 15 %, donc elle déclenche une alerte : c'est surtout sa vibration (4,5 mm/s) puis sa température (68 °C) qui font monter le risque, il faut donc contrôler en priorité la vibration.

## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

```python
@pytest.mark.parametrize("variable", FEATURES)
def test_plus_d_usure_ne_fait_jamais_baisser_le_risque(model, variable):
    # on part d'une machine normale et on augmente une seule variable
    plus_use = dict(NORMAL)
    plus_use[variable] = NORMAL[variable] + HAUSSES[variable]
    # la probabilité de panne doit monter
    assert proba(model, plus_use) > proba(model, NORMAL)


def test_l_ordre_des_champs_ne_change_rien(model):
    # les mêmes champs, dans l'ordre inverse
    inverse = dict(reversed(list(NORMAL.items())))
    # la probabilité ne doit pas changer
    assert proba(model, inverse) == pytest.approx(proba(model, NORMAL))


def test_une_machine_tres_usee_declenche_une_alerte(model):
    # 85 °C, 9 mm/s, 95 % de charge, 19 000 h
    tres_usee = {"temperature_c": 85.0, "vibration_mm_s": 9.0, "load_pct": 95.0, "runtime_hours": 19000}
    # la probabilité doit atteindre le seuil choisi (0,15)
    assert proba(model, tres_usee) >= get_settings().threshold
```

Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :

| Niveau | Fichiers |
|---|---|
| données (colonnes attendues, fichier refusé, découpage stratifié) | `test_data.py` |
| modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | `test_train.py`, `test_evaluation.py`, `test_comportement.py`, `test_explain.py`, `test_tracking.py` |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503) | `test_api.py`, `test_security.py`, `test_explain_api.py`, `test_assistant_api.py` |
| client et interface (le client Python, l'application Streamlit) | `test_client.py`, `test_ui.py`, `test_cli.py` |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM) | `test_rag.py`, `test_answer.py`, `test_llm.py`, `test_securite_rag.py`, `test_assistant_api.py` |
| livraison (paquet, Docker, CI, fiche du modèle) | `test_package.py`, `test_docker.py`, `test_ci.py`, `test_model_card.py`, `test_monitoring.py` |

La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) : oui (5 passed ; `python -m pytest` : 133 passed, 4 warnings in 45.00s).

Le tag `v1.0.0` et l'image publiée sur `ghcr.io` (lien) :

Pas de tag `v1.0.0` ni d'image publiée sur `ghcr.io` : le TP10 est rendu dans le dépôt de classe `projet_dai`, sans pull request, comme les TP précédents. La version 1.0.0 est dans `maintai/__init__.py` (`uv pip install -e .` → `maintai==1.0.0`).

## 5. Décision : l'ADR 009 « le seuil par le coût »

Copiez `docs/adr/000-modele.md` en `docs/adr/009-seuil-par-le-cout.md`. Les coûts retenus, le seuil choisi, ce qu'il coûte et ce qu'il change pour l'atelier (nombre d'alertes, pannes encore ratées).

L'ADR 009 est écrit dans `docs/adr/000-modele.md`. Coûts retenus : 10 000 DH pour une panne ratée, 1 500 DH pour une fausse alerte. Seuil choisi : 0,15 (seuil théorique 0,130). Pour 1 000 relevés, il coûte 348 500 DH au lieu de 433 000 DH au seuil 0,3. Pour l'atelier : 238 alertes au lieu de 164, et 17 pannes ratées au lieu de 34 ; une alerte sur deux est fausse (précision 0,500).

## 6. Questions de compréhension

1. Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?
Non. L'exactitude trompe parce que 86,4 % des relevés ne sont pas des pannes : « jamais de panne » obtient 0,864 sans voir une seule panne (rappel 0). Au seuil 0,15, le modèle voit 119 pannes sur 136 (rappel 0,875). Il perd en exactitude parce qu'il donne plus de fausses alertes, mais c'est le choix voulu, car une panne ratée coûte bien plus cher.

2. Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?
Le milieu n'aurait de sens que si les deux erreurs coûtaient pareil. Au seuil 0,5, le modèle rate 58 pannes sur 136 (rappel 0,574) et coûte 622 000 DH pour 1 000 relevés. Au seuil 0,15, il n'en rate que 17 et coûte 348 500 DH, soit 273 500 DH de moins.

3. Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?
La régression logistique additionne les variables sur l'échelle du logit : chaque variable a un seul coefficient, donc sa contribution vaut coefficient × valeur standardisée. Une forêt aléatoire n'a pas de coefficients : elle fait des découpages successifs, et l'effet d'une variable dépend de la valeur des autres. Il faut alors calculer les valeurs SHAP avec un algorithme adapté aux arbres, et non avec coefficient × valeur.

4. Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?
Le code est correct, mais le modèle appris a changé : les tests unitaires vérifient les fonctions, pas ce que le modèle a appris. Les données ont probablement changé (autre graine, données réelles, erreur ou dérive dans les données), et le nouveau modèle a appris une mauvaise direction ou est passé sous la qualité minimale.

## 7. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?), tag :

Dépôt de classe : https://github.com/nisrineregragui/projet_dai, branche `master`, dossier `TP/TP10/BOUARGANE_Bouthaina`. Commit `72da44f` « TP10 : Bouthaina Bouargane » (5 fichiers : `COMPTE_RENDU.md`, `000-modele.md`, `evaluation.py`, `explain.py`, `test_comportement.py`), poussé avec `git push` (18326c4..72da44f). Pas de pull request ni de tag. Tests en local avant le rendu : `133 passed`, et `ruff check maintai tests` : All checks passed!

## 8. Ce qui reste flou

Le seuil 0,15 a été choisi et mesuré sur le même jeu de test : je ne sais pas encore comment choisir un seuil sur un jeu de validation séparé. Je ne sais pas non plus comment on calcule les valeurs SHAP pour une forêt aléatoire.
