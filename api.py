
import json
import logging
import mimetypes
import os
import secrets
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv

from fastapi import (
    FastAPI,
    BackgroundTasks,
    UploadFile,
    File,
    Form,
    HTTPException,
    Depends,
    status,
)
from fastapi.responses import FileResponse

from fastapi.middleware.cors import CORSMiddleware

from pydantic import BaseModel, Field, EmailStr, ValidationError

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
    get_admin_jobs,
    get_application,
    claim_application_for_processing,
    update_application,
    create_job,
    update_job,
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
from utils.email_service import send_email, smtp_is_configured


# ============================================================
# CONFIGURATION
# ============================================================

load_dotenv()
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent

STORAGE_DIR = Path(os.getenv("APP_STORAGE_DIR", BASE_DIR / "storage")).resolve()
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


class EducationRecord(BaseModel):
    level: Literal["Bac+2", "Bac+3", "Bac+5"]
    institution: str = Field(min_length=1, max_length=200)
    diploma: str = Field(min_length=1, max_length=200)
    graduation_year: int = Field(ge=1950, le=2100)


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
    location: str | None = None
    employment_type: str = "CDI"
    status: Literal["draft", "published"] = "draft"


class JobUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2)
    description: str | None = None
    required_skills: list[str] | None = None
    preferred_skills: list[str] | None = None
    min_experience_years: float | None = Field(default=None, ge=0)
    required_degree: str | None = None
    languages: list[str] | None = None
    location: str | None = None
    employment_type: str | None = None
    status: Literal["draft", "published", "closed"] | None = None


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

    content = await upload.read(MAX_FILE_SIZE + 1)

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

    signatures = {
        ".pdf": lambda data: data.startswith(b"%PDF-"),
        ".png": lambda data: data.startswith(b"\x89PNG\r\n\x1a\n"),
        ".jpg": lambda data: data.startswith(b"\xff\xd8\xff"),
        ".jpeg": lambda data: data.startswith(b"\xff\xd8\xff"),
        ".tiff": lambda data: data.startswith((b"II*\x00", b"MM\x00*")),
        ".docx": lambda data: data.startswith(b"PK\x03\x04"),
        ".txt": lambda data: _is_utf8_text(data),
    }
    if not signatures[extension](content):
        raise HTTPException(
            status_code=400,
            detail="Le contenu du fichier ne correspond pas à son extension."
        )

    filename = f"{secrets.token_hex(16)}{extension}"
    destination = directory / filename

    destination.write_bytes(content)

    return destination


def _is_utf8_text(content: bytes) -> bool:
    try:
        content.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def _private_file_response(path: str | Path, document_type: str) -> FileResponse:
    try:
        resolved = Path(path).resolve(strict=True)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="Document introuvable.") from error
    try:
        resolved.relative_to(STORAGE_DIR)
    except ValueError as error:
        raise HTTPException(status_code=404, detail="Document introuvable.") from error
    if not resolved.is_file():
        raise HTTPException(status_code=404, detail="Document introuvable.")

    media_type = mimetypes.guess_type(resolved.name)[0] or "application/octet-stream"
    return FileResponse(
        resolved,
        media_type=media_type,
        filename=f"{document_type}{resolved.suffix.lower()}",
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


# ============================================================
# CANDIDATE - PERSISTENT PROFILE
# ============================================================

REQUIRED_DIPLOMAS = {
    "Bac+2": ["diploma_bac2"],
    "Bac+3": ["diploma_bac2", "diploma_licence"],
    "Bac+5": ["diploma_bac2", "diploma_licence", "diploma_master"]
}

REQUIRED_EDUCATION_LEVELS = {
    "Bac+2": ["Bac+2"],
    "Bac+3": ["Bac+2", "Bac+3"],
    "Bac+5": ["Bac+2", "Bac+3", "Bac+5"],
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
    education_details: str = Form(...),
    diploma_bac2: UploadFile | None = File(None),
    diploma_licence: UploadFile | None = File(None),
    diploma_master: UploadFile | None = File(None),
    cin: UploadFile | None = File(None),
    user=Depends(require_candidate)
):
    if education_level not in REQUIRED_DIPLOMAS:
        raise HTTPException(status_code=400, detail="Niveau d'études invalide.")
    if not first_name.strip() or not last_name.strip() or not phone.strip():
        raise HTTPException(status_code=400, detail="Veuillez remplir les champs obligatoires.")
    try:
        raw_education_details = json.loads(education_details)
    except json.JSONDecodeError as error:
        raise HTTPException(status_code=422, detail="Les informations des formations sont invalides.") from error
    if not isinstance(raw_education_details, list):
        raise HTTPException(status_code=422, detail="Les informations des formations sont invalides.")
    try:
        education_records = [
            EducationRecord.model_validate(record)
            for record in raw_education_details
        ]
    except ValidationError as error:
        raise HTTPException(status_code=422, detail="Chaque formation doit préciser l'établissement, le diplôme et l'année.") from error
    if [record.level for record in education_records] != REQUIRED_EDUCATION_LEVELS[education_level]:
        raise HTTPException(
            status_code=422,
            detail="Veuillez renseigner chaque niveau de diplôme requis, dans l'ordre.",
        )
    if any(not record.institution.strip() or not record.diploma.strip() for record in education_records):
        raise HTTPException(status_code=422, detail="L'établissement et le diplôme ne peuvent pas être vides.")

    saved_paths = []
    uploads = {
        "diploma_bac2": diploma_bac2,
        "diploma_licence": diploma_licence,
        "diploma_master": diploma_master,
        "cin": cin,
    }
    required_documents = [*REQUIRED_DIPLOMAS[education_level], "cin"]
    old_documents = get_candidate_document_paths(user["id"])
    try:
        for doc_type in required_documents:
            upload = uploads[doc_type]
            if upload and upload.filename:
                extension = Path(upload.filename).suffix.lower()
                if doc_type.startswith("diploma") and extension != ".pdf":
                    raise HTTPException(status_code=400, detail="Les diplômes doivent être au format PDF.")
                if doc_type == "cin" and extension not in {".pdf", ".png", ".jpg", ".jpeg"}:
                    raise HTTPException(status_code=400, detail="La CIN doit être au format PDF, PNG ou JPG.")
                new_path = await store_upload(upload, DOCUMENT_DIR)
                saved_paths.append(new_path)
                upsert_candidate_document(user["id"], doc_type, new_path, upload.filename)
            elif doc_type not in old_documents:
                labels = {
                    "diploma_bac2": "Diplôme Bac+2",
                    "diploma_licence": "Diplôme Licence",
                    "diploma_master": "Diplôme Master Bac+5",
                    "cin": "CIN",
                }
                if doc_type in required_documents:
                    raise HTTPException(status_code=400, detail=f"Veuillez importer : {labels[doc_type]}.")

        highest_education = education_records[-1]
        data = {
            "first_name": first_name.strip(), "last_name": last_name.strip(),
            "phone": phone.strip(), "birth_date": birth_date, "gender": gender,
            "city": city.strip(), "address": address.strip(),
            "nationality": nationality.strip(), "education_level": education_level,
            "institution": highest_education.institution.strip(),
            "specialty": highest_education.diploma.strip(),
            "graduation_year": highest_education.graduation_year,
            "education_details": [
                {
                    "level": record.level,
                    "institution": record.institution.strip(),
                    "diploma": record.diploma.strip(),
                    "graduation_year": record.graduation_year,
                }
                for record in education_records
            ],
        }
        save_candidate_profile(user["id"], data)
        full_name = f"{first_name.strip()} {last_name.strip()}".strip()
        updated_user = update_user_profile(user["id"], full_name, user["email"])
        return {
            "message": "Profil candidat enregistré.",
            "profile": get_candidate_profile(user["id"]),
            "user": updated_user,
        }
    except Exception:
        for path in saved_paths:
            # Ne supprimer que les fichiers non référencés dans la base.
            current = get_candidate_document_paths(user["id"])
            if str(path) not in current.values():
                path.unlink(missing_ok=True)
        raise


@app.get("/api/candidate/documents/{document_type}")
def download_candidate_document(
    document_type: str,
    user=Depends(require_candidate),
):
    if document_type not in {"diploma_bac2", "diploma_licence", "diploma_master", "cin"}:
        raise HTTPException(status_code=404, detail="Document introuvable.")
    path = get_candidate_document_paths(user["id"]).get(document_type)
    if not path:
        raise HTTPException(status_code=404, detail="Document introuvable.")
    return _private_file_response(path, document_type)


# ============================================================
# CANDIDATE - SUBMIT APPLICATION
# ============================================================

@app.post("/api/applications", status_code=201)
async def submit_application(
    background_tasks: BackgroundTasks,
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
    required_docs = [*REQUIRED_DIPLOMAS.get(profile.get("education_level"), []), "cin"]
    profile_documents = get_candidate_document_paths(user["id"])
    missing = [doc for doc in required_docs if doc not in profile_documents]
    if missing:
        raise HTTPException(
            status_code=400,
            detail="Votre profil ne contient pas tous les documents requis (diplômes et CIN).",
        )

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
        requirements["job_title"] = job["title"]
        requirements["job_description"] = job.get("description") or ""

        application_id = create_application(
            candidate_name=user["full_name"],
            candidate_email=user["email"],
            job_title=job["title"],
            job_requirements=requirements,
            cv_path=cv_path,
            documents_paths=saved_documents,
            user_id=user["id"]
        )

        email_status = queue_application_emails(
            background_tasks,
            application_id,
            user["full_name"],
            user["email"],
            job["title"],
        )
        return {
            "message": "Candidature enregistrée avec succès.",
            "application_id": application_id,
            "status": "pending",
            "email_notifications": email_status,
        }

    except Exception:
        if cv_path:
            cv_path.unlink(missing_ok=True)

        # Ne jamais supprimer les diplômes du profil : ils sont partagés
        # entre plusieurs candidatures. Seul le CV de cette candidature est temporaire.
        raise


def queue_application_emails(
    background_tasks: BackgroundTasks,
    application_id: int,
    candidate_name: str,
    candidate_email: str,
    job_title: str,
) -> str:
    if not smtp_is_configured():
        logger.warning(
            "SMTP non configuré : notifications non envoyées pour la candidature %s",
            application_id,
        )
        return "not_configured"

    candidate_body = (
        f"Bonjour {candidate_name},\n\n"
        f"Votre candidature au poste « {job_title} » a bien été enregistrée. "
        "Elle est en attente d'examen par le recruteur.\n"
        f"Référence : {application_id}.\n"
    )
    background_tasks.add_task(
        send_email,
        candidate_email,
        f"Candidature reçue — {job_title}",
        candidate_body,
    )

    admin_email = os.getenv("ADMIN_NOTIFICATION_EMAIL")
    if not admin_email:
        logger.warning(
            "ADMIN_NOTIFICATION_EMAIL non configuré pour la candidature %s",
            application_id,
        )
        return "candidate_queued"

    admin_body = (
        f"Une nouvelle candidature a été reçue.\n\n"
        f"Candidat : {candidate_name}\n"
        f"Poste : {job_title}\n"
        f"Référence : {application_id}\n"
        "Le dossier attend le lancement manuel du traitement IA."
    )
    background_tasks.add_task(
        send_email,
        admin_email,
        f"Nouvelle candidature — {job_title}",
        admin_body,
    )
    return "queued"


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


@app.get("/api/candidate/applications/{application_id}/documents/{document_type}")
def download_candidate_application_document(
    application_id: int,
    document_type: str,
    user=Depends(require_candidate),
):
    application = get_application(application_id)
    if not application or application.get("user_id") != user["id"]:
        raise HTTPException(status_code=404, detail="Candidature introuvable.")

    if document_type == "cv":
        path = application["cv_path"]
    else:
        if document_type not in {"diploma_bac2", "diploma_licence", "diploma_master", "cin"}:
            raise HTTPException(status_code=404, detail="Document introuvable.")
        stored_paths = get_candidate_document_paths(user["id"])
        path = stored_paths.get(document_type)
        submitted_paths = set(json.loads(application["documents_paths"] or "[]"))
        if not path or path not in submitted_paths:
            raise HTTPException(status_code=404, detail="Document introuvable.")
    return _private_file_response(path, document_type)


# ============================================================
# CANDIDATE - APPLICATION RESULTS
# ============================================================

def candidate_safe_results(results: dict | None) -> dict | None:
    if not isinstance(results, dict):
        return None

    matching = results.get("matching_result") or {}
    report = results.get("final_report") or {}
    verification = results.get("verification_result") or {}
    criteria = matching.get("criteria_scores") or report.get("criteria_scores") or {}
    document_status = verification.get("verification_status")

    return {
        "matching_result": {
            "global_score": matching.get("global_score", report.get("global_score")),
            "criteria_scores": {
                key: criteria.get(key)
                for key in (
                    "required_skills",
                    "experience",
                    "degree",
                    "preferred_skills",
                    "languages",
                    "documents",
                )
                if key in criteria
            },
            "matched_skills": matching.get("matched_skills", []),
            "missing_skills": matching.get("missing_skills", []),
            "matched_preferred_skills": matching.get("matched_preferred_skills", []),
            "missing_preferred_skills": matching.get("missing_preferred_skills", []),
        },
        "final_report": {
            "global_score": report.get("global_score", matching.get("global_score")),
            "assessment": report.get("assessment"),
            "strengths": matching.get("matched_skills", []),
            "improvement_points": matching.get("missing_skills", []),
            "document_verification": {
                "status": "reviewed" if document_status == "verified" else "to_review",
            },
            "disclaimer": (
                "Ce résultat est une aide à la préparation de votre candidature. "
                "La vérification détaillée du dossier reste réservée au recruteur."
            ),
        },
    }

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

    application["results"] = candidate_safe_results(application.get("results"))
    application.pop("error", None)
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
        "languages": data.languages,
        "location": data.location,
        "employment_type": data.employment_type,
    }

    job_id = create_job(
        data.title,
        data.description,
        requirements,
        data.status,
    )

    return {
        "message": "Offre enregistrée.",
        "job_id": job_id,
        "status": data.status,
    }


@app.get("/api/admin/jobs")
def admin_jobs(user=Depends(require_admin)):
    return get_admin_jobs()


@app.patch("/api/admin/jobs/{job_id}")
def admin_update_job(
    job_id: int,
    data: JobUpdate,
    user=Depends(require_admin),
):
    job = get_job(job_id, published_only=False)
    if not job:
        raise HTTPException(status_code=404, detail="Offre introuvable.")

    requirements = json.loads(job["requirements"] or "{}")
    changes = data.model_dump(exclude_unset=True)
    title = changes.get("title") or job["title"]
    description = (
        changes["description"]
        if changes.get("description") is not None
        else job.get("description") or ""
    )
    new_status = changes.get("status") or job["status"]
    for field in (
        "required_degree",
        "min_experience_years",
        "required_skills",
        "preferred_skills",
        "languages",
        "location",
        "employment_type",
    ):
        if field in changes and changes[field] is not None:
            requirements[field] = changes[field]
    for field in ("required_degree", "location", "employment_type"):
        if field in changes:
            requirements[field] = changes[field]
    requirements["job_title"] = title

    if not update_job(job_id, title, description, requirements, new_status):
        raise HTTPException(status_code=404, detail="Offre introuvable.")
    return {"message": "Offre mise à jour.", "job_id": job_id, "status": new_status}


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

def process_application_in_background(application_data):
    application_id = application_data["id"]
    try:
        results = run_all_agents(application_data)
        update_application(application_id, "completed", results=results)
        logger.info("Analysis completed for application %s", application_id)
    except Exception as error:
        logger.exception("Analysis failed for application %s", application_id)
        update_application(
            application_id,
            "failed",
            error=f"{type(error).__name__}: {error}",
        )


@app.post(
    "/api/admin/applications/{application_id}/process",
    status_code=status.HTTP_202_ACCEPTED,
)
def process_application(
    application_id: int,
    background_tasks: BackgroundTasks,
    user=Depends(require_admin)
):

    application = get_application(application_id)

    if not application:
        raise HTTPException(
            status_code=404,
            detail="Candidature introuvable."
        )

    if application["status"] == "completed":
        raise HTTPException(
            status_code=409,
            detail="Cette candidature a déjà été traitée."
        )

    application_data = {
        "id": application["id"],
        "candidate_name": application["candidate_name"],
        "job_title": application["job_title"],
        "cv_path": application["cv_path"],
        "documents_paths": json.loads(
            application["documents_paths"]
        ),
        "job_requirements": json.loads(
            application["job_requirements"]
        )
    }

    if not claim_application_for_processing(application_id):
        raise HTTPException(
            status_code=409,
            detail="Cette candidature est déjà en cours ou n'est pas relançable."
        )

    background_tasks.add_task(process_application_in_background, application_data)
    return {
        "message": "Le traitement a été lancé.",
        "application_id": application_id,
        "status": "processing",
    }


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


@app.get("/api/admin/applications/{application_id}/documents/{document_type}")
def download_admin_application_document(
    application_id: int,
    document_type: str,
    user=Depends(require_admin),
):
    application = get_application(application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Candidature introuvable.")

    if document_type == "cv":
        path = application["cv_path"]
    else:
        if document_type not in {"diploma_bac2", "diploma_licence", "diploma_master", "cin"}:
            raise HTTPException(status_code=404, detail="Document introuvable.")
        stored_paths = get_candidate_document_paths(application["user_id"])
        path = stored_paths.get(document_type)
        submitted_paths = set(json.loads(application["documents_paths"] or "[]"))
        if not path or path not in submitted_paths:
            raise HTTPException(status_code=404, detail="Document introuvable.")

    return _private_file_response(path, document_type)


@app.get("/api/admin/applications/{application_id}/documents")
def list_admin_application_documents(
    application_id: int,
    user=Depends(require_admin),
):
    application = get_application(application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Candidature introuvable.")

    documents = [{
        "type": "cv",
        "filename": Path(application["cv_path"]).name,
        "label": "le CV",
    }]
    submitted_paths = set(json.loads(application["documents_paths"] or "[]"))
    stored_paths = get_candidate_document_paths(application["user_id"])
    labels = {
        "diploma_bac2": "le diplôme Bac+2",
        "diploma_licence": "le diplôme Licence",
        "diploma_master": "le diplôme Master",
        "cin": "la CIN",
    }
    for document_type, path in stored_paths.items():
        if document_type in labels and path in submitted_paths:
            documents.append({
                "type": document_type,
                "filename": Path(path).name,
                "label": labels[document_type],
            })
    return {"documents": documents}
