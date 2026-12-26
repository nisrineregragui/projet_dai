# MaintAI · Atelier CNC

Application pédagogique de maintenance prédictive. Un serveur FastAPI fournit la page HTML/CSS/JavaScript et les prédictions. Le premier lancement utilise les modèles inclus. Aucune inscription ni clé de service externe requise.

## Démarrer sur Windows

1. Extraire l’archive puis ouvrir **Projet**. Dans la copie de travail nommée maintai, rester dans le dossier contenant Demarrer.cmd. Installer Python 3.13 64 bits si nécessaire.
2. Double-cliquer sur **Demarrer.cmd**. La première installation télécharge les dépendances dans .venv. Garder la console ouverte. La page [Atelier](http://127.0.0.1:8090) s’ouvre automatiquement avec le rôle responsable.
3. Choisir « Cycle courant » puis « Alerte thermique ». Vérifier le résultat et consulter les contributions. Utiliser Ctrl+C pour arrêter le serveur.
4. Si la page demande une clé après déconnexion, ouvrir le fichier local .env et utiliser la valeur de MAINTAI_API_KEY pour l’opérateur ou MAINTAI_ADMIN_KEY pour le responsable. Garder ces valeurs privées. Seul le responsable voit la supervision. En cas de conflit de port, changer MAINTAI_PORT dans .env.

## Installation manuelle

Depuis le dossier qui contient pyproject.toml, avec Python 3.13 et un environnement virtuel activé, exécuter les commandes suivantes. Le mode éditable permet de modifier le code. Le wheel fourni installe uniquement la bibliothèque et les commandes. Garder les fichiers du projet pour les modèles, les données et l’interface.

```powershell
python -m pip install -e .
python -m pytest -q
maintai-predict exemple.json
python start.py
```

Pour le CSV, utiliser les colonnes AI4I originales ou type,air,process,rpm,torque,wear avec un point décimal. L’onglet Historique traite le fichier en mémoire. Le mode CLI accepte aussi maintai-predict data/ai4i2020.csv. L’API [OpenAPI](http://127.0.0.1:8090/docs) permet de tester /v1/predict avec Authorize et la clé opérateur. Le client envoie X-API-Key. Aucun capteur physique n’est connecté.

## Assistant local

Le mode par défaut utilise des règles et un index TF-IDF. Cocher Ollama pour l’extraction JSON et le RAG hybride. Le service local doit être ouvert sur le port 11434. Avec ollama list, vérifier la présence de qwen2.5:1.5b et qwen3-embedding:0.6b. Si nécessaire, installer les modèles avec ollama pull suivi du nom. Sur le PC de développement, les deux modèles sont déjà présents. Exemple de saisie dans l’assistant : « Gamme L, air 302,1 K, procédé 309,8 K, vitesse 1250 tr/min, couple 64 Nm, usure 213 min. » Relire le formulaire avant analyse.

```powershell
python -m ops.retrieval
python -m ops.retrieval --ai
```

## Expériences et données

Le premier entraînement a déjà été fait. Pour consulter l’historique local existant, utiliser mlflow ui --backend-store-uri sqlite:///mlflow.db depuis ce dossier avec le Python qui contient MLflow. Les historiques individuels sont exclus du ZIP. Pour recréer une expérience, arrêter le serveur puis lancer **Suivi.cmd**. Ce script remplace le modèle et les métriques, actualise dvc.lock, enregistre les artefacts dans MLflow et ouvre le service sur http://127.0.0.1:5000. Relancer ensuite le serveur de diagnostic. Si MLflow et DVC ne sont pas déjà disponibles, installer les outils dans un environnement séparé.

```powershell
python -m venv .ops
.\.ops\Scripts\python.exe -m pip install -r requirements-ops.txt
.\Suivi.cmd
```

Les entrées et sorties sont suivies par DVC en mode no_scm avec stockage des petits fichiers dans Git. Utiliser dvc status pour vérifier les empreintes et git log -- data/ai4i2020.csv dvc.lock pour comparer les versions. Pour réentraîner sans suivi, lancer python -m maintai.train. En cas de réentraînement, revoir la fiche modèle si les résultats changent.

## Docker et livraison

Démarrer Docker Desktop en mode conteneurs Linux. Arrêter le lancement Windows avant d’utiliser le même port. Initialiser deux clés avec python start.py --init ou copier .env.example vers .env et remplir les deux clés avec des secrets aléatoires distincts. Aucun secret n’est fourni dans l’archive.

```powershell
docker compose config --quiet
docker compose up --build -d --wait
docker compose ps
```

Ouvrir http://127.0.0.1:8090 et saisir la clé. Pour arrêter, utiliser docker compose down. L’application fonctionne sans Ollama. Pour un service IA conteneurisé, régler OLLAMA_URL=http://ollama:11434 dans .env, lancer docker compose --profile ia up -d puis docker compose exec ollama ollama pull suivi du nom de chaque modèle. Ce profil consomme du stockage supplémentaire.

La racine du ZIP reproduit la structure GitHub, avec Projet et .github/workflows/maintai.yml. Le workflow vérifie les tests, le wheel et la santé du conteneur lors d’une pull request ou d’un push sur master/main. Après validation sur la branche principale, le tag v1.0 déclenche la publication de l’image GHCR. Vérifier les autorisations Packages et Actions du dépôt. Le déploiement SSH est désactivé par défaut. Pour l’activer, préparer sur le serveur /opt/maintai avec docker-compose.yml et .env, l’accès en lecture à GHCR et un proxy HTTPS vers le port local 8090. Renseigner les secrets d’environnement production MAINTAI_TARGET (compte@hôte), MAINTAI_SSH_KEY, MAINTAI_KNOWN_HOSTS et la variable MAINTAI_DEPLOY=true. Vérifier l’URL et transmettre la clé de démonstration séparément. Ne pas exposer directement le port à Internet.

## Dossier de soutenance

- [Étude originale](etude_de_conception_projet.md) · conception initiale avant remplacement du client graphique
- [Rapport, architecture et neuf décisions](docs/RAPPORT.md)
- [Fiche modèle et limites](docs/MODEL_CARD.md)
- [Démo chronométrée](docs/DEMO.md)
- [Résultats détaillés](metrics.json)

Données synthétiques de Stephan Matzka, [AI4I 2020, UCI](https://doi.org/10.24432/C5HS5C), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Le rappel de 83,82 % reste sous le seuil demandé. Le temps affiché estime une marge théorique d’usure. Ne jamais commander une machine à partir de cette démonstration.

## Équipe et rapport de soutenance

- [Répartition des tâches et temps de parole](REPARTITION.md)
- [Rapport de soutenance en PDF](docs/Rapport_MaintAI.pdf)
- [Source LaTeX](docs/Rapport_MaintAI.tex) et [illustration](docs/interface.png)
