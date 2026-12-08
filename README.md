# TalentBridge

Plateforme de recrutement avec API FastAPI, agents d'analyse CV et interface React.

## Prérequis

- Python 3.12
- Node.js et npm
- Tesseract OCR avec les modèles `eng` et `fra` pour l'analyse des documents
- Une clé Google Gemini pour exécuter les agents IA

## Configuration locale

À la racine du projet, crée un fichier `.env` contenant :

```env
GOOGLE_API_KEY=votre_cle_gemini
JWT_SECRET_KEY=une_cle_aleatoire_d_au_moins_32_caracteres
```

La clé JWT peut être générée avec :

```powershell
py -c "import secrets; print(secrets.token_urlsafe(48))"
```

Variables facultatives pour le stockage et les notifications :

```env
DATABASE_PATH=chemin_vers_la_base_sqlite
APP_STORAGE_DIR=chemin_vers_le_stockage_prive
MAX_FILE_SIZE_MB=10
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_FROM_EMAIL=talentbridge@example.com
SMTP_USE_TLS=true
ADMIN_NOTIFICATION_EMAIL=recruteur@example.com
```

Sans configuration SMTP, les candidatures sont bien enregistrées, mais aucun e-mail n'est envoyé. Les documents sont servis par des routes authentifiées et le stockage local n'est pas chiffré au repos : protège le dossier de stockage et la base avec les contrôles du système d'exploitation.

## Lancer l'application

Dans un premier terminal PowerShell, à la racine du dépôt :

```powershell
.\.venv\Scripts\Activate.ps1
py -m uvicorn api:app --reload
```

Dans un second terminal :

```powershell
cd frontend
npm install
npm run dev
```

Ouvre ensuite <http://localhost:5173>. Vite transmet les appels `/api` à l'API FastAPI sur le port `8000`.

Pour créer un compte recruteur, ouvre un troisième terminal à la racine :

```powershell
.\.venv\Scripts\Activate.ps1
py create_admin.py
```

Les candidatures restent en attente jusqu'à ce qu'un recruteur lance leur analyse depuis son tableau de bord. Les résultats d'IA nécessitent une clé Gemini valide.

## Tests

Installe les dépendances de développement puis exécute uniquement la suite isolée (base SQLite temporaire, sans appels à Gemini) :

```powershell
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements-dev.txt
py -m pytest
```

## Jeu de démonstration

Dans une nouvelle session PowerShell, configure une base et un stockage dédiés au jeu synthétique. Garde ces variables dans cette session pour lancer l'API sur ces données :

```powershell
.\.venv\Scripts\Activate.ps1
$env:DATABASE_PATH = (Join-Path $PWD 'demo-data\recruitment.db')
$env:APP_STORAGE_DIR = (Join-Path $PWD 'demo-data\storage')
py .\scripts\create_demo_data.py
py -m uvicorn api:app --reload
```

Le script crée cinq profils et candidatures fictifs, des CV, diplômes et CIN synthétiques ainsi que deux offres. Il demande un mot de passe temporaire commun aux cinq comptes candidats; les identifiants sont en `example.test`. Les fichiers et la base sont ignorés par Git. Les agents Gemini ne sont pas exécutés à la génération; un recruteur peut lancer l'analyse depuis le tableau de bord.

## Parcours académique du profil candidat

Le niveau Bac+3 demande les informations Bac+2 et Bac+3; le niveau Bac+5 demande aussi le diplôme Bac+5. Pour chaque niveau, le candidat renseigne l’établissement, l’intitulé du diplôme et l’année. Les formations sont conservées séparément dans `candidate_education`; les profils existants restent lisibles et peuvent compléter les niveaux manquants lors de leur prochaine modification.

## Photos du bandeau d’accueil

Les photos du carrousel sont stockées localement dans `frontend/src/assets/` et proviennent d’Unsplash. Elles sont utilisées selon la [licence Unsplash](https://unsplash.com/license) :

- [Réunion professionnelle](https://images.unsplash.com/photo-1551836022-d5d88e9218df)
- [Professionnel de santé](https://images.unsplash.com/photo-1612349317150-e413f6a5b16d)
- [Ingénierie industrielle](https://images.unsplash.com/photo-1581091226825-a6a2a5aee158)
- [Équipe technologique](https://images.unsplash.com/photo-1521737711867-e3b97375f902)
- [Portrait professionnel](https://images.unsplash.com/photo-1573496359142-b8d87734a5a2)

## Apparence

Le bouton dans l’en-tête permet de passer du thème clair au thème sombre. La préférence est conservée dans le navigateur; lors de la première visite, l’application suit le thème du système. Les cartes d’offres se dévoilent en séquence lorsque l’utilisateur les atteint en faisant défiler la page.
