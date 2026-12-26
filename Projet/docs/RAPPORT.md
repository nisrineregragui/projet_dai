# MaintAI · Rapport de projet

## Problème et architecture

Le technicien d’un atelier CNC veut identifier un cycle inhabituel, lire les mesures qui influencent le résultat et consulter une fiche avant de décider d’une vérification. Le prototype fonctionne sur PC avec un seul serveur.

```mermaid
flowchart TD
 Web[Interface HTML CSS JavaScript] --> API[FastAPI et Pydantic]
 CSV[CSV ou JSON] --> CLI[Commande Python]
 CLI --> ML
 API --> ML[Calcul des variables]
 ML --> RF[Random Forest et explication]
 ML --> LG[LightGBM]
 ML --> CB[CatBoost]
 API --> R[Recherche et extraction]
 R --> D[7 fiches locales]
 R --> O[Ollama facultatif]
 API --> S[Latence et dérive]
 DVC[DVC et données] --> Train[Entraînement]
 Train --> M[MLflow]
 Train --> ML
 Git[GitHub Actions] --> Docker[Image et déploiement conditionnel]
```

Le client appelle une API JSON. POST /v1/predict et /v1/explain partagent le même moteur. Le formulaire fait valider les propositions extraites avant calcul. Le serveur renvoie 200 en cas de succès, 401 si la clé est invalide, 403 si le rôle ne suffit pas, 422 si le contenu est invalide, 413 si le fichier est trop grand, 429 en cas d’abus et 503 si un service requis est indisponible.

## Comparaison aux objectifs

| Mesure | Modèle | Référence | Critère | Lecture |
|---|---:|---:|---:|---|
| Rappel | 83,82 % | 58,82 % | ≥ 90 % | insuffisant |
| Précision | 93,44 % | 20,20 % | ≥ 80 % | atteint |
| F1 macro | 0,959 | 1 | ≥ 0,82 | atteint sur modes uniques |
| MAE en min | 0,494 | 0 | ≤ 8 | cible théorique |
| R² | 0,9999 | 1 | ≥ 0,88 | cible théorique |

La règle binaire déclenche au-dessus de 200 minutes ou 60 Nm. Les règles de diagnostic testent successivement dissipation, puissance, surcharge et usure puis attribuent RNF par défaut. Le temps de référence vient directement de la formule. La [fiche modèle](MODEL_CARD.md) explique les limites et le découpage. Les modèles complexes n’améliorent pas systématiquement les règles.

## Décisions d’architecture (ADR)

1. **Interface.** Un écran web adaptatif et une API de même origine évitent un serveur frontal supplémentaire. Le code HTML, CSS et JavaScript remplace Streamlit.
2. **Validation.** Un schéma de cycle partagé limite les divergences entre CSV, CLI et API. Les températures sont exprimées en K.
3. **Modèles.** Trois cibles, trois estimateurs. Le diagnostic n’est qu’une hypothèse. La formule d’usure reste affichée pour comparaison.
4. **Traçabilité.** Le petit CSV est livré avec Git. DVC enregistre les empreintes du jeu et des sorties dans dvc.lock sans serveur de données. MLflow archive paramètres, code, modèle et mesures. Ce choix permet une démonstration hors ligne.
5. **Déploiement.** Un conteneur sert l’API et le navigateur. Ollama peut être externe au conteneur ou lancé par profil. Les clés restent sur la machine destinataire.
6. **Surveillance.** Un indicateur de latence p95 et un décalage de moyenne suffisent pour une démonstration mono-processus. Les séries ne persistent pas.
7. **Extraction.** Les règles locales fonctionnent hors ligne. Un LLM facultatif renvoie une structure JSON. Les champs absents restent vides. Un modèle peut confondre les unités ou affecter une valeur au mauvais champ. Toujours relire.
8. **RAG extractif.** Rechercher deux passages par TF-IDF, éventuellement enrichis avec des embeddings. Le LLM sélectionne une source parmi les candidats, le serveur vérifie son identifiant et cite le texte exact. Les fiches sont des synthèses pédagogiques du projet, sans valeur de notice fabricant. Sur sept requêtes de contrôle, hit@1 = 6/7 et hit@2 = 7/7 avec ou sans embeddings. La requête sur l’usure place OSF devant TWF. Ce test porte sur la recherche, sans garantir une réponse correcte. Le filtre de mots n’empêche pas toutes les injections. Aucun outil de commande n’est exposé au LLM.
9. **Seuil.** Hypothèse pédagogique à faire confirmer par l’atelier, une panne manquée coûte dix fois une fausse alerte. Minimiser 10 × FN + FP sous précision ≥ 80 % sur validation, puis départager par le plus petit nombre de FN. Seuil 55/180, validation 6 FN et 4 FP, coût 64. Sur test, coût 114 contre 438 pour la règle. Le précédent seuil 0,21 donnait 10 FN et 11 FP, coût 111 sur ce même test. La nouvelle règle de sélection est reproductible, mais sa performance de test ne s’améliore pas sur ce critère. Revoir les variables, le poids des erreurs avec le métier et valider sur des données nouvelles.

## Coût et risques

Le diagnostic standard nécessite un passage des trois modèles sur CPU et aucun appel LLM. Une question avec Ollama nécessite un calcul d’embedding de la question, un autre sur les fiches au premier usage et une génération. Une extraction avec Ollama utilise une génération. Aucun service IA payant n’est requis. Temps de calcul, mémoire, énergie, stockage et hébergement restent à charge. La supervision fournit une mesure locale de latence. Le corpus et l’index sont petits et statiques.

| Audit de sécurité M7 | Preuve ou limite |
|---|---|
| Authentification et rôles | Deux clés distinctes, contrôle de /v1/monitor et test_access. Une clé par rôle dans cette démonstration mono-client, prévoir rotation et identités individuelles en production. |
| Secrets | .env exclu du dépôt et du build. Clé de démonstration transmise séparément. La session du navigateur conserve la clé jusqu’à la déconnexion. |
| Entrées et abus | Cycle, limite de 500 caractères, CSV limité à 2 Mo et 10 000 lignes, quota en mémoire. Compléter par une limite de corps au proxy en production. |
| Données | Mesures synthétiques, pas de journal des textes. Ollama doit pointer vers un service maîtrisé. |
| Dépendances | Dépendances directes épinglées, empreinte du modèle vérifiée. Une empreinte ne protège pas si un tiers peut modifier également les métriques. N’ouvrir que des artefacts de confiance. |
| Risques humains | Risque de fausse assurance, de fausse alerte, d’usure mal estimée et de manipulation des relevés. Décision humaine et mesure réelle à vérifier. |

## Préparation de la soutenance

| Séance | À montrer |
|---|---|
| 1 et 2 | Décision du technicien, cycle de vie, risques, critères dans l’étude |
| 3 | Variables, découpage, entraînement et règles dans maintai/train.py |
| 4 et 5 | Git, contrat OpenAPI, rôle opérateur et tests d’erreur |
| 6 | Client web, CLI, wheel et pyproject.toml |
| 7 | dvc.lock, historique MLflow, ADR 3 et 4 |
| 8 | Dockerfile, Compose et .env.example |
| 9 | Workflow GitHub, image, supervision et dérive |
| 10 et 11 | Extraction, embeddings, hit@k, faux LLM, RAG et sources |
| 12 | Explication, tests, ADR 9 et fiche modèle |

Les consignes de référence figurent dans le [cours de séance 12](https://drive.google.com/file/d/1wv3v56Jc0w63SS1xKm_AG_Jy3W051MjK/view) et le [polycopié](https://drive.google.com/file/d/1SmEA2zPspn1T6R1CxuarGYVChGURJwXs/view).
