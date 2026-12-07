
import os
import json
import secrets
from pathlib import Path

from dotenv import load_dotenv

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form,
    HTTPException,
    Depends
)

from fastapi.middleware.cors import CORSMiddleware

from pydantic import BaseModel, Field, EmailStr

from database import (
    init_db,
    create_user,
    get_user_by_email,
    get_public_jobs,
    get_job,
    create_application,
    get_candidate_applications,
    get_candidate_application,
    get_candidate_application_results,
    get_all_applications,
    get_application,
    update_application,
    create_job,
    update_user_profile,
    update_user_password,
    get_candidate_profile,
    save_candidate_profile,
    upsert_candidate_document,
    get_candidate_document_paths
)

from auth.security import (
    hash_password,
    verify_password,
    create_access_token
)

from auth.dependencies import (
    get_current_user,
    require_candidate,
    require_admin
)

from services.agent_pipeline import run_all_agents


# ============================================================
# CONFIGURATION
# ============================================================

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

STORAGE_DIR = BASE_DIR / "storage"
CV_DIR = STORAGE_DIR / "cvs"
DOCUMENT_DIR = STORAGE_DIR / "documents"

CV_DIR.mkdir(parents=True, exist_ok=True)
DOCUMENT_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = (
    int(os.getenv("MAX_FILE_SIZE_MB", "10")) * 1024 * 1024
)

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".png",
    ".jpg",
    ".jpeg"
}


# ============================================================
# FASTAPI
# ============================================================

app = FastAPI(
    title="TalentBridge API",
    description="Plateforme de recrutement avec cinq agents IA",
    version="2.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.on_event("startup")
def startup():
    init_db()


# ============================================================
# SCHEMAS
# ============================================================

class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ProfileUpdateRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr


class PasswordUpdateRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=72)


class JobCreate(BaseModel):
    title: str = Field(min_length=2)
    description: str = ""
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    min_experience_years: float = Field(default=0, ge=0)
    required_degree: str | None = None
    languages: list[str] = Field(default_factory=list)


# ============================================================
# PUBLIC
# ============================================================

@app.get("/")
def home():
    return {
        "message": "TalentBridge API is running"
    }


@app.get("/api/jobs")
def jobs():
    return get_public_jobs()


# ============================================================
# AUTHENTICATION
# ============================================================

@app.post("/api/auth/register", status_code=201)
def register(data: RegisterRequest):

    if get_user_by_email(data.email):
        raise HTTPException(
            status_code=409,
            detail="Cette adresse e-mail est déjà utilisée."
        )

    user_id = create_user(
        full_name=data.full_name.strip(),
        email=str(data.email).strip().lower(),
        password_hash=hash_password(data.password),
        role="candidate"
    )

    token = create_access_token(user_id, "candidate")

    return {
        "message": "Compte candidat créé avec succès.",
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user_id,
            "full_name": data.full_name.strip(),
            "email": str(data.email).strip().lower(),
            "role": "candidate"
        }
    }


@app.post("/api/auth/login")
def login(data: LoginRequest):

    user = get_user_by_email(data.email)

    if not user or not verify_password(
        data.password,
        user["password_hash"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Adresse e-mail ou mot de passe incorrect."
        )

    token = create_access_token(
        user["id"],
        user["role"]
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "full_name": user["full_name"],
            "email": user["email"],
            "role": user["role"]
        }
    }


@app.get("/api/auth/me")
def current_user(user=Depends(get_current_user)):
    return user


# ============================================================
# CANDIDATE - FILE UPLOAD
# ============================================================

async def store_upload(upload: UploadFile, directory: Path):

    extension = Path(
        upload.filename or ""
    ).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Format de fichier non autorisé : {extension}"
        )

    content = await upload.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Le fichier est vide."
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Fichier trop volumineux."
        )

    filename = f"{secrets.token_hex(16)}{extension}"
    destination = directory / filename

    destination.write_bytes(content)

    return destination


# ============================================================
# CANDIDATE - PERSISTENT PROFILE
# ============================================================

REQUIRED_DIPLOMAS = {
    "Bac+2": ["diploma_bac2"],
    "Bac+3": ["diploma_bac2", "diploma_licence"],
    "Bac+5": ["diploma_bac2", "diploma_licence", "diploma_master"]
}


@app.get("/api/candidate/profile")
def candidate_profile(user=Depends(require_candidate)):
    profile = get_candidate_profile(user["id"])
    return {"profile": profile}


@app.put("/api/candidate/profile")
async def save_candidate_profile_route(
    first_name: str = Form(...),
    last_name: str = Form(...),
    phone: str = Form(...),
    birth_date: str = Form(...),
    gender: str = Form(...),
    city: str = Form(...),
    address: str = Form(""),
    nationality: str = Form(...),
    education_level: str = Form(...),
    institution: str = Form(...),
    specialty: str = Form(...),
    graduation_year: int = Form(...),
    diploma_bac2: UploadFile | None = File(None),
    diploma_licence: UploadFile | None = File(None),
    diploma_master: UploadFile | None = File(None),
    user=Depends(require_candidate)
):
    if education_level not in REQUIRED_DIPLOMAS:
        raise HTTPException(status_code=400, detail="Niveau d'études invalide.")
    if not first_name.strip() or not last_name.strip() or not phone.strip():
        raise HTTPException(status_code=400, detail="Veuillez remplir les champs obligatoires.")

    saved_paths = []
    uploads = {
        "diploma_bac2": diploma_bac2,
        "diploma_licence": diploma_licence,
        "diploma_master": diploma_master
    }
    old_documents = get_candidate_document_paths(user["id"])
    try:
        for doc_type in REQUIRED_DIPLOMAS[education_level]:
            upload = uploads[doc_type]
            if upload and upload.filename:
                if Path(upload.filename).suffix.lower() != ".pdf":
                    raise HTTPException(status_code=400, detail="Les diplômes doivent être au format PDF.")
                new_path = await store_upload(upload, DOCUMENT_DIR)
                saved_paths.append(new_path)
                # L'ancien fichier est conservé : une candidature antérieure peut encore le référencer.
                upsert_candidate_document(user["id"], doc_type, new_path, upload.filename)
            elif doc_type not in old_documents:
                labels = {
                    "diploma_bac2": "Diplôme Bac+2",
                    "diploma_licence": "Diplôme Licence",
                    "diploma_master": "Diplôme Master Bac+5"
                }
                raise HTTPException(status_code=400, detail=f"Veuillez importer : {labels[doc_type]}.")

        data = {
            "first_name": first_name.strip(), "last_name": last_name.strip(),
            "phone": phone.strip(), "birth_date": birth_date, "gender": gender,
            "city": city.strip(), "address": address.strip(),
            "nationality": nationality.strip(), "education_level": education_level,
            "institution": institution.strip(), "specialty": specialty.strip(),
            "graduation_year": graduation_year
        }
        save_candidate_profile(user["id"], data)
        full_name = f"{first_name.strip()} {last_name.strip()}".strip()
        updated_user = update_user_profile(user["id"], full_name, user["email"])
        return {"message": "Profil candidat enregistré.", "profile": get_candidate_profile(user["id"]), "user": updated_user}
    except Exception:
        for path in saved_paths:
            # Ne supprimer que les fichiers non référencés dans la base.
            current = get_candidate_document_paths(user["id"])
            if str(path) not in current.values():
                path.unlink(missing_ok=True)
        raise


# ============================================================
# CANDIDATE - SUBMIT APPLICATION
# ============================================================

@app.post("/api/applications", status_code=201)
async def submit_application(
    job_id: int = Form(...),
    cv: UploadFile = File(...),
    user=Depends(require_candidate)
):

    job = get_job(job_id)

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Offre introuvable ou non publiée."
        )

    cv_path = None
    saved_documents = []

    profile = get_candidate_profile(user["id"])
    if not profile:
        raise HTTPException(status_code=400, detail="Veuillez compléter votre profil candidat avant de postuler.")
    required_docs = REQUIRED_DIPLOMAS.get(profile.get("education_level"), [])
    profile_documents = get_candidate_document_paths(user["id"])
    missing = [doc for doc in required_docs if doc not in profile_documents]
    if missing:
        raise HTTPException(status_code=400, detail="Votre profil ne contient pas tous les diplômes obligatoires.")

    try:

        if Path(cv.filename or "").suffix.lower() != ".pdf":
            raise HTTPException(
                status_code=400,
                detail="Le CV doit être un fichier PDF."
            )

        cv_path = await store_upload(cv, CV_DIR)

        # Les diplômes enregistrés dans le profil sont réutilisés pour cette candidature.
        saved_documents = [Path(profile_documents[key]) for key in required_docs]

        requirements = json.loads(
            job["requirements"]
        )

        application_id = create_application(
            candidate_name=user["full_name"],
            candidate_email=user["email"],
            job_title=job["title"],
            job_requirements=requirements,
            cv_path=cv_path,
            documents_paths=saved_documents,
            user_id=user["id"]
        )

        return {
            "message": "Candidature enregistrée avec succès.",
            "application_id": application_id,
            "status": "pending"
        }

    except Exception:
        if cv_path:
            cv_path.unlink(missing_ok=True)

        # Ne jamais supprimer les diplômes du profil : ils sont partagés
        # entre plusieurs candidatures. Seul le CV de cette candidature est temporaire.
        raise


# ============================================================
# CANDIDATE - APPLICATION LIST
# ============================================================

@app.get("/api/candidate/applications")
def candidate_applications(
    user=Depends(require_candidate)
):
    return get_candidate_applications(user["id"])


@app.get("/api/candidate/applications/{application_id}")
def candidate_application(
    application_id: int,
    user=Depends(require_candidate)
):

    application = get_candidate_application(
        application_id,
        user["id"]
    )

    if not application:
        raise HTTPException(
            status_code=404,
            detail="Candidature introuvable."
        )

    return application


# ============================================================
# CANDIDATE - APPLICATION RESULTS
# ============================================================

@app.get("/api/candidate/applications/{application_id}/results")
def candidate_application_results(
    application_id: int,
    user=Depends(require_candidate)
):

    application = get_candidate_application_results(
        application_id,
        user["id"]
    )

    if not application:
        raise HTTPException(
            status_code=404,
            detail="Candidature introuvable."
        )

    if application["status"] != "completed":
        raise HTTPException(
            status_code=409,
            detail="Le traitement de cette candidature n'est pas terminé."
        )

    return application


# ============================================================
# CANDIDATE - UPDATE PROFILE
# ============================================================

# ============================================================
# CANDIDATE - UPDATE PASSWORD
# ============================================================

@app.put("/api/candidate/password")
def update_candidate_password(
    data: PasswordUpdateRequest,
    user=Depends(require_candidate)
):

    stored_user = get_user_by_email(user["email"])

    if not stored_user or not verify_password(
        data.current_password,
        stored_user["password_hash"]
    ):
        raise HTTPException(
            status_code=400,
            detail="Votre mot de passe actuel est incorrect."
        )

    update_user_password(
        user["id"],
        hash_password(data.new_password)
    )

    return {
        "message": "Mot de passe modifié avec succès."
    }


# ============================================================
# ADMIN - CREATE JOB
# ============================================================

@app.post("/api/admin/jobs")
def admin_create_job(
    data: JobCreate,
    user=Depends(require_admin)
):

    requirements = {
        "job_title": data.title,
        "required_skills": data.required_skills,
        "preferred_skills": data.preferred_skills,
        "min_experience_years": data.min_experience_years,
        "required_degree": data.required_degree,
        "languages": data.languages
    }

    job_id = create_job(
        data.title,
        data.description,
        requirements
    )

    return {
        "message": "Offre créée avec succès.",
        "job_id": job_id
    }


# ============================================================
# ADMIN - APPLICATIONS
# ============================================================

@app.get("/api/admin/applications")
def admin_applications(
    user=Depends(require_admin)
):
    return get_all_applications()


# ============================================================
# ADMIN - PROCESS APPLICATION
# ============================================================

@app.post("/api/admin/applications/{application_id}/process")
def process_application(
    application_id: int,
    user=Depends(require_admin)
):

    application = get_application(application_id)

    if not application:
        raise HTTPException(
            status_code=404,
            detail="Candidature introuvable."
        )

    if application["status"] == "processing":
        raise HTTPException(
            status_code=409,
            detail="Traitement déjà en cours."
        )

    if application["status"] == "completed":
        raise HTTPException(
            status_code=409,
            detail="Cette candidature a déjà été traitée."
        )

    application_data = {
        "id": application["id"],
        "candidate_name": application["candidate_name"],
        "cv_path": application["cv_path"],
        "documents_paths": json.loads(
            application["documents_paths"]
        ),
        "job_requirements": json.loads(
            application["job_requirements"]
        )
    }

    update_application(
        application_id,
        "processing"
    )

    try:

        # Les cinq agents existants sont exécutés ici.
        results = run_all_agents(application_data)

        update_application(
            application_id,
            "completed",
            results=results
        )

        return {
            "message": "Les cinq agents ont terminé le traitement.",
            "application_id": application_id,
            "global_score": results["matching_result"]["global_score"],
            "matching_result": results["matching_result"],
            "final_report": results["final_report"]
        }

    except Exception as error:

        update_application(
            application_id,
            "failed",
            error=str(error)
        )

        raise HTTPException(
            status_code=500,
            detail=f"Erreur du pipeline : {str(error)}"
        )


# ============================================================
# ADMIN - APPLICATION RESULTS
# ============================================================

@app.get("/api/admin/applications/{application_id}/results")
def application_results(
    application_id: int,
    user=Depends(require_admin)
):

    application = get_application(application_id)

    if not application:
        raise HTTPException(
            status_code=404,
            detail="Candidature introuvable."
        )

    return {
        "application_id": application_id,
        "status": application["status"],
        "error": application["error"],
        "results": (
            json.loads(application["results"])
            if application["results"]
            else None
        )
    }
