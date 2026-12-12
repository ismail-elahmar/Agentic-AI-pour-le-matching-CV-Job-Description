# TalentBridge

TalentBridge est une plateforme de recrutement qui met en relation des candidats et des offres d’emploi. Un candidat crée son compte, complète son profil et dépose son CV ainsi que les justificatifs demandés. Un recruteur peut gérer les offres et lancer l’analyse d’une candidature.

L’application comprend une API FastAPI, une interface React, une base SQLite et un pipeline d’agents IA. Les CV PDF sont lus avec PyMuPDF ; les PDF scannés passent par Tesseract OCR. Les justificatifs PDF et image sont également traités par OCR.

## Fonctionnalités

- Inscription, connexion et gestion des rôles candidat et recruteur.
- Gestion du profil candidat, des diplômes et des pièces justificatives.
- Consultation des offres et dépôt de candidatures avec CV PDF.
- Extraction structurée des CV et des exigences des offres par Google Gemini.
- Extraction et vérification des justificatifs, calcul de correspondance et génération d’un rapport.
- Téléchargement authentifié des documents associés aux profils et candidatures.
- Stockage SQLite et fichiers persistants ; envoi de notifications facultatif par SMTP.

## Architecture

```text
Navigateur
   └── React + Vite (développement : 5173)
       └── API FastAPI (8000)
           ├── Agents IA (Gemini)
           ├── SQLite
           └── CV et justificatifs (storage/)
```

En mode Docker, Nginx sert le frontend sur le port `8080` et transmet les appels `/api/` au backend. Le backend n’est exposé qu’au réseau interne Docker. SQLite et les documents sont conservés dans `runtime/data/` et `runtime/storage/` sur l’hôte.

## Prérequis

### Lancement local

- Python 3.12 ou supérieur
- Node.js et npm
- Tesseract OCR avec les langues française et anglaise (`fra` et `eng`)
- Une clé Google Gemini valide pour le traitement par les agents IA

### Lancement avec Docker

- Docker Desktop démarré avec le moteur Linux
- Docker Compose v2 (`docker compose`)
- Une clé Google Gemini valide

Le Dockerfile installe Tesseract et les modèles `eng`, `fra` et `ara` dans le conteneur backend.

## Configuration des variables

Créez un fichier `.env` à la racine du dépôt. Ne publiez pas ce fichier et ne placez pas de vraies clés dans Git.

```env
GOOGLE_API_KEY=votre_cle_google_gemini
JWT_SECRET_KEY=une_cle_aleatoire_longue_et_secrete

# Facultatif en local : les valeurs Docker Compose sont définies dans docker-compose.yml.
DATABASE_PATH=./runtime/data/recruitment.db
APP_STORAGE_DIR=./runtime/storage
MAX_FILE_SIZE_MB=10

# Facultatif : sans SMTP, les notifications par e-mail ne sont pas envoyées.
SMTP_HOST=
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_FROM_EMAIL=
SMTP_USE_TLS=true
ADMIN_NOTIFICATION_EMAIL=
```

Générez une clé JWT avec PowerShell :

```powershell
py -c "import secrets; print(secrets.token_urlsafe(48))"
```

`TESSERACT_CMD` peut servir à indiquer explicitement le chemin de l’exécutable Tesseract si nécessaire. Par défaut, l’application utilise le chemin Windows connu s’il existe, ou l’exécutable dans le `PATH` sous Linux. La langue OCR est `fra+eng` par défaut et peut être changée avec `TESSERACT_LANG`.

## Démarrer en local

Depuis la racine du dépôt, créez et activez l’environnement Python :

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
```

Dans un premier terminal, démarrez l’API :

```powershell
py -m uvicorn api:app --reload
```

Dans un second terminal, démarrez le frontend :

```powershell
cd frontend
npm install
npm run dev
```

Ouvrez <http://localhost:5173>. Vite transmet automatiquement les requêtes `/api` à `http://127.0.0.1:8000`. La documentation interactive FastAPI est disponible sur <http://localhost:8000/docs>.

Pour créer le premier compte recruteur, depuis un terminal à la racine avec l’environnement Python activé :

```powershell
py create_admin.py
```

Le recruteur peut ensuite se connecter, créer ou publier des offres et lancer le traitement des candidatures. Une clé Gemini valide est nécessaire au traitement IA.

## Démarrer avec Docker Compose

Vérifiez que `.env` existe et contient au minimum `GOOGLE_API_KEY` et `JWT_SECRET_KEY`, puis, à la racine du dépôt :

```powershell
docker compose config
docker compose build
docker compose up -d
docker compose ps
```

Accès aux services :

- Application : <http://localhost:8080>
- API FastAPI via le proxy Nginx : les routes commencent par `/api/` (par exemple <http://localhost:8080/api/jobs>).

La documentation interactive (`/docs`) est disponible en lancement local sur le port `8000`. Le backend Docker n’expose pas ce port à l’hôte dans la configuration Compose actuelle.

Créer le compte recruteur dans le conteneur backend :

```powershell
docker compose exec backend python create_admin.py
```

Suivre les journaux ou arrêter les conteneurs :

```powershell
docker compose logs -f backend
docker compose logs -f frontend
docker compose down
```

Les volumes locaux `runtime/data/` et `runtime/storage/` persistent après `docker compose down` et un redémarrage. Ne lancez pas `docker compose down -v` si vous souhaitez garder les données ; cette configuration utilise des montages de dossiers locaux, et la suppression manuelle de ces dossiers effacerait les données.

## Organisation du dépôt

```text
Agents/                 Agents d’extraction, vérification, matching et rapport
auth/                   Authentification et contrôle d’accès
data/                   Données d’offres fournies pour import
frontend/               Application React et configuration Nginx
schema/                 Schémas de données structurées
services/               Pipeline qui orchestre les agents
utils/                  Lecture des CV, OCR, configuration LLM et e-mails
api.py                  Routes et application FastAPI
database.py             Persistance et accès SQLite
Dockerfile              Image du backend
docker-compose.yml      Backend, frontend, réseau et volumes
```

## Tests

Installez les dépendances de développement et lancez la suite :

```powershell
py -m pip install -r requirements-dev.txt
py -m pytest
```

Les appels aux agents nécessitent l’accès réseau à Gemini et une clé valide. Les tests API utilisent leur configuration de test définie dans `tests/`.

## Notes sur les données

- Le fichier `.env`, les bases SQLite, `runtime/`, `storage/` et les documents privés ne doivent pas être commités.
- Pour Docker, sauvegardez `runtime/data/` et `runtime/storage/` ensemble : les chemins de fichiers sont enregistrés dans SQLite.
- Les documents fournis par les candidats sont sensibles ; protégez les dossiers de données avec les permissions appropriées.
- Les scores et rapports assistent le recruteur et ne remplacent pas sa décision.
