
import sqlite3
import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("DATABASE_PATH", BASE_DIR / "recruitment.db")).resolve()


# ============================================================
# CONNECTION
# ============================================================

def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# ============================================================
# INITIALIZATION
# ============================================================

def init_db():
    with get_connection() as db:

        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'candidate'
                    CHECK(role IN ('candidate', 'admin')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                external_job_id TEXT UNIQUE,
                title TEXT NOT NULL,
                description TEXT,
                requirements TEXT NOT NULL,
                required_degree TEXT,
                min_experience_years INTEGER DEFAULT 0,
                required_skills TEXT,
                preferred_skills TEXT,
                languages TEXT,
                location TEXT,
                employment_type TEXT,
                status TEXT DEFAULT 'published',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Migration des anciennes tables jobs
        job_columns = {
            row["name"]
            for row in db.execute(
                "PRAGMA table_info(jobs)"
            ).fetchall()
        }

        new_job_columns = {
            "external_job_id": "TEXT",
            "required_degree": "TEXT",
            "min_experience_years": "INTEGER DEFAULT 0",
            "required_skills": "TEXT",
            "preferred_skills": "TEXT",
            "languages": "TEXT",
            "location": "TEXT",
            "employment_type": "TEXT",
            "status": "TEXT DEFAULT 'published'",
        }

        for column, column_type in new_job_columns.items():
            if column not in job_columns:
                db.execute(
                    f"ALTER TABLE jobs ADD COLUMN {column} {column_type}"
                )

        db.execute("""
            UPDATE jobs
            SET status = 'published'
            WHERE status IS NULL OR status = ''
        """)

        db.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_jobs_external_job_id
            ON jobs(external_job_id)
            WHERE external_job_id IS NOT NULL
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS candidate_profiles (
                user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
                first_name TEXT NOT NULL DEFAULT '',
                last_name TEXT NOT NULL DEFAULT '',
                phone TEXT NOT NULL DEFAULT '',
                birth_date TEXT NOT NULL DEFAULT '',
                gender TEXT NOT NULL DEFAULT '',
                city TEXT NOT NULL DEFAULT '',
                address TEXT NOT NULL DEFAULT '',
                nationality TEXT NOT NULL DEFAULT '',
                education_level TEXT NOT NULL DEFAULT '',
                institution TEXT NOT NULL DEFAULT '',
                specialty TEXT NOT NULL DEFAULT '',
                graduation_year INTEGER,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS candidate_education (
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                education_level TEXT NOT NULL,
                institution TEXT NOT NULL,
                diploma TEXT NOT NULL,
                graduation_year INTEGER NOT NULL,
                PRIMARY KEY (user_id, education_level)
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS candidate_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                document_type TEXT NOT NULL,
                file_path TEXT NOT NULL,
                original_name TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, document_type)
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_name TEXT NOT NULL,
                candidate_email TEXT NOT NULL,
                job_title TEXT NOT NULL,
                job_requirements TEXT NOT NULL,
                cv_path TEXT NOT NULL,
                documents_paths TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                results TEXT,
                error TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                processed_at TIMESTAMP,
                user_id INTEGER REFERENCES users(id)
            )
        """)

        # Migration user_id pour les anciennes bases
        application_columns = {
            row["name"]
            for row in db.execute(
                "PRAGMA table_info(applications)"
            ).fetchall()
        }

        if "user_id" not in application_columns:
            db.execute("""
                ALTER TABLE applications
                ADD COLUMN user_id INTEGER REFERENCES users(id)
            """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS idx_applications_user_id
            ON applications(user_id)
        """)

        db.commit()


# ============================================================
# USERS
# ============================================================

def create_user(full_name, email, password_hash, role="candidate"):
    with get_connection() as db:
        cursor = db.execute("""
            INSERT INTO users (
                full_name, email, password_hash, role
            )
            VALUES (?, ?, ?, ?)
        """, (
            full_name.strip(),
            email.strip().lower(),
            password_hash,
            role
        ))

        db.commit()
        return cursor.lastrowid


def get_user_by_email(email):
    with get_connection() as db:
        row = db.execute("""
            SELECT *
            FROM users
            WHERE email = ?
        """, (email.strip().lower(),)).fetchone()

    return dict(row) if row else None


def get_user_by_id(user_id):
    with get_connection() as db:
        row = db.execute("""
            SELECT id, full_name, email, role, created_at
            FROM users
            WHERE id = ?
        """, (user_id,)).fetchone()

    return dict(row) if row else None


def update_user_profile(user_id, full_name, email):
    with get_connection() as db:
        db.execute("""
            UPDATE users
            SET full_name = ?, email = ?
            WHERE id = ?
        """, (
            full_name.strip(),
            email.strip().lower(),
            user_id
        ))

        db.commit()

    return get_user_by_id(user_id)


def update_user_password(user_id, password_hash):
    with get_connection() as db:
        db.execute("""
            UPDATE users
            SET password_hash = ?
            WHERE id = ?
        """, (password_hash, user_id))

        db.commit()


# ============================================================
# JOBS
# ============================================================

def create_job(title, description, requirements, status="published"):
    with get_connection() as db:
        cursor = db.execute("""
            INSERT INTO jobs (
                title, description, requirements, required_degree,
                min_experience_years, required_skills, preferred_skills,
                languages, location, employment_type, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            title,
            description,
            json.dumps(requirements, ensure_ascii=False),
            requirements.get("required_degree"),
            requirements.get("min_experience_years", 0),
            json.dumps(requirements.get("required_skills", []), ensure_ascii=False),
            json.dumps(requirements.get("preferred_skills", []), ensure_ascii=False),
            json.dumps(requirements.get("languages", []), ensure_ascii=False),
            requirements.get("location"),
            requirements.get("employment_type", "CDI"),
            status
        ))

        db.commit()
        return cursor.lastrowid


def get_admin_jobs():
    with get_connection() as db:
        rows = db.execute("""
            SELECT
                id, external_job_id, title, description, requirements,
                required_degree, min_experience_years, required_skills,
                preferred_skills, languages, location, employment_type,
                status, created_at
            FROM jobs
            ORDER BY created_at DESC
        """).fetchall()

    jobs = []
    for row in rows:
        job = dict(row)
        try:
            job["requirements"] = json.loads(job["requirements"] or "{}")
        except (json.JSONDecodeError, TypeError):
            job["requirements"] = {}
        if not isinstance(job["requirements"], dict):
            job["requirements"] = {}
        for field in ("required_skills", "preferred_skills", "languages"):
            try:
                stored_value = job[field]
                parsed_value = json.loads(stored_value) if stored_value else []
            except (json.JSONDecodeError, TypeError):
                parsed_value = []
            fallback = job["requirements"].get(field, [])
            job[field] = (
                parsed_value
                if isinstance(parsed_value, list)
                else fallback if isinstance(fallback, list) else []
            )
        jobs.append(job)
    return jobs


def update_job(job_id, title, description, requirements, status):
    with get_connection() as db:
        cursor = db.execute("""
            UPDATE jobs
            SET title = ?, description = ?, requirements = ?,
                required_degree = ?, min_experience_years = ?,
                required_skills = ?, preferred_skills = ?, languages = ?,
                location = ?, employment_type = ?, status = ?
            WHERE id = ?
        """, (
            title,
            description,
            json.dumps(requirements, ensure_ascii=False),
            requirements.get("required_degree"),
            requirements.get("min_experience_years", 0),
            json.dumps(requirements.get("required_skills", []), ensure_ascii=False),
            json.dumps(requirements.get("preferred_skills", []), ensure_ascii=False),
            json.dumps(requirements.get("languages", []), ensure_ascii=False),
            requirements.get("location"),
            requirements.get("employment_type", "CDI"),
            status,
            job_id
        ))
        db.commit()
        return cursor.rowcount == 1


def get_job(job_id, published_only=True):
    with get_connection() as db:
        query = "SELECT * FROM jobs WHERE id = ?"
        params = [job_id]

        if published_only:
            query += " AND status = 'published'"

        row = db.execute(query, params).fetchone()

    return dict(row) if row else None


def get_public_jobs():
    with get_connection() as db:
        rows = db.execute("""
            SELECT
                id,
                external_job_id,
                title,
                description,
                requirements,
                required_degree,
                min_experience_years,
                required_skills,
                preferred_skills,
                languages,
                location,
                employment_type,
                status,
                created_at
            FROM jobs
            WHERE status = 'published'
            ORDER BY created_at DESC
        """).fetchall()

    jobs = []

    for row in rows:
        job = dict(row)

        for field in (
            "required_skills",
            "preferred_skills",
            "languages"
        ):
            try:
                parsed_value = json.loads(job[field] or "[]")
            except (json.JSONDecodeError, TypeError):
                parsed_value = []
            job[field] = parsed_value if isinstance(parsed_value, list) else []

        try:
            job["requirements"] = json.loads(
                job["requirements"] or "{}"
            )
        except (json.JSONDecodeError, TypeError):
            pass

        jobs.append(job)

    return jobs


# ============================================================
# IMPORT JOBS FROM JSON
# ============================================================

def import_jobs_from_json(json_path):
    json_path = Path(json_path)

    if not json_path.exists():
        raise FileNotFoundError(
            f"Fichier JSON introuvable : {json_path}"
        )

    with open(json_path, "r", encoding="utf-8") as file:
        jobs_data = json.load(file)

    if not isinstance(jobs_data, list):
        raise ValueError(
            "Le fichier JSON doit contenir une liste d'offres."
        )

    inserted = 0
    updated = 0

    with get_connection() as db:
        for job in jobs_data:
            external_id = job.get("job_id")

            if not external_id:
                continue

            degree = job.get("required_degree", "")
            experience = job.get("min_experience_years", 0)
            required_skills = job.get("required_skills", [])
            preferred_skills = job.get("preferred_skills", [])
            languages = job.get("languages", [])

            requirements = {
                "required_degree": degree,
                "min_experience_years": experience,
                "required_skills": required_skills,
                "preferred_skills": preferred_skills,
                "languages": languages
            }

            values = (
                external_id,
                job.get("title", "Offre sans titre"),
                job.get("description", ""),
                json.dumps(requirements, ensure_ascii=False),
                degree,
                experience,
                json.dumps(required_skills, ensure_ascii=False),
                json.dumps(preferred_skills, ensure_ascii=False),
                json.dumps(languages, ensure_ascii=False),
                job.get("location", ""),
                job.get("employment_type", ""),
                job.get("status", "published")
            )

            existing = db.execute("""
                SELECT id FROM jobs
                WHERE external_job_id = ?
            """, (external_id,)).fetchone()

            if existing:
                db.execute("""
                    UPDATE jobs SET
                        title = ?,
                        description = ?,
                        requirements = ?,
                        required_degree = ?,
                        min_experience_years = ?,
                        required_skills = ?,
                        preferred_skills = ?,
                        languages = ?,
                        location = ?,
                        employment_type = ?,
                        status = ?
                    WHERE external_job_id = ?
                """, values[1:] + (external_id,))

                updated += 1

            else:
                db.execute("""
                    INSERT INTO jobs (
                        external_job_id,
                        title,
                        description,
                        requirements,
                        required_degree,
                        min_experience_years,
                        required_skills,
                        preferred_skills,
                        languages,
                        location,
                        employment_type,
                        status
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, values)

                inserted += 1

        db.commit()

    return {
        "inserted": inserted,
        "updated": updated,
        "total": len(jobs_data)
    }


# ============================================================
# APPLICATIONS
# ============================================================

def create_application(
    candidate_name,
    candidate_email,
    job_title,
    job_requirements,
    cv_path,
    documents_paths,
    user_id
):
    with get_connection() as db:
        cursor = db.execute("""
            INSERT INTO applications (
                candidate_name,
                candidate_email,
                job_title,
                job_requirements,
                cv_path,
                documents_paths,
                user_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            candidate_name,
            candidate_email,
            job_title,
            json.dumps(job_requirements, ensure_ascii=False),
            str(cv_path),
            json.dumps(
                [str(path) for path in documents_paths],
                ensure_ascii=False
            ),
            user_id
        ))

        db.commit()
        return cursor.lastrowid


def get_application(application_id):
    with get_connection() as db:
        row = db.execute("""
            SELECT *
            FROM applications
            WHERE id = ?
        """, (application_id,)).fetchone()

    return dict(row) if row else None


def get_candidate_applications(user_id):
    with get_connection() as db:
        rows = db.execute("""
            SELECT
                id,
                job_title,
                status,
                created_at,
                processed_at
            FROM applications
            WHERE user_id = ?
            ORDER BY created_at DESC
        """, (user_id,)).fetchall()

    return [dict(row) for row in rows]


def get_candidate_application(application_id, user_id):
    with get_connection() as db:
        row = db.execute("""
            SELECT
                id,
                job_title,
                status,
                created_at,
                processed_at
            FROM applications
            WHERE id = ? AND user_id = ?
        """, (application_id, user_id)).fetchone()

    return dict(row) if row else None


def get_candidate_application_results(application_id, user_id):
    with get_connection() as db:
        row = db.execute("""
            SELECT
                id,
                job_title,
                status,
                results,
                error,
                created_at,
                processed_at
            FROM applications
            WHERE id = ? AND user_id = ?
        """, (
            application_id,
            user_id
        )).fetchone()

    if not row:
        return None

    application = dict(row)

    try:
        application["results"] = (
            json.loads(application["results"])
            if application["results"]
            else None
        )
    except (json.JSONDecodeError, TypeError):
        application["results"] = None

    return application


def get_all_applications():
    with get_connection() as db:
        rows = db.execute("""
            SELECT
                id,
                candidate_name,
                candidate_email,
                job_title,
                status,
                created_at,
                processed_at,
                error
            FROM applications
            ORDER BY created_at DESC
        """).fetchall()

    return [dict(row) for row in rows]


def update_application(
    application_id,
    status,
    results=None,
    error=None
):
    with get_connection() as db:
        db.execute("""
            UPDATE applications
            SET
                status = ?,
                results = ?,
                error = ?,
                processed_at = CASE
                    WHEN ? IN ('completed', 'failed')
                    THEN CURRENT_TIMESTAMP
                    ELSE processed_at
                END
            WHERE id = ?
        """, (
            status,
            json.dumps(results, ensure_ascii=False)
                if results is not None else None,
            error,
            status,
            application_id
        ))

        db.commit()


def claim_application_for_processing(application_id):
    with get_connection() as db:
        cursor = db.execute("""
            UPDATE applications
            SET status = 'processing', error = NULL
            WHERE id = ? AND status IN ('pending', 'failed')
        """, (application_id,))
        db.commit()
        return cursor.rowcount == 1


# ============================================================
# CANDIDATE PROFILE AND DIPLOMA DOCUMENTS
# ============================================================

def get_candidate_profile(user_id):
    with get_connection() as db:
        row = db.execute("SELECT * FROM candidate_profiles WHERE user_id = ?", (user_id,)).fetchone()
        docs = db.execute(
            "SELECT document_type, original_name FROM candidate_documents WHERE user_id = ?",
            (user_id,)
        ).fetchall()
        education_rows = db.execute("""
            SELECT education_level AS level, institution, diploma, graduation_year
            FROM candidate_education
            WHERE user_id = ?
            ORDER BY CASE education_level
                WHEN 'Bac+2' THEN 1
                WHEN 'Bac+3' THEN 2
                WHEN 'Bac+5' THEN 3
                ELSE 4
            END
        """, (user_id,)).fetchall()
    profile = dict(row) if row else None
    if profile:
        profile.pop("updated_at", None)
        profile["documents"] = {item["document_type"]: item["original_name"] for item in docs}
        profile["education_details"] = [dict(item) for item in education_rows]
        if not profile["education_details"] and profile["education_level"] in {"Bac+2", "Bac+3", "Bac+5"}:
            profile["education_details"] = [{
                "level": profile["education_level"],
                "institution": profile["institution"],
                "diploma": profile["specialty"],
                "graduation_year": profile["graduation_year"],
            }]
    return profile


def save_candidate_profile(user_id, data):
    fields = (
        "first_name", "last_name", "phone", "birth_date", "gender",
        "city", "address", "nationality", "education_level",
        "institution", "specialty", "graduation_year"
    )
    values = [data.get(field) for field in fields]
    with get_connection() as db:
        exists = db.execute("SELECT user_id FROM candidate_profiles WHERE user_id = ?", (user_id,)).fetchone()
        if exists:
            assignments = ", ".join(f"{field} = ?" for field in fields)
            db.execute(
                f"UPDATE candidate_profiles SET {assignments}, updated_at = CURRENT_TIMESTAMP WHERE user_id = ?",
                values + [user_id]
            )
        else:
            columns = ", ".join(["user_id", *fields])
            placeholders = ", ".join(["?"] * (len(fields) + 1))
            db.execute(
                f"INSERT INTO candidate_profiles ({columns}) VALUES ({placeholders})",
                [user_id] + values
            )
        education_details = data.get("education_details")
        if education_details is not None:
            db.execute("DELETE FROM candidate_education WHERE user_id = ?", (user_id,))
            db.executemany("""
                INSERT INTO candidate_education
                    (user_id, education_level, institution, diploma, graduation_year)
                VALUES (?, ?, ?, ?, ?)
            """, [
                (
                    user_id,
                    item["level"],
                    item["institution"],
                    item["diploma"],
                    item["graduation_year"],
                )
                for item in education_details
            ])
        db.commit()
    return get_candidate_profile(user_id)


def upsert_candidate_document(user_id, document_type, file_path, original_name):
    with get_connection() as db:
        old = db.execute(
            "SELECT file_path FROM candidate_documents WHERE user_id = ? AND document_type = ?",
            (user_id, document_type)
        ).fetchone()
        db.execute("""
            INSERT INTO candidate_documents (user_id, document_type, file_path, original_name)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, document_type) DO UPDATE SET
                file_path = excluded.file_path,
                original_name = excluded.original_name,
                updated_at = CURRENT_TIMESTAMP
        """, (user_id, document_type, str(file_path), original_name))
        db.commit()
    return dict(old) if old else None


def get_candidate_document_paths(user_id):
    with get_connection() as db:
        rows = db.execute(
            "SELECT document_type, file_path FROM candidate_documents WHERE user_id = ?",
            (user_id,)
        ).fetchall()
    return {row["document_type"]: row["file_path"] for row in rows}
