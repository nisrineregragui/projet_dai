# MaintAI · Répartition proposée du travail

Cette proposition est à valider par les cinq membres. Les durées concernent la soutenance et ne mesurent pas les contributions passées.

| Membre | Responsabilité | Livrable ou preuve à présenter | Passage |
|---|---|---|---|
| Wissal Arras | Cadrage, données, IA responsable | [Étude](etude_de_conception_projet.md), variables dérivées et séparation des jeux. Expliquer le coût d’une panne manquée. | 0:00–1:20 |
| Adam Atfrhy | Modélisation et évaluation | [Entraînement](maintai/train.py), [seuil](maintai/evaluation.py) et [fiche modèle](docs/MODEL_CARD.md). Comparer les trois modèles aux règles et expliquer les 11 pannes manquées. | 1:20–3:10 |
| Assiya Marzak | API, sécurité et tests | [FastAPI](maintai/api.py) et [tests](test_project.py). Montrer une requête valide, une saisie refusée et un accès réservé au responsable. | 3:10–4:40 |
| Bouargane Bouthaina | Interface, historique et assistant | [Client web](web/app.js) et [assistant](maintai/assistant.py). Charger le CSV, vérifier un relevé extrait puis contrôler une citation HDF. | 4:40–6:30 |
| Nisrine Regragui | Traçabilité, exploitation et livraison | [MLflow](ops/track.py), [DVC](dvc.yaml), [Compose](docker-compose.yml) et [CI](ops/ci.yml). Vérifier la supervision et préciser les contrôles restant à faire. | 6:30–8:00 |

## Validation collective

- Chaque membre fait relire sa partie par la personne qui intervient ensuite. Nisrine relit le cadrage avec Wissal.
- Répéter le parcours complet en huit minutes et préparer cinq minutes de questions individuelles sur les douze séances.
- Vérifier les chiffres du [rapport PDF](docs/Rapport_MaintAI.pdf) avec [metrics.json](metrics.json). Le diagnostic est évalué sur 65 cas à mode unique et la durée restante est théorique.
- Tester le lancement sur une autre machine. Conserver les clés dans le fichier local .env et transmettre la clé de démonstration séparément.

## Modifier le rapport

Importer le fichier [LaTeX](docs/Rapport_MaintAI.tex) et [la capture](docs/interface.png) dans le même dossier Overleaf. Choisir XeLaTeX. En local, depuis le dossier docs, exécuter `tectonic Rapport_MaintAI.tex`.
