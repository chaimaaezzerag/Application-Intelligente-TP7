# Compte rendu · TP7 — Intégration continue, surveillance et déploiement

**Chaimaa EZZERAG** · 3 décembre 2026

## 1. Mise en place

Le projet est dans `TP/TP7`. Le [workflow](../../.github/workflows/ci.yml) est dans `.github/workflows/ci.yml` depuis la racine du dépôt. La [pull request du TP](https://github.com/chaimaaezzerag/Application-Intelligente-TP7/pull/1) cible `main`.

## 2. Sprint 1 · Intégration continue

Le job `test` installe les dépendances puis le package, lance Ruff, génère les données, entraîne le modèle et exécute pytest. Il dépose le modèle et le CSV dans `maintai-modele`. Le job `image` attend le succès du premier job, construit l’image, puis la publie sur GHCR si la référence commence par `refs/tags/v`.

Le fichier complet est [disponible dans le dépôt](../../.github/workflows/ci.yml).

Le [premier run GitHub Actions](https://github.com/chaimaaezzerag/Application-Intelligente-TP7/actions/runs/47081837453) s’est arrêté sur pytest après 1 min 36 s. Le journal indique `5 failed, 45 passed, 4 warnings in 14.96s`. L’envoi de l’artefact et le job image ont été ignorés. Les échecs observés dans `tests/test_monitoring.py` étaient :

- `test_each_request_is_logged_with_its_status_and_duration`
- `test_stats_count_requests_and_server_errors`
- `test_each_prediction_is_written_to_the_log`
- `test_hotter_machines_drift_on_temperature_only`
- `test_drift_command_exit_code`

Si le workflow reste sous `TP/TP7/.github/workflows/`, GitHub Actions ne le détecte pas et l’onglet Actions n’affiche aucun run pour ce fichier. Fusionner une pull request rouge ferait entrer sur `main` du code dont les vérifications échouent. Une étape pytest en échec empêche l’envoi de l’artefact et le démarrage du job image.

## 3. Sprint 2 · Surveillance

Le middleware chronomètre chaque passage, enregistre le code HTTP et journalise la méthode, le chemin, le statut et la durée. Les prédictions réussies alimentent le journal JSONL. La dérive divise l’écart absolu des moyennes par l’écart-type de référence et déclenche un signal au-delà de 0,5, avec au moins 30 relevés.

### Résultats mesurés

- Windows, Python 3.11 : `50 passed, 4 warnings in 114.45s`.
- [Seconde exécution GitHub Actions](https://github.com/chaimaaezzerag/Application-Intelligente-TP7/actions/runs/47085707560) : les deux jobs ont réussi en 2 min 59 s, dont `50 passed, 4 warnings in 14.38s` pour pytest.
- Entraînement local sur 5 000 relevés synthétiques : 4 000 pour entraîner et 1 000 pour tester. Exactitude 0,904, rappel 0,750 et précision 0,622 au seuil 0,30. La référence majoritaire a une exactitude de 0,864 et un rappel de 0.
- Docker Compose local, ports 18070 et 18570. `/health` a répondu `{"status":"ok","model_loaded":true}`, OpenAPI a indiqué `0.5.0` et Streamlit a répondu `ok`.

| Relevés envoyés | Simulation | Écart de température | Sortie |
|---|---|---:|---:|
| 50 normaux | options par défaut | 0,02 | 0 |
| 50 plus chauds après les 50 normaux | `--hotter 15 --seed 2` | 0,76, DÉRIVE | 1 |

Sortie de `GET /stats` :

```json
{"requests":102,"errors":0,"mean_latency_ms":24.9,"by_status":{"200":102}}
```

Extrait du journal Docker :

```text
2026-12-03 10:25:53,340 INFO POST /v1/predict 200 19.9 ms
2026-12-03 10:25:53,366 INFO POST /v1/predict 200 15.7 ms
2026-12-03 10:26:02,093 INFO GET /stats 200 1.7 ms
```

## 4. Sprint 3 · Publication et déploiement

Le [mode opératoire](docs/adr/006-deploiement.md) décrit la récupération de l’image et de l’artefact et le retour arrière. Il faut Docker avec Compose, le fichier Compose, un .env créé sur place, le modèle et le CSV de référence. Le code source et un Python installé sur l’hôte sont superflus. Les contrôles à faire depuis un autre PC sont `/health`, l’interface sur le port 8501 et les prédictions de simulation. Le changement 0.5.0 → 0.5.1 → 0.5.0 se vérifie sur `/docs` avec un chronométrage à chaque étape.

Le lot chaud envoyé seul doit produire un écart plus fort qu’un journal qui mélange les relevés normaux et chauds, car la moyenne du mélange est plus proche de celle de référence.

Le déploiement Compose a été reproduit sur le poste local dans un dossier sans code source, avec les images construites localement et le modèle issu de l’entraînement local. L’API et l’interface étaient `Up`. L’analyse dans le conteneur de 50 relevés chauds seuls a donné un écart de **1,48** pour `temperature_c`, avec le message `DÉRIVE` et le code **1**.

| Étape locale | Valeur de `MAINTAI_IMAGE` | Version OpenAPI et modèle chargé | Temps |
|---|---|---|---:|
| Premier déploiement | `maintai:0.5.0` | `0.5.0`, oui | 5,94 s |
| Mise à jour | `maintai:tp7-validation-0.5.1` | `0.5.1`, oui | 5,19 s |
| Retour arrière | `maintai:0.5.0` | `0.5.0`, oui | 4,94 s |

Les essais depuis un autre PC restent à réaliser. Les noms des images de version sont `ghcr.io/chaimaaezzerag/maintai:v0.5.0` et `ghcr.io/chaimaaezzerag/maintai:v0.5.1`. Les journaux de publication et les artefacts sont accessibles depuis [GitHub Actions](https://github.com/chaimaaezzerag/Application-Intelligente-TP7/actions).

## 5. Comparaison des plateformes

| Critère | MaintAI | Kubeflow | Azure Machine Learning |
|---|---|---|---|
| Exécution | PC Docker et runners GitHub | Cluster Kubernetes | Espace de travail Azure |
| Installation ou coût | Docker, dépôt et CI, stockage DVC s’il est utilisé | Cluster, modules, stockage, administration | Calcul, stockage et services Azure utilisés |
| Suivi des expériences | MLflow, versionnement des données possible avec DVC | Pipelines et métadonnées d’exécution | Suivi MLflow intégré à l’espace de travail |
| Entraînement planifié | Ajouter un déclencheur planifié au workflow | Exécutions récurrentes des pipelines | Planifier les jobs et pipelines |
| Mise en service | Image GHCR et Docker Compose | KServe sur Kubernetes | Endpoints en ligne ou batch |
| Surveillance | Journaux HTTP, `/stats` et dérive locale | Télémétrie du cluster et outils de suivi à intégrer | Supervision des endpoints et signaux de dérive à configurer |
| Quand l’adopter | Un modèle et une équipe réduite | Plusieurs équipes et un cluster déjà opéré | Besoin d’endpoints managés et d’intégration Azure |

Pour MaintAI, je conserve la chaîne Docker, GitHub Actions et MLflow. J’évaluerais Kubeflow si plusieurs équipes avaient un cluster partagé à administrer et des pipelines récurrents, ou Azure Machine Learning si l’équipe avait besoin d’endpoints managés, d’une surveillance centralisée et utilisait déjà Azure.

Sources officielles : [MLflow Tracking](https://mlflow.org/docs/latest/tracking/), [Kubeflow Dashboard](https://www.kubeflow.org/docs/components/central-dash/overview/), [Azure Machine Learning](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/data-science-and-machine-learning).

## 6. Décision · ADR 006

Compose récupère l’image dans GHCR et monte les fichiers du modèle et du CSV téléchargés depuis le run du même tag. Pour revenir en arrière, restaurer le tag et l’artefact précédents dans le dossier de déploiement, relancer Compose puis vérifier la version et le chargement du modèle.

## 7. Questions de compréhension

1. La CI vérifie le style, l’entraînement reproductible, les tests et la construction de l’image. La dérive en production ainsi que la joignabilité depuis un autre PC restent des essais de déploiement.
2. Les tags `v*` identifient les versions distribuées. Chaque changement peut ainsi être vérifié sans publier d’image de version à chaque push.
3. GitHub Actions fournit un `GITHUB_TOKEN` temporaire au job. Le job utilise le droit `packages: write` pour authentifier Docker auprès de GHCR.
4. Le niveau modèle peut détecter une évolution des entrées qui rend les prédictions moins fiables. Si les erreurs augmentent à distribution stable, il faut aussi comparer les prédictions aux pannes réellement observées.

## 8. Rendu Git et essais

Le dépôt public exclut les fichiers `.env`, les modèles, les journaux, la base MLflow et le CSV généré. Les fichiers `.env.example` contiennent des valeurs d’exemple. Le contrôle du contenu versionné n’a trouvé aucun motif de jeton GitHub, de clé AWS ou de clé privée.

## 9. Point à approfondir

La dérive des entrées mesure un changement statistique. Pour déterminer son effet sur le modèle, il faut des pannes observées et mesurer les performances sur cette période.

## Ticket de sortie

**Nom : Chaimaa EZZERAG**

1. La CI vérifie le style, l’entraînement, les tests et la construction de l’image. Les mesures sur le réseau du PC cible et sur les données réelles se font au déploiement.
2. Une image n’est publiée que pour une version identifiée par un tag `v*`, ce qui permet de retrouver et de redéployer une version testée.
3. Une réponse `/health` à `ok` indique que le service répond. Le champ `model_loaded` indique si le modèle est chargé. La qualité des prédictions doit être mesurée sur des observations puis suivie après le déploiement.
4. Il reste à déterminer quel écart de température entraîne une baisse significative du rappel pour des pannes réelles.
