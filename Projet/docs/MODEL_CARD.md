# Fiche modèle · MaintAI 1.0

**Usage.** Comparer des scénarios d’usinage simulés pour un technicien. Aucun branchement à une machine. L’humain valide toute décision. Aucun arrêt automatique. Ne pas utiliser comme système de sécurité.

**Source.** Stephan Matzka, [AI4I 2020](https://doi.org/10.24432/C5HS5C), UCI, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). CSV synthétique original distribué avec attribution. 10 000 lignes. Pas de nom ni d’identifiant d’opérateur. Les notes libres ne doivent contenir aucune donnée personnelle.

**Entrées.** Gamme L/M/H, températures en kelvins, vitesse en tr/min, couple en Nm et usure en minutes. On ajoute l’écart thermique, la puissance et la charge relative à la gamme. UDI, Product ID et colonnes cibles ne sont jamais des entrées. Le schéma valide des plages techniques larges, sans garantir qu’une combinaison est physiquement plausible.

**Protocole.** Stratification par mode unique ou statut binaire pour les autres lignes. Graine 42. 8 000 lignes d’apprentissage, dont 1 600 réservées à la sélection du seuil avant réentraînement. 2 000 lignes de test. La sélection du seuil utilise la validation uniquement. Le test a déjà été consulté sur les versions antérieures. Une partition aléatoire peut rapprocher des cycles voisins. Il faut valider sur une autre machine et une période ultérieure avant toute utilisation industrielle.

**Détecteur.** Random Forest, 180 arbres. Seuil utilisé : 0,3055555555555556. Scores non calibrés. 57 vrais positifs, 11 faux négatifs, 4 faux positifs et 1 928 vrais négatifs. Rappel 83,82 % pour 90 % demandés, précision 93,44 % pour 80 % demandés. Le détecteur ne satisfait pas le critère conjoint. Les tests logiciels ne constituent pas une certification de performance.

**Diagnostic.** LightGBM isole le mode le plus probable en cas d’alerte. F1 macro 0,959 sur 65 lignes à mode unique, dont HDF 21, PWF 16, OSF 16, TWF 8 et RNF 4. Les règles atteignent 1 sur ce sous-ensemble. Les cas multiples et sans mode sont exclus de cette évaluation. Sur 19 RNF, 18 ont un indicateur de panne nul. Ce score ne mesure donc pas la chaîne complète.

**Durée.** CatBoost reproduit max(240 − usure, 0). MAE 0,494 min, R² 0,9999. La règle exacte fait mieux. La cible est dérivée de l’entrée. Aucune durée réelle avant défaillance n’est observée. Pour la mesurer, collecter des trajectoires horodatées par outil, des remplacements et des dates de panne.

**Interprétation.** Pour chaque arbre, on additionne par variable les écarts de probabilité entre un nœud et son enfant sur le chemin du relevé. On moyenne les résultats. Base + contributions = score, à l’arrondi près. Les variables corrélées ou dérivées redistribuent les contributions. Ces valeurs ne sont ni des effets causaux ni des valeurs SHAP.

**Surveillance.** Après 20 relevés individuels, comparer la moyenne observée à celle de l’apprentissage en unités d’écart-type. Un décalage absolu supérieur à 1 demande examen. Fenêtre en mémoire de 200 cycles, hors CSV, par processus. Cette heuristique ne détecte pas toute dérive. Relever aussi les pannes manquées par gamme dès que les étiquettes terrain sont disponibles.
