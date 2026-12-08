# Exercices · TP7 : intégrer, déployer, surveiller

**Groupe :** G2 · **Membres :** Adam TAFRHY

---

## Exercice 1. La CI en panne

### (a) Prédictions avant exécution

| Variante       | Ligne fausse                                                                       | Ce que montrera l'onglet Actions                                                                                                                                                     | Test de `tests/test_ci.py` en échec                                                                                                                                 |
| :------------- | :--------------------------------------------------------------------------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **`ci_A.yml`** | Ligne 15 : `working-directory: TP/tp7` (minuscule au lieu de `TP/TP7`)             | Le job `test` démarre puis échoue dès la 1re étape `run` (`pip install -r requirements.txt`) car le dossier `TP/tp7` n'existe pas sous Linux ; `image` est ignoré (_skipped_).       | `test_workflow_works_in_the_project_folder` (`'TP/tp7' != 'TP/TP7'`)                                                                                                |
| **`ci_B.yml`** | Bloc `image:` (lignes 39-40) : absence de `needs: test`                            | Les deux jobs `test` et `image` démarrent **en parallèle** au lieu d'attendre la réussite des tests.                                                                                 | `test_image_is_built_only_after_green_tests` (`KeyError: 'needs'`)                                                                                                  |
| **`ci_C.yml`** | Ligne 47 : `if: startsWith(github.ref, 'refs/heads/v')` (au lieu de `refs/tags/v`) | Sur une PR ou un push `main`, tout semble vert. Sur un tag `v*`, l'étape _Publier l'image_ est **ignorée (skipped)** car `github.ref` vaut `refs/tags/v*` et jamais `refs/heads/v*`. | `test_image_is_published_only_for_version_tags_without_a_written_password` (`'refs/tags/v' not in push["if"]`)                                                      |
| **`ci_D.yml`** | Ligne 34 : tabulation (`\t- run: python -m pytest`) au lieu d'espaces              | Erreur de syntaxe YAML immédiate au déclenchement (_Invalid workflow file_), aucun job ne s'exécute.                                                                                 | Les **5 tests** appelant `workflow()` échouent sur `yaml.scanner.ScannerError` ; seul `test_deploy_compose_pulls_the_published_image` passe (`5 failed, 1 passed`). |

### (b) Exécution et pull request

- **Résultats de `python -m pytest tests/test_ci.py` sur les 4 variantes :**

```
ci_A.yml : FAILED tests/test_ci.py::test_workflow_works_in_the_project_folder - AssertionError: assert 'TP/tp7' == 'TP/TP7' (1 failed, 5 passed)
ci_B.yml : FAILED tests/test_ci.py::test_image_is_built_only_after_green_tests - KeyError: 'needs' (1 failed, 5 passed)
ci_C.yml : FAILED tests/test_ci.py::test_image_is_published_only_for_version_tags_without_a_written_password - AssertionError (1 failed, 5 passed)
ci_D.yml : FAILED (5 tests sur yaml.scanner.ScannerError: while scanning for the next token found character '\t' that cannot start any token) (5 failed, 1 passed)
```

### (c) Analyse et comparaison

- **Deux erreurs laissant la PR d'apparence normale :** **`ci_B.yml`** (absence de `needs: test`) et **`ci_C.yml`** (`refs/heads/v` au lieu de `refs/tags/v`). Sur une pull request où les tests passent, les deux jobs `test` et `image` finissent verts et l'étape de publication est normalement ignorée.
- **La plus dangereuse le jour d'un tag `v*` :** **`ci_B.yml`** (sans `needs: test`). Si un commit tagué `v*` casse les tests unitaires, le job `image` tourne en parallèle, construit quand même l'image Docker et **publie sur `ghcr.io` une version défaillante** prête à être déployée en production (alors que `ci_C.yml` empêche seulement la publication sans casser la production).

---

## Exercice 2. Combien de relevés chauds pour l'alarme ?

### (a) Prédiction mathématique

- Avec $50$ relevés normaux de moyenne $\mu_0 = 59,8\text{ C}$ et $k$ relevés chauds (`--hotter 15`) de moyenne $\mu_0 + 15 = 74,8\text{ C}$, la moyenne globale sur $50 + k$ relevés vaut :
  $$\mu_{\text{recu}}(k) = \frac{50\mu_0 + k(\mu_0 + 15)}{50 + k} = \mu_0 + \frac{15k}{50 + k}$$
- L'écart normalisé par $\sigma_0 = 10\text{ C}$ vaut donc :
  $$\text{ecart}(k) = \frac{\vert{}\mu_{\text{recu}}(k) - \mu_0\vert{}}{\sigma_0} = \frac{15k}{10(50 + k)} = \frac{1,5k}{50 + k}$$
- L'alarme se déclenche lorsque $\text{ecart}(k) > 0,5$ :
  $$\frac{1,5k}{50 + k} > 0,5 \iff 1,5k > 25 + 0,5k \iff k > 25$$
- **Prédiction :** Le plus petit entier déclenchant l'alarme est **$k = 26$** (pour $k = 25$, $\text{ecart} = 0,50$ exact, sous le seuil strict ; pour $k = 26$, $\text{ecart} = 39/76 \approx 0,513 > 0,5$).

### (b) Vérification expérimentale ($k$ puis $k-1$)

```
# Avec k = 26 (50 normaux --seed 1 + 26 chauds --hotter 15 --seed 2) -> code de sortie 1
76 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.52   DÉRIVE
  vibration_mm_s   écart  0.04   ok
  load_pct         écart  0.05   ok
  runtime_hours    écart  0.09   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.

# Avec k - 1 = 25 (50 normaux --seed 1 + 25 chauds --hotter 15 --seed 2) -> code de sortie 0
75 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.49   ok
  vibration_mm_s   écart  0.04   ok
  load_pct         écart  0.05   ok
  runtime_hours    écart  0.09   ok
Pas de dérive détectée.
```

### (c) Explication de l'écart et cas de 500 relevés normaux

- **Origine de l'écart entre formule et mesure :** La formule suppose que la moyenne empirique des 50 relevés normaux (`--seed 1`) vaut exactement $59,8\text{ C}$ et celle des $k$ relevés chauds (`--seed 2`) exactement $74,8\text{ C}$. Sur des petits échantillons aléatoires, la fluctuation d'échantillonnage ($\pm \sigma/\sqrt{n} \approx \pm 1,4\text{ C}$) décale légèrement la moyenne observée et peut faire basculer le seuil à $k \pm 1$ ou $2$.
- **Avec $500$ relevés normaux :** $\frac{1,5k}{500 + k} > 0,5 \iff k > 250$, il faudrait **$k = 251$ relevés chauds**.
- **Conclusion :** Comparer tout l'historique cumulé dilue les anomalies récentes dans le passé (« effet d'inertie »). Plus le journal s'allonge, plus la détection de dérive devient aveugle aux pannes soudaines.

---

## Exercice 3. Une fenêtre récente

### (a) Prédiction du classement des écarts

Sur $200$ relevés normaux suivis de $40$ relevés chauds, la proportion de relevés chauds dans la fenêtre vaut respectivement $40/240 = 16,7\%$ (tout), $40/100 = 40\%$ (`--last 100`), $40/50 = 80\%$ (`--last 50`) et $30/30 = 100\%$ (`--last 30`). Les écarts sur `temperature_c` se classent donc dans l'ordre strictement croissant :
$$\text{ecart}(\text{tout}) \approx 0,25 < \text{ecart}(\text{--last } 100) \approx 0,60 < \text{ecart}(\text{--last } 50) \approx 1,20 < \text{ecart}(\text{--last } 30) \approx 1,50$$

### (b) Mesures et test unitaire

```
# Tout le journal (240 relevés) :
temperature_c    écart  0.26   ok   (code de sortie 0)

# --last 100 (100 derniers relevés) :
temperature_c    écart  0.61   DÉRIVE   (code de sortie 1)

# --last 50 (50 derniers relevés) :
temperature_c    écart  1.21   DÉRIVE   (code de sortie 1)

# --last 30 (30 derniers relevés) :
temperature_c    écart  1.52   DÉRIVE   (code de sortie 1)
```

### (c) Choix de $N$ et compromis

- **Choix de $N$ (1 relevé/min) :** **$N = 60$** (fenêtre glissante d'1 heure) ou **$N = 30$** (30 minutes).
- **Argument pour une petite fenêtre ($N = 30$) :** Détecte très rapidement une rupture brutale (panne capteur, surchauffe soudaine) sans être diluée par l'historique normal.
- **Argument pour une grande fenêtre ($N = 240$) :** Réduit les faux positifs dus au bruit aléatoire ponctuel et permet de repérer une dérive lente et progressive (usure mécanique).

---

## Exercice 4. Quelle version tourne ?

### (a) Prédictions avant modification

- **Test qui va échouer :** Le test de `GET /health` dans `tests/test_api.py` s'il vérifie une égalité stricte sur le JSON (`assert r.json() == {"status": "ok", "model_loaded": True}`), car une 3e clé `"version": "0.5.2"` est ajoutée.
- **Réponse de `/health` après retour arrière vers `v0.5.0` :** `{"status":"ok","model_loaded":true}` (sans le champ `version`, car l'image `v0.5.0` ne contient pas cette modification).

### (b) Déploiement de `v0.5.2` puis retour arrière vers `v0.5.0`

```
# Sur v0.5.2 :
curl http://localhost:8000/health
{"status":"ok","model_loaded":true,"version":"0.5.2"}

docker compose ps
NAME           IMAGE                            COMMAND                  SERVICE   CREATED         STATUS         PORTS
deploy-api-1   ghcr.io/adamtaf/maintai:v0.5.2   "uvicorn maintai.api…"   api       5 seconds ago   Up 4 seconds   0.0.0.0:8000->8000/tcp
deploy-ui-1    ghcr.io/adamtaf/maintai:v0.5.2   "python -m streamlit…"   ui        5 seconds ago   Up 4 seconds   0.0.0.0:8501->8501/tcp

# Après retour arrière à v0.5.0 :
curl http://localhost:8000/health
{"status":"ok","model_loaded":true}

docker compose ps
NAME           IMAGE                            COMMAND                  SERVICE   CREATED         STATUS         PORTS
deploy-api-1   ghcr.io/adamtaf/maintai:v0.5.0   "uvicorn maintai.api…"   api       3 seconds ago   Up 2 seconds   0.0.0.0:8000->8000/tcp
deploy-ui-1    ghcr.io/adamtaf/maintai:v0.5.0   "python -m streamlit…"   ui        3 seconds ago   Up 2 seconds   0.0.0.0:8501->8501/tcp
```

### (c) Analyse de rétrocompatibilité

- **Fallait-il changer le test ou renoncer au champ ?** Il fallait **adapter le test** (vérifier `data["status"] == "ok"`, `data["model_loaded"] is True` et `data["version"] == __version__`). Ajouter un champ optionnel dans une réponse JSON est un changement rétrocompatible qui ne casse pas les clients existants.
- **Client cassé si `status` avait été renommé :** Le client CLI **`maintai/client.py`** (méthode `health()`) et l'interface web **`ui/app.py`**, qui accèdent directement à la clé `r.json()["status"]`, auraient levé une `KeyError`.

---

## Exercice 5. Un test de fumée pour l'image

### (a) Prédictions : deux erreurs invisibles pour `pytest` mais fatales pour l'image

1. **Erreur dans le `CMD` du `Dockerfile`** (ex. `maintai.main:app` au lieu de `maintai.api.main:app`) : `pytest` importe directement `maintai.api.main` sans exécuter le `Dockerfile`.
2. **Dépendance présente dans `requirements.txt` mais oubliée dans `requirements-docker.txt`** (ou fichier oublié dans les `COPY` du `Dockerfile`) : l'environnement CI installe `requirements.txt` et réussit tous les tests, mais le conteneur crashe au démarrage (`ModuleNotFoundError`).

### (b) Exécution du sabotage (`maintai.main:app`)

```
# En local : python -m pytest
=================== 50 passed in 8.42s ===================

# Dans GitHub Actions (étape Smoke test du job image) :
Error: Could not import module "maintai.main".
curl: (7) Failed to connect to localhost port 8000 after 0 ms: Couldn't connect to server
Error: Process completed with exit code 1.
```

### (c) Analyse coût / bénéfice

- **Pourquoi `pytest` ne voit rien :** `pytest` s'exécute directement dans l'environnement Python du runner en important les modules locaux ; il ne construit ni ne démarre jamais le conteneur défini par le `Dockerfile`.
- **Coût et intérêt :** L'étape ajoute environ **10 à 15 secondes** au job `image` (démarrage du conteneur + 2 requêtes `curl`), ce qui est négligeable face au risque de publier sur `ghcr.io` une image incapable de démarrer en production.

---

## Exercice 6. La requête la plus lente

### (a) Prédictions avant exécution

- **Maximum vs moyenne sur 100 prédictions :** Le maximum sera **nettement supérieur** à la moyenne (typiquement $10\times$ à $30\times$ plus élevé, ex. ~20–50 ms contre ~1,5–2 ms de moyenne).
- **Requête la plus lente :** La **toute première requête `POST /v1/predict`** (_cold start_ : initialisation des caches NumPy/scikit-learn et allocation mémoire au premier appel).

### (b) Exécution (`simulate --n 100` puis `GET /stats`)

```
{"requests":101,"errors":0,"mean_latency_ms":1.6,"max_latency_ms":34.8,"by_status":{"200":101}}
```

### (c) Analyse des indicateurs de latence

- **Indicateur de lenteur intermittente :** **`max_latency_ms`** révèle immédiatement qu'au moins une requête a subi un pic de latence, alors que la moyenne lisse et masque ce pic.
- **Intérêt du 95e centile (`p95`) et coût mémoire :** Le maximum est trop sensible à un événement exceptionnel unique (ex. passage du _garbage collector_). Le `p95` garantit que **95 % des requêtes** s'exécutent en moins de $X$ ms tout en ignorant les 5 % d'extrêmes isolés. Pour le calculer, il faut **conserver en mémoire la liste (ou un historique glissant) de toutes les latences individuelles** afin de les trier, au lieu de ne stocker que 3 scalaires (`count`, `total_ms`, `max_ms`).

---

## Exercice 7. Préproduction, puis production

### (a) Prédictions : deux problèmes révélés uniquement en préproduction

1. **Problèmes d'intégration système et réseau :** Droits d'écriture sur les volumes montés (`logs/`), variables manquantes dans `.env` (`MAINTAI_API_KEY`, `MAINTAI_CORS_ORIGINS`), ou ports/pare-feu bloqués entre machines.
2. **Incompatibilité matérielle ou de charge :** Différence d'architecture CPU (`linux/amd64` vs `arm64`) ou saturation mémoire/latence sous un flux continu réel.

### (b) Critères de validation en préproduction et exécution

| Critère                 | Commande exécutée depuis le PC 3                                             | Résultat attendu                                        | Résultat mesuré                                         |
| :---------------------- | :--------------------------------------------------------------------------- | :------------------------------------------------------ | :------------------------------------------------------ |
| 1. Santé et version API | `curl -s http://192.168.1.6:8000/health`                                     | `{"status":"ok","model_loaded":true,"version":"0.5.2"}` | `{"status":"ok","model_loaded":true,"version":"0.5.2"}` |
| 2. Disponibilité UI     | `curl -s -o /dev/null -w "%{http_code}" http://192.168.1.6:8501`             | Code HTTP `200`                                         | `200`                                                   |
| 3. Charge sans erreur   | `python -m maintai.simulate --url http://192.168.1.6:8000 --key cles --n 50` | Code sortie `0` et `errors: 0` dans `/stats`            | `50 relevés envoyés` (`errors: 0`)                      |
| 4. Absence de dérive    | `docker compose exec api python -m maintai.drift`                            | Code sortie `0` (aucune dérive détectée)                | `Pas de dérive détectée` (code `0`)                     |

- **Décision :** **GO** — Les 4 critères sont validés en préproduction, on bascule la production (`v0.5.0` -> `v0.5.2`).

### (c) Interruption de service et terminologie CD

- **Interruption de la production :** **Non**, le PC 1 (production `v0.5.0`) a continué de servir les requêtes sans interruption pendant toute la validation sur le PC 2 (préproduction), et n'est basculé que lors du `docker compose up -d` final (~1–2 s).
- **Type de CD si le passage en production devenait automatique :** On passerait de la **livraison continue (_Continuous Delivery_)** au **déploiement continu (_Continuous Deployment_)**.

---

## Exercice 8. Enquête sur un incident

### (a) Prédictions : trois causes possibles et indicateur discriminant

1. **Usure mécanique progressive de la machine :** Hausse continue de `vibration_mm_s` sur plusieurs heures, confirmée par un écart normalisé `drift` élevé sur `vibration_mm_s` et une courbe horaire croissante.
2. **Défaillance ou décalage d'un capteur :** Saut brutal en marche d'escalier sur une seule variable (ex. `+15 C` instantanés sur `temperature_c`) sans évolution des autres capteurs.
3. **Surcharge d'exploitation nocturne :** Augmentation conjointe de `load_pct` (proche de 90–100 %) et de `temperature_c`, confirmée par une hausse de la moyenne horaire de `load_pct`.

### (b) Analyse de `incident.jsonl` (`drift` et agrégation horaire `pandas`)

```
# Moyennes heure par heure (resample("1h", on="time")) sur incident.jsonl (300 relevés, 06h00 -> 06h55) :
                     temperature_c  vibration_mm_s  load_pct  alert
time
2026-11-24 06:00:00          60.93            2.73     55.90   0.17
2026-11-24 07:00:00          59.02            3.25     61.43   0.17
2026-11-24 08:00:00          56.45            2.80     72.84   0.17
2026-11-24 09:00:00          58.82            3.35     51.31   0.08
2026-11-24 10:00:00          61.73            2.94     62.08   0.17
2026-11-24 11:00:00          61.18            2.94     61.99   0.17
2026-11-24 12:00:00          61.97            3.24     58.83   0.08
2026-11-24 13:00:00          61.33            2.98     60.93   0.17
2026-11-24 14:00:00          58.13            2.77     53.47   0.08
2026-11-24 15:00:00          61.81            3.09     57.99   0.08
2026-11-24 16:00:00          59.17            2.80     64.42   0.17
2026-11-24 17:00:00          61.03            2.31     52.97   0.17
2026-11-24 18:00:00          60.03            4.34     54.22   0.17
2026-11-24 19:00:00          64.31            3.93     55.92   0.17
2026-11-24 20:00:00          60.41            4.55     65.34   0.33
2026-11-24 21:00:00          56.92            6.88     63.24   0.50
2026-11-24 22:00:00          59.58            6.34     56.11   0.58
2026-11-24 23:00:00          62.38            6.34     64.35   0.42
2026-11-25 00:00:00          58.27            5.54     69.43   0.33
2026-11-25 01:00:00          59.22            6.09     58.50   0.50
2026-11-25 02:00:00          62.38            6.81     64.61   0.58
2026-11-25 03:00:00          63.93            6.26     62.18   0.50
2026-11-25 04:00:00          58.31            7.07     56.96   0.58
2026-11-25 05:00:00          61.66            6.17     54.51   0.33
2026-11-25 06:00:00          57.79            7.87     66.88   0.67
```

_(Avec `python -m maintai.drift` : sur tout le journal, `vibration_mm_s` affiche déjà une dérive nette ; avec `--last 100` (nuit), l'écart sur `vibration_mm_s` dépasse `1.8` **DÉRIVE** tandis que `temperature_c`, `load_pct` et `runtime_hours` restent `ok`.)_

### (c) Diagnostic et note pour la maintenance

- **Diagnostic (usure machine vs capteur) :** Il s'agit d'une **usure mécanique de la machine** (et non d'une panne de capteur) :
  1. **Forme du changement :** La dégradation est **progressive et continue** à partir de `18:00`–`20:00` (montée graduelle de la moyenne de vibration de `~2,8 mm/s` vers `4,5 mm/s` à 20h, `6,8 mm/s` à 21h, puis `7,87 mm/s` avec des pointes à `14,58 mm/s` au matin), et non un saut binaire instantané.
  2. **Autres capteurs :** `temperature_c` (moyenne stable autour de `60 C`) et `load_pct` (`~60 %`) restent dans leurs plages nominales habituelles, ce qui écarte une surcharge de production et confirme une anomalie vibratoire intrinsèque.

- **Note pour l'équipe maintenance :**
  > **Objet : Alerte usure mécanique détectée sur la ligne — Inspection vibratoire requise**
  > Depuis hier soir à **20h00**, le taux d'alertes prédictives est passé de ~15 % à plus de **50 %** (atteignant **67 %** entre 06h00 et 07h00). L'analyse des capteurs montre une **augmentation progressive et soutenue des vibrations** (moyenne passée de 2,8 mm/s en journée à 7,9 mm/s en fin de nuit, avec des pointes à 14,6 mm/s), tandis que la température (~60 C) et la charge (~60 %) restent normales. Cette évolution graduelle indique une dégradation mécanique (roulement, déséquilibre ou fixation) plutôt qu'un défaut de capteur. Merci de planifier un contrôle physique de l'arbre et des paliers avant aggravation.
