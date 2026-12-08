# TP8 – Un LLM dans MaintAI et la recherche par le sens

**Étudiante :** ARRAS Wissal  
**Groupe :** G2  
**Date :** 08/12/2026   17:50
**Projet :** MaintAI – TP8, Partie 1

## 1. Présentation

Ce TP consiste à intégrer un modèle de langage (LLM) dans l'application MaintAI afin d'extraire des incidents à partir des messages des techniciens et de mettre en place une recherche sémantique (RAG) dans la documentation technique.

Deux fonctionnalités principales sont étudiées :

- **Extraction d'incidents :** utiliser un LLM avec Pydantic pour générer et valider des données structurées.
- **Recherche sémantique :** utiliser des embeddings et la similarité cosinus pour retrouver les passages pertinents dans la documentation.

## 2. Environnement de travail

**Système :** Windows  
**Terminal :** PowerShell  
**Environnement Python :** `.venv`

Chemin du projet :

```powershell
C:\Users\user\Downloads\Session10-tp8 (1)\maintai-starter-tp8
```

### Technologies utilisées

| Technologie | Utilisation |
|---|---|
| Python | Développement |
| Ollama | Exécution locale des modèles |
| Qwen 2.5 7B | Extraction des incidents |
| Qwen3 Embedding 0.6B | Génération des embeddings |
| Pydantic | Validation des données |
| NumPy | Calcul de similarité cosinus |
| Pytest | Tests unitaires |
| Git / GitHub | Gestion du code et collaboration |

## 3. Sprint 1 – Extraction et validation des incidents

L'objectif est de transformer les messages des techniciens en incidents structurés au format JSON.

La classe `Incident` utilise Pydantic pour imposer les règles suivantes :

- `machine` : nom de la machine.
- `symptome` : valeur parmi surchauffe, vibration, bruit, fuite, arrêt ou autre.
- `urgence` : entier compris entre 1 et 3.
- `temperature_c` : température facultative comprise entre -20 et 150 °C.

La fonction `extraire_incident()` demande au LLM de produire un JSON, puis vérifie sa conformité avec le modèle Pydantic. En cas d'erreur, elle transmet le message de validation au LLM pour une seconde tentative.

Cette approche permet de limiter les réponses mal structurées et de mieux contrôler les données extraites.

## 4. Sprint 2 – Recherche sémantique (RAG)

L'objectif est de retrouver les passages les plus pertinents de la documentation MaintAI à partir d'une question en langage naturel.

Deux fonctions sont développées :

- `decouper()` : divise les documents en morceaux de taille définie avec un chevauchement.
- `chercher()` : calcule les embeddings de la question, puis utilise la similarité cosinus pour classer les morceaux.

Deux configurations sont comparées :

| Configuration | Nombre de morceaux | hit@1 | hit@3 |
|---|---:|---:|---:|
| 30 mots / chevauchement 5 | 98 | 0.67 | 0.80 |
| 150 mots / chevauchement 30 | 22 | 0.67 | 0.87 |

La configuration de 150 mots avec un chevauchement de 30 mots est retenue, car elle offre un meilleur résultat en hit@3 et réduit le temps d'indexation.

## 5. Décision technique – ADR 007

Le choix retenu est d'utiliser des morceaux de 150 mots avec un chevauchement de 30 mots.

Cette configuration permet de conserver davantage de contexte dans chaque morceau, d'améliorer le rappel des résultats et de réduire le nombre de vecteurs à calculer.

Une amélioration future serait de découper les documents en respectant les paragraphes et les titres Markdown.

## 6. Questions de compréhension

Les notions principales étudiées durant ce TP sont :

- L'injection de dépendances pour faciliter les tests et éviter de dépendre directement d'un serveur Ollama.
- La différence entre la validation technique d'un JSON et la pertinence métier de son contenu.
- L'importance d'utiliser le même modèle d'embedding pour les documents et les questions.
- L'interprétation des scores de similarité cosinus en fonction du modèle et des résultats observés.

## 7. Conclusion

Ce TP a permis de mettre en pratique l'intégration d'un LLM dans une application métier, la validation de données structurées avec Pydantic et la recherche sémantique basée sur les embeddings.

Il montre également l'importance de mesurer les performances des différentes stratégies de découpage afin de choisir une configuration adaptée aux besoins de MaintAI.