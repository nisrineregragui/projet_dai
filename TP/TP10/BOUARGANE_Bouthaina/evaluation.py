"""Évaluer le modèle au-delà de l'exactitude : matrice de confusion, rappel, précision, F1, et coût de chaque seuil.

Usage : python -m maintai.evaluation
        python -m maintai.evaluation --cout-panne 10000 --cout-alerte 1500
"""
import argparse
import json
import sys

import joblib

from maintai.config import get_settings
from maintai.data import load_data, split

SEUILS = [round(0.05 * i, 2) for i in range(1, 20)]      # 0,05 ; 0,10 ; ... ; 0,95


def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    """Les quatre cases : vrais positifs, faux positifs, faux négatifs, vrais négatifs."""
    # les quatre compteurs commencent à zéro
    vp = fp = fn = vn = 0
    # on parcourt chaque relevé : y = la réalité, p = la probabilité du modèle
    for y, p in zip(y_vrai, proba):
        # il y a une alerte quand la probabilité atteint le seuil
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
    # nombre de vraies pannes et nombre d'alertes
    pannes = m["vp"] + m["fn"]
    alertes = m["vp"] + m["fp"]
    # 0.0 quand la division est impossible
    rappel = m["vp"] / pannes if pannes else 0.0
    precision = m["vp"] / alertes if alertes else 0.0
    # F1 : moyenne harmonique du rappel et de la précision
    somme = rappel + precision
    f1 = 2 * rappel * precision / somme if somme else 0.0
    # chaque valeur est arrondie à 3 chiffres
    return {"rappel": round(rappel, 3), "precision": round(precision, 3), "f1": round(f1, 3)}


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    """Une panne ratée coûte cout_panne ; une fausse alerte coûte cout_alerte."""
    # pannes ratées × leur coût + fausses alertes × leur coût
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def balayer(y_vrai, proba, cout_panne: float, cout_alerte: float, seuils=SEUILS) -> list[dict]:
    """Une ligne par seuil : la matrice, les métriques et le coût."""
    lignes = []
    for s in seuils:
        m = matrice_confusion(y_vrai, proba, s)
        lignes.append({"seuil": s, **m, **metriques(m), "cout": cout(m, cout_panne, cout_alerte)})
    return lignes


def meilleur_seuil(lignes: list[dict]) -> dict:
    """Le seuil de plus faible coût ; à coût égal, le plus haut (moins d'alertes)."""
    # TP10 · sprint 1 : min(lignes, key=...) avec une clé qui trie d'abord par coût, puis par seuil décroissant
    # le plus petit coût d'abord ; à coût égal, le signe moins choisit le seuil le plus haut
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    """Le seuil qui minimise le coût si les probabilités du modèle sont justes (bien calibrées)."""
    # TP10 · sprint 1 : alerter vaut la peine quand p × cout_panne > (1 - p) × cout_alerte. Résolvez pour p.
    # p × cout_panne > (1 - p) × cout_alerte, résolu pour p
    return cout_alerte / (cout_alerte + cout_panne)


def main(argv: list[str] | None = None) -> dict:
    p = argparse.ArgumentParser(prog="python -m maintai.evaluation")
    p.add_argument("--cout-panne", type=float, default=10000, help="coût d'une panne ratée (dirhams)")
    p.add_argument("--cout-alerte", type=float, default=1500, help="coût d'une fausse alerte (dirhams)")
    args = p.parse_args(sys.argv[1:] if argv is None else argv)
    s = get_settings()
    model = joblib.load(s.model_path)
    _, X_test, _, y_test = split(load_data(s.data_path))
    proba = model.predict_proba(X_test)[:, 1]
    lignes = balayer(list(y_test), list(proba), args.cout_panne, args.cout_alerte)
    meilleur = meilleur_seuil(lignes)
    print(f"{'seuil':>6} {'VP':>4} {'FP':>4} {'FN':>4} {'VN':>4} {'rappel':>7} {'précision':>9} {'F1':>6} {'coût (DH)':>11}")
    for ligne in lignes:
        marque = "  <- le moins cher" if ligne is meilleur else ""
        print(f"{ligne['seuil']:6.2f} {ligne['vp']:4d} {ligne['fp']:4d} {ligne['fn']:4d} {ligne['vn']:4d} "
              f"{ligne['rappel']:7.3f} {ligne['precision']:9.3f} {ligne['f1']:6.3f} {ligne['cout']:11,.0f}{marque}")
    theorie = seuil_theorique(args.cout_panne, args.cout_alerte)
    print(f"Seuil théorique : {theorie:.3f} ; seuil mesuré le moins cher : {meilleur['seuil']:.2f}")
    print(f"Pour l'adopter : python -m maintai.train --threshold {meilleur['seuil']}")
    resultat = {"cout_panne": args.cout_panne, "cout_alerte": args.cout_alerte, "seuil_theorique": round(theorie, 3),
                "meilleur": meilleur, "lignes": lignes}
    (s.models_dir / "evaluation.json").write_text(json.dumps(resultat, indent=2), encoding="utf-8")
    return resultat


if __name__ == "__main__":
    main()
