# ADR 009 : le seuil d'alerte choisi par le coût

Date : 22/12/2026 · Auteurs : Bouthaina Bouargane

## Contexte
Le chef d'atelier trouve qu'il y a trop de pannes imprévues : au seuil 0,3, MaintAI rate 34 pannes sur 136 dans le jeu de test (rappel 0,750).
Une panne ratée coûte 10 000 DH et une fausse alerte 1 500 DH : le seuil doit être choisi d'après ce que coûtent les erreurs.

## Options étudiées
Mesures de `python -m maintai.evaluation` sur le jeu de test (1 000 relevés, 136 pannes), seuils de 0,05 à 0,95.

| Seuil | Alertes | Pannes vues | Pannes ratées | Fausses alertes | Rappel / précision | Coût (DH) |
|---|---|---|---|---|---|---|
| 0,30 | 164 | 102 | 34 | 62 | 0,750 / 0,622 | 433 000 |
| 0,35 (meilleur F1) | 151 | 98 | 38 | 53 | 0,721 / 0,649 | 459 500 |
| 0,15 (le moins cher) | 238 | 119 | 17 | 119 | 0,875 / 0,500 | 348 500 |

1. Seuil 0,30 : avantages, moins d'alertes ; inconvénients, 34 pannes ratées et 433 000 DH.
2. Seuil 0,35 (meilleur F1 = 0,683) : avantages, le meilleur équilibre entre rappel et précision ; inconvénients, le plus cher des trois (459 500 DH), car le F1 compte une panne ratée et une fausse alerte comme si elles coûtaient pareil.
3. Seuil 0,15 (le moins cher) : avantages, deux fois moins de pannes ratées (17 au lieu de 34) et le coût le plus bas ; inconvénients, une alerte sur deux est fausse (précision 0,500).

## Décision
Seuil 0,15 : c'est le coût le plus bas mesuré, 348 500 DH pour 1 000 relevés, soit 84 500 DH de moins qu'au seuil 0,3.
Il est proche du seuil théorique 1 500 / (1 500 + 10 000) = 0,130.

## Conséquences
- Pour l'atelier : 238 alertes au lieu de 164 pour 1 000 relevés, et 17 pannes ratées au lieu de 34.
- Une alerte sur deux est fausse : il faut prévoir du temps d'inspection pour ces alertes.
- Le seuil dépend des deux coûts : si le prix d'une panne ou d'une fausse alerte change, il faut relancer `python -m maintai.evaluation`.
- Le seuil a été choisi sur le même jeu de test qui sert à le mesurer : le coût réel sera sans doute un peu plus élevé.