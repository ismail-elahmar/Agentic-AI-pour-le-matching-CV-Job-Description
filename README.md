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

## Lancer l'application

Dans un premier terminal PowerShell, à la racine du dépôt :

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn api:app --reload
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
python create_admin.py
```

Les candidatures restent en attente jusqu'à ce qu'un recruteur lance leur analyse depuis son tableau de bord. Les résultats d'IA nécessitent une clé Gemini valide.
