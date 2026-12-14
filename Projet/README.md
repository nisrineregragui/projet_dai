# MaintAI — maintenance prédictive CNC

Prototype local. Aucune commande machine. Les scores nécessitent une validation humaine et une évaluation sur site avant toute utilisation opérationnelle.

## Démarrage Windows

Extraire le ZIP puis double-cliquer sur Demarrer.cmd. Python 3.11+ requis (testé sous 3.13). La première installation télécharge les bibliothèques dans .venv. Le simulateur fonctionne sans serveur API. Les curseurs recalculent le diagnostic. L’onglet Historique accepte le CSV UCI ou un CSV avec en-tête type,air,process,rpm,torque,wear (L/M/H, K, K, tr/min, Nm, minutes). Utiliser des nombres décimaux avec point.

## Installation manuelle et commandes

Depuis la racine du projet, dans PowerShell, en environnement virtuel activé

```powershell
python -m pip install -e .
maintai-predict exemple.json
maintai-predict data/ai4i2020.csv > predictions.json
python -m pytest -q
python -m streamlit run ui/app.py --server.address 127.0.0.1
```

Pour réentraîner, arrêter les services puis lancer maintai-train. Cette commande remplace models.joblib et metrics.json. Relancer les services. Charger uniquement des fichiers joblib de confiance.

## API optionnelle

Dans un terminal PowerShell avec le même environnement activé

```powershell
$env:MAINTAI_API_KEY = python -c "import secrets; print(secrets.token_urlsafe(32))"
Start-Process -FilePath python -ArgumentList '-m uvicorn maintai.api:app --host 127.0.0.1' -WindowStyle Hidden -PassThru -OutVariable serveur
python -m streamlit run ui/app.py --server.address 127.0.0.1
```

Choisir API locale dans le simulateur. Pour arrêter, utiliser Ctrl+C pour Streamlit puis Stop-Process -Id $serveur.Id pour le serveur. Documentation interactive sur http://127.0.0.1:8000/docs. Pour envoyer un cycle depuis le même terminal tant que le serveur fonctionne

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/predict -Headers @{'X-API-Key'=$env:MAINTAI_API_KEY} -ContentType application/json -InFile exemple.json
```

## Évaluation et limites

Données synthétiques originales, Stephan Matzka, AI4I 2020 Predictive Maintenance Dataset, UCI Machine Learning Repository, https://doi.org/10.24432/C5HS5C — licence CC BY 4.0 https://creativecommons.org/licenses/by/4.0/

Partition aléatoire stratifiée 80/20, graine 42. Identifiants et étiquettes exclus des entrées. Variables dérivées de puissance, charge et écart thermique. Les voisins de séquence peuvent être corrélés. Ce test ne démontre aucune anticipation temporelle sur une machine nouvelle.

| Indicateur | Modèle | Règles | Objectif |
|---|---:|---:|---:|
| Rappel | 85,29 % | 58,82 % | ≥ 90 % |
| Précision | 84,06 % | 20,20 % | ≥ 80 % |
| F1 macro | 0,959 | 1,000 | ≥ 0,82 |
| MAE théorique | 0,494 min | 0 | ≤ 8 min |
| R² théorique | 0,9999 | 1 | ≥ 0,88 |

- Random Forest, seuil 0,21 choisi sur 20 % de la partie apprentissage sous contrainte de précision, puis réentraînement sur les 8 000 lignes. 10 pannes manquées sur 68 et 11 fausses alertes. Objectif global non atteint. Référence usure > 200 ou couple > 60.
- LightGBM évalué indépendamment sur 65 lignes à mode unique, hors cas simultanés. Seuls 4 exemples RNF au test. Sur tout le CSV, 18 des 19 RNF ont Machine failure à zéro. Le diagnostic affiché uniquement en cas d’alerte peut donc manquer ces cas. Les règles du fichier train.py font mieux sur cette partition.
- CatBoost apprend max(240 − usure, 0), également calculé directement comme référence. La cible dérive de l’entrée. Ces métriques ne valident aucune durée réelle avant panne. Il faudrait des trajectoires par outil et des dates de défaillance observées.
- Les cycles sont saisis, importés ou transmis par POST. Aucun capteur industriel physique n’a été connecté. Les données restent locales.

