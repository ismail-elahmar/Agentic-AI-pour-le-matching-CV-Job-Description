# Docker components — Recruitment Agents

Ce pack contient uniquement les composants Docker à copier dans le projet qui contient déjà `Agents/`, `schema/`, `utils/`, `backend/` et `frontend/`.

## Structure attendue à la racine

```text
Extraction_cv_agent/
├── Agents/
├── schema/
├── utils/
├── backend/
│   ├── app/
│   │   └── main.py
│   ├── requirements.txt
│   └── Dockerfile          # fourni ici
├── frontend/
│   ├── package.json
│   ├── index.html
│   ├── src/
│   └── Dockerfile          # fourni ici
├── uploads/
├── outputs/
├── docker-compose.yml      # fourni ici
├── .dockerignore           # fourni ici
└── .env                    # à créer localement
```

## Installation

1. Copie `docker-compose.yml` et `.dockerignore` à la racine.
2. Remplace/ajoute `backend/Dockerfile` et `frontend/Dockerfile`.
3. Copie `.env.example` vers `.env`.
4. Dans `.env`, ajoute ta vraie clé Gemini et un mot de passe PostgreSQL.
5. Vérifie que `backend/requirements.txt` contient toutes les dépendances de FastAPI **et** des agents (LangChain, Gemini, Pydantic, OCR/PDF, driver PostgreSQL si utilisé).
6. Vérifie que le backend expose `app` dans `backend/app/main.py`. Si ton point d'entrée est différent, adapte la commande `CMD` du Dockerfile.

## Commandes PowerShell (à la racine)

```powershell
Copy-Item .env.example .env
# Ouvre .env et renseigne GOOGLE_API_KEY et POSTGRES_PASSWORD

docker compose config
docker compose build
docker compose up -d
docker compose ps
```

Accès :
- Frontend : http://localhost:5173
- API : http://localhost:8000
- Swagger : http://localhost:8000/docs
- PostgreSQL depuis Windows : localhost:5433
- PostgreSQL depuis le backend : hôte `db`, port `5432`

Logs et arrêt :

```powershell
docker compose logs -f backend
docker compose logs -f frontend
docker compose logs -f db
docker compose down
```

Pour supprimer aussi les données PostgreSQL (attention, suppression définitive du volume) :

```powershell
docker compose down -v
```

## Important — adaptation obligatoire possible

Le Dockerfile backend utilise `uvicorn backend.app.main:app`. Il correspond au squelette d'intégration fourni précédemment (`backend/app/main.py`). Si tu utilises encore ton ancien backend avec `backend/main.py`, change la commande en `uvicorn backend.main:app` (à condition que ce fichier définisse bien `app`).

Le Dockerfile copie `Agents/`, `schema/` et `utils/` depuis la racine du dépôt : le `build.context` du service backend doit donc rester `.`.

Le frontend utilise Vite sur le port 5173. Le `vite.config.js` doit proxyfier `/api` vers `http://localhost:8000` pour le développement local dans ce pack. Pour un proxy Docker entre conteneurs, configure la cible `http://backend:8000` dans le conteneur frontend, ou utilise une URL d'API accessible au navigateur.

Le service PostgreSQL est inclus, mais cela ne modifie pas automatiquement le code backend pour créer les tables ou exécuter les migrations. Garde la configuration SQLAlchemy/migrations existante de ton application.
