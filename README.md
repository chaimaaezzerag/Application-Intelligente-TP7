# Application intelligente · TP7

MaintAI prédit les pannes à partir de relevés synthétiques. Le code, les tests, l’interface et les configurations Docker sont dans [TP/TP7](TP/TP7).

## Installation et lancement

Depuis la racine du dépôt, sous PowerShell avec Python 3.11 et Docker Desktop démarré :

```powershell
cd TP/TP7
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e .
ruff check maintai tests ui
python -m maintai.dataset
python -m maintai.train
python -m pytest
Copy-Item .env.example .env
```

Remplacez la valeur de `MAINTAI_API_KEY` dans le fichier local `.env`, puis lancez :

```powershell
docker compose up -d --build
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:8000/stats
docker compose logs api
```

L’API est documentée sur [Swagger](http://localhost:8000/docs) et l’interface est disponible sur [Streamlit](http://localhost:8501). Entrez la clé locale dans l’interface pour tester les prédictions.

```powershell
$env:MAINTAI_API_KEY = Read-Host 'Clé locale de MaintAI'
python -m maintai.simulate
python -m maintai.drift
python -m maintai.simulate --hotter 15 --seed 2
python -m maintai.drift
Remove-Item Env:MAINTAI_API_KEY
docker compose down
```

Le workflow dans [`.github/workflows/ci.yml`](.github/workflows/ci.yml) vérifie le style, entraîne le modèle et lance les tests. Après succès, il construit l’image Docker. Un tag de version `v*` déclenche aussi la publication GHCR.

Les résultats mesurés figurent dans le [compte rendu](TP/TP7/COMPTE_RENDU.md). Les étapes de déploiement et de retour arrière sont dans l’[ADR 006](TP/TP7/docs/adr/006-deploiement.md).
