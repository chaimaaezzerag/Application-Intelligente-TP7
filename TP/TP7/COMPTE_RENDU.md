# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :** G1 ·  **Membres :** Chaimaa EZZERAG  ·  **Date :** 3 décembre 2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP7.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

`.github/workflows/ci.yml` à la racine du dépôt. Le code du projet se trouve dans `TP/TP7`.

Dernière ligne de `python -m pytest` après la correction de la surveillance :

```
50 passed, 4 warnings in 114.45s (0:01:54)
```

## 2. Sprint 1 : le fichier ci.yml

Votre fichier `ci.yml` (les deux jobs) :

```yaml
# Intégration continue de MaintAI (TP7).
# GitHub ne lit ce fichier qu'à la racine du dépôt : .github/workflows/ci.yml
# À chaque push sur main et à chaque pull request : lint, entraînement, tests, image Docker.
# À chaque tag v* (v0.5.0, v0.5.1...) : l'image est en plus publiée sur ghcr.io.

name: ci

on:
  push:
    branches: [main]
    tags: ["v*"]
  pull_request:

defaults:
  run:
    working-directory: TP/TP7          # le projet est dans ce dossier du dépôt

jobs:
  test:
    runs-on: ubuntu-latest             # une machine Linux neuve, prêtée par GitHub
    steps:
      - uses: actions/checkout@v5      # 1. récupérer le code du commit
      - uses: actions/setup-python@v6  # 2. installer Python, comme sur nos PC
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: TP/TP7/requirements.txt
      - run: pip install -r requirements.txt
      - run: pip install -e .
      - run: ruff check maintai tests ui
      - run: python -m maintai.dataset
      - run: python -m maintai.train
      - run: python -m pytest
      - uses: actions/upload-artifact@v6       # 7. le modèle produit, téléchargeable depuis la page du run
        with:
          name: maintai-modele
          path: |
            TP/TP7/models/
            TP/TP7/data/sensors.csv

  image:
    needs: test
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v5
      - run: docker build -t maintai:ci .
      - name: Publier l'image (tags v* seulement)
        if: startsWith(github.ref, 'refs/tags/v')
        run: |
          IMAGE=ghcr.io/${GITHUB_REPOSITORY_OWNER,,}/maintai:${GITHUB_REF_NAME}
          echo "${{ secrets.GITHUB_TOKEN }}" | docker login ghcr.io -u "${{ github.actor }}" --password-stdin
          docker tag maintai:ci "$IMAGE"
          docker push "$IMAGE"
          echo "Image publiée : $IMAGE"
```

Le premier run de la pull request :

| Question | Réponse |
|---|---|
| lien du run (onglet Actions) | [Premier run de la pull request](https://github.com/chaimaaezzerag/Application-Intelligente-TP7/actions/runs/47081837453) |
| durée | 1 min 36 s |
| étape en échec | `Run python -m pytest` dans le job `test` |
| étapes et job « skipped » | Envoi de l’artefact, post-traitement de `setup-python` et job `image` |
| tests en échec (journal de l'étape rouge) | `5 failed, 45 passed, 4 warnings in 14.96s`. Les cinq tests étaient dans `tests/test_monitoring.py`. |

- `test_each_request_is_logged_with_its_status_and_duration`
- `test_stats_count_requests_and_server_errors`
- `test_each_prediction_is_written_to_the_log`
- `test_hotter_machines_drift_on_temperature_only`
- `test_drift_command_exit_code`

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

GitHub ne trouve pas le fichier dans le dossier des workflows à la racine du dépôt. Aucun run lié à ce workflow ne s’affiche dans Actions.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Une pull request rouge a au moins une vérification en échec. Corriger la cause et attendre que la CI soit verte évite d’intégrer une régression dans `main`.

## 3. Sprint 2 : surveiller

Essai réalisé sur ce poste avec Docker Compose. L’API était accessible sur le port local 18070.

Trois lignes de `docker compose logs api` :

```
2026-12-03 10:25:53,340 INFO POST /v1/predict 200 19.9 ms
2026-12-03 10:25:53,366 INFO POST /v1/predict 200 15.7 ms
2026-12-03 10:26:02,093 INFO GET /stats 200 1.7 ms
```

Réponse de `GET /stats` après vos essais :

```
{"requests":102,"errors":0,"mean_latency_ms":24.9,"by_status":{"200":102}}
```

| Relevés envoyés | Commande | Sortie de `python -m maintai.drift` (variable, écart) | Code de sortie |
|---|---|---|---|
| 50 normaux | `python -m maintai.simulate --url http://127.0.0.1:18070` | `temperature_c` : 0,02 écart-type. Pas de dérive. | 0 |
| 50 plus chauds après les 50 normaux | `python -m maintai.simulate --url http://127.0.0.1:18070 --hotter 15 --seed 2` | `temperature_c` : 0,76 écart-type après 100 relevés. DÉRIVE. | 1 |

Le run de la pull request après le sprint 2 : lien, durée, résultat.

Le [run de la pull request après le sprint 2](https://github.com/chaimaaezzerag/Application-Intelligente-TP7/actions/runs/47085707560) a réussi en **2 min 59 s**. Le journal indique `50 passed, 4 warnings in 14.38s` pour pytest.

Le [run de vérification des six tests de surveillance](https://github.com/chaimaaezzerag/Application-Intelligente-TP7/actions/runs/47090019467) confirme `6 passed` pour ces tests et `50 passed` pour la suite complète.

## 4. Sprint 3 · Publication et déploiement

Le [mode opératoire](docs/adr/006-deploiement.md) décrit la récupération de l’image et de l’artefact et le retour arrière. Il faut Docker avec Compose, le fichier Compose, un .env créé sur place, le modèle et le CSV de référence. Le code source et un Python installé sur l’hôte sont superflus. Les contrôles à faire depuis un autre PC sont `/health`, l’interface sur le port 8501 et les prédictions de simulation. Le changement 0.5.0 → 0.5.1 → 0.5.0 se vérifie sur `/docs` avec un chronométrage à chaque étape.

Le lot chaud envoyé seul doit produire un écart plus fort qu’un journal qui mélange les relevés normaux et chauds, car la moyenne du mélange est plus proche de celle de référence.

Le déploiement Compose a été reproduit sur le poste local dans un dossier sans code source, avec les images construites localement et le modèle issu de l’entraînement local. L’API et l’interface étaient `Up`. L’analyse dans le conteneur de 50 relevés chauds seuls a donné un écart de **1,48** pour `temperature_c`, avec le message `DÉRIVE` et le code **1**.

| Étape locale | Valeur de `MAINTAI_IMAGE` | Version OpenAPI et modèle chargé | Temps |
|---|---|---|---:|
| Premier déploiement | `maintai:0.5.0` | `0.5.0`, oui | 5,94 s |
| Mise à jour | `maintai:tp7-validation-0.5.1` | `0.5.1`, oui | 5,19 s |
| Retour arrière | `maintai:0.5.0` | `0.5.0`, oui | 4,94 s |

Les images `ghcr.io/chaimaaezzerag/maintai:v0.5.0` et `ghcr.io/chaimaaezzerag/maintai:v0.5.1` sont accessibles publiquement. Le manifeste de la version 0.5.0 a été publié sous le nom exact demandé par le polycopié. Il correspond à l’image précédemment publiée sous `v0.5.0-tp7`. [Publication v0.5.0](https://github.com/chaimaaezzerag/Application-Intelligente-TP7/actions/runs/47170578847/job/144482508057) · [Publication v0.5.1](https://github.com/chaimaaezzerag/Application-Intelligente-TP7/actions/runs/47099829006/job/144231190334)

Lors d’un nouvel essai local, l’API a reçu 50 relevés à +15 °C. Le journal contenait alors 150 relevés. La commande de dérive exécutée dans le conteneur a indiqué `temperature_c : 1,02 — DÉRIVE` et a renvoyé le code 1.

### Essai avec le dossier autonome et les images publiques

Le dossier `maintai-prod` contient `compose.yaml`, le `.env` local et les dossiers `models/` et `data/` extraits de l’artefact. L’essai a été exécuté sur mon poste avec les images publiques GHCR. Streamlit a répondu `ok`. Le simulateur a envoyé 50 relevés à +15 °C, dont 16 alertes. Dans le conteneur, la commande de dérive a mesuré **1,48** pour `temperature_c` et renvoyé le code **1**.

| Étape sur ce poste | Image GHCR | Version OpenAPI avec modèle chargé | Durée |
|---|---|---|---:|
| Premier démarrage, téléchargement inclus | `ghcr.io/chaimaaezzerag/maintai:v0.5.0` | 0.5.0 | 399,19 s |
| Mise à jour, téléchargement inclus | `ghcr.io/chaimaaezzerag/maintai:v0.5.1` | 0.5.1 | 31,35 s |
| Retour arrière avec image en cache | `ghcr.io/chaimaaezzerag/maintai:v0.5.0` | 0.5.0 | 5,31 s |

**Essai sur deux PC**

Le déploiement, la surveillance et le retour arrière ont été vérifiés sur un seul poste. L’essai réseau sur un deuxième PC n’a pas été réalisé.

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

La [pull request finale du compte rendu](https://github.com/chaimaaezzerag/Application-Intelligente-TP7/pull/4) a passé la CI et a été fusionnée sur `main`. Le [tag final `tp7`](https://github.com/chaimaaezzerag/Application-Intelligente-TP7/tree/tp7) est publié sur GitHub.

[Pull request du sprint 2](https://github.com/chaimaaezzerag/Application-Intelligente-TP7/pull/1), [vérification des six tests](https://github.com/chaimaaezzerag/Application-Intelligente-TP7/pull/3) et [pull request de mise à jour vers 0.5.1](https://github.com/chaimaaezzerag/Application-Intelligente-TP7/pull/2) ont été fusionnées sur `main`.

Le dépôt public exclut les fichiers `.env`, les modèles, les journaux, la base MLflow et le CSV généré. Les fichiers `.env.example` contiennent des valeurs d’exemple. Le contrôle du contenu versionné n’a trouvé aucun motif de jeton GitHub, de clé AWS ou de clé privée.

## 9. Point à approfondir

La dérive des entrées mesure un changement statistique. Pour déterminer son effet sur le modèle, il faut des pannes observées et mesurer les performances sur cette période.

## Ticket de sortie

**Nom : Chaimaa EZZERAG** · **Groupe : G1**

1. La CI vérifie le style, l’entraînement, les tests et la construction de l’image. Les mesures sur le réseau du PC cible et sur les données réelles se font au déploiement.
2. Une image n’est publiée que pour une version identifiée par un tag `v*`, ce qui permet de retrouver et de redéployer une version testée.
3. Une réponse `/health` à `ok` indique que le service répond. Le champ `model_loaded` indique si le modèle est chargé. La qualité des prédictions doit être mesurée sur des observations puis suivie après le déploiement.
4. Il reste à déterminer quel écart de température entraîne une baisse significative du rappel pour des pannes réelles.
