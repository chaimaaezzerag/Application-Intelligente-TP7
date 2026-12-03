# Compte rendu · TP7 — Intégration continue, surveillance et déploiement

**Chaimaa EZZERAG** · 3 décembre 2026

## 1. Mise en place

Le projet est dans `TP/TP7`. Le [workflow](../../.github/workflows/ci.yml) est dans `.github/workflows/ci.yml` depuis la racine du dépôt. La [pull request du TP](https://github.com/chaimaaezzerag/Application-Intelligente-TP7/pull/1) cible `main`.

## 2. Sprint 1 · Intégration continue

Le job `test` installe les dépendances puis le package, lance Ruff, génère les données, entraîne le modèle et exécute pytest. Il dépose le modèle et le CSV dans `maintai-modele`. Le job `image` attend le succès du premier job, construit l’image, puis la publie sur GHCR si la référence commence par `refs/tags/v`.

Le fichier complet est [disponible dans le dépôt](../../.github/workflows/ci.yml).

Si le workflow reste sous `TP/TP7/.github/workflows/`, GitHub Actions ne le détecte pas et l’onglet Actions n’affiche aucun run pour ce fichier. Fusionner une pull request rouge ferait entrer sur `main` du code dont les vérifications échouent. Une étape pytest en échec empêche l’envoi de l’artefact et le démarrage du job image.

## 3. Sprint 2 · Surveillance

Le middleware chronomètre chaque passage, enregistre le code HTTP et journalise la méthode, le chemin, le statut et la durée. Les prédictions réussies alimentent le journal JSONL. La dérive divise l’écart absolu des moyennes par l’écart-type de référence et déclenche un signal au-delà de 0,5, avec au moins 30 relevés.

## 4. Sprint 3 · Publication et déploiement

Le [mode opératoire](docs/adr/006-deploiement.md) décrit la récupération de l’image et de l’artefact et le retour arrière. Il faut Docker avec Compose, le fichier Compose, un .env créé sur place, le modèle et le CSV de référence. Le code source et un Python installé sur l’hôte sont superflus. Les contrôles à faire depuis un autre PC sont `/health`, l’interface sur le port 8501 et les prédictions de simulation. Le changement 0.5.0 → 0.5.1 → 0.5.0 se vérifie sur `/docs` avec un chronométrage à chaque étape.

Le lot chaud envoyé seul doit produire un écart plus fort qu’un journal qui mélange les relevés normaux et chauds, car la moyenne du mélange est plus proche de celle de référence.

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

Les résultats d’exécution sont consignés dans cette section au fur et à mesure des vérifications.

## 9. Point à approfondir

La dérive des entrées mesure un changement statistique. Pour déterminer son effet sur le modèle, il faut des pannes observées et mesurer les performances sur cette période.
