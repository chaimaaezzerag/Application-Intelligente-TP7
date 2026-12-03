# ADR 006 · Déploiement de MaintAI avec Docker Compose et GHCR

## Contexte

Il faut déployer la version testée de l’API et de l’interface sur un deuxième PC Docker, puis pouvoir revenir à une version précédente.

## Décision

GitHub Actions publie une image `ghcr.io/chaimaaezzerag/maintai:<tag>` après réussite du job de test sur un tag `v*`. Le même run produit l’artefact `maintai-modele`, qui réunit le modèle, ses métadonnées et le CSV synthétique de référence. Le propriétaire du paquet règle sa visibilité en public pour autoriser le téléchargement du TP.

Sur le PC de déploiement, copier `deploy/compose.yaml` et `deploy/.env.example`. Créer le .env local avec le tag voulu et une clé propre à cette installation. Extraire les dossiers `models/` et `data/` de l’artefact du même tag à côté de Compose, puis lancer `docker compose pull` et `docker compose up -d`. Vérifier `/health` et la version affichée sur `/docs`.

Pour revenir en arrière, remettre le tag et l’artefact de l’ancienne version, relancer Compose puis vérifier que le modèle se charge et que la version attendue répond. Les journaux sont dans un volume local et peuvent être archivés ou séparés entre versions pour comparer les fenêtres de dérive.

## Conséquences

Le PC cible a besoin de Docker avec Compose, d’un accès au registre et des fichiers de déploiement. Les images et artefacts de chaque version doivent rester disponibles et appariés. La récupération du modèle et la configuration locale demandent une intervention manuelle. Le journal local permet un diagnostic simple de la dérive et nécessite une politique de rotation si le service reste en ligne.
