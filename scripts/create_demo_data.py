import getpass
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

if not os.getenv("DATABASE_PATH") or not os.getenv("APP_STORAGE_DIR"):
    raise SystemExit(
        "Pour proteger les donnees locales, definissez DATABASE_PATH et "
        "APP_STORAGE_DIR vers des emplacements de demonstration dedies."
    )

import pymupdf

from auth.security import hash_password
from database import (
    create_application,
    create_user,
    get_admin_jobs,
    get_candidate_applications,
    get_user_by_email,
    init_db,
    import_jobs_from_json,
    save_candidate_profile,
    upsert_candidate_document,
)


DEMO_CANDIDATES = [
    {
        "full_name": "Amal Benali",
        "email": "amal.benali@example.test",
        "city": "Casablanca",
        "education_level": "Bac+2",
        "institution": "Institut Demo Casablanca",
        "specialty": "Developpement informatique",
        "graduation_year": 2021,
        "skills": "Python, SQL, Excel",
    },
    {
        "full_name": "Youssef El Amrani",
        "email": "youssef.amrani@example.test",
        "city": "Rabat",
        "education_level": "Bac+3",
        "institution": "Universite Demo Rabat",
        "specialty": "Systemes d'information",
        "graduation_year": 2020,
        "skills": "Java, SQL, Git",
    },
    {
        "full_name": "Sara Idrissi",
        "email": "sara.idrissi@example.test",
        "city": "Marrakech",
        "education_level": "Bac+5",
        "institution": "Ecole Demo Marrakech",
        "specialty": "Data science",
        "graduation_year": 2022,
        "skills": "Python, pandas, machine learning",
    },
    {
        "full_name": "Mehdi Alaoui",
        "email": "mehdi.alaoui@example.test",
        "city": "Fes",
        "education_level": "Bac+3",
        "institution": "Institut Demo Fes",
        "specialty": "Gestion des entreprises",
        "graduation_year": 2019,
        "skills": "Excel, Power BI, reporting",
    },
    {
        "full_name": "Nadia Tazi",
        "email": "nadia.tazi@example.test",
        "city": "Tanger",
        "education_level": "Bac+2",
        "institution": "Institut Demo Tanger",
        "specialty": "Reseaux informatiques",
        "graduation_year": 2023,
        "skills": "Linux, reseaux, support technique",
    },
]

DEMO_JOBS = [
    {
        "job_id": "talentbridge-demo-data-analyst",
        "title": "Analyste de donnees junior",
        "description": "Preparez les tableaux de bord et analysez des donnees metier.",
        "required_degree": "Bac+3 en informatique ou statistiques",
        "min_experience_years": 0,
        "required_skills": ["Python", "SQL", "Excel"],
        "preferred_skills": ["Power BI", "pandas"],
        "languages": ["Francais"],
        "location": "Casablanca",
        "employment_type": "CDI",
        "status": "published",
    },
    {
        "job_id": "talentbridge-demo-support",
        "title": "Technicien support informatique",
        "description": "Assurez le support utilisateur et le suivi des incidents.",
        "required_degree": "Bac+2 en informatique",
        "min_experience_years": 0,
        "required_skills": ["Support technique", "Reseaux", "Linux"],
        "preferred_skills": ["Windows", "ITIL"],
        "languages": ["Francais", "Anglais"],
        "location": "Rabat",
        "employment_type": "CDI",
        "status": "published",
    },
]

REQUIRED_DOCUMENTS = {
    "Bac+2": ["diploma_bac2"],
    "Bac+3": ["diploma_bac2", "diploma_licence"],
    "Bac+5": ["diploma_bac2", "diploma_licence", "diploma_master"],
}


def create_pdf(path: Path, lines: list[str]) -> None:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "\n".join(lines), fontsize=11, fontname="helv")
    document.save(path, garbage=4, deflate=True)
    document.close()


def main() -> None:
    password = getpass.getpass("Mot de passe temporaire des comptes de demonstration (8 caracteres minimum): ")
    if len(password) < 8:
        raise SystemExit("Le mot de passe doit contenir au moins 8 caracteres.")

    storage_dir = Path(os.environ["APP_STORAGE_DIR"]).resolve()
    cv_dir = storage_dir / "cvs"
    documents_dir = storage_dir / "documents"
    cv_dir.mkdir(parents=True, exist_ok=True)
    documents_dir.mkdir(parents=True, exist_ok=True)
    init_db()

    jobs_file = storage_dir / "demo-jobs.json"
    jobs_file.write_text(json.dumps(DEMO_JOBS, ensure_ascii=False), encoding="utf-8")
    try:
        import_jobs_from_json(jobs_file)
    finally:
        jobs_file.unlink(missing_ok=True)

    jobs_by_external_id = {
        job["external_job_id"]: job for job in get_admin_jobs()
    }
    password_hash = hash_password(password)
    for index, candidate in enumerate(DEMO_CANDIDATES, start=1):
        user = get_user_by_email(candidate["email"])
        if user and user["role"] != "candidate":
            raise SystemExit(f"Le compte {candidate['email']} existe avec un role incompatible.")
        if not user:
            user_id = create_user(
                candidate["full_name"],
                candidate["email"],
                password_hash,
                role="candidate",
            )
        else:
            user_id = user["id"]

        first_name, last_name = candidate["full_name"].split(" ", 1)
        save_candidate_profile(user_id, {
            "first_name": first_name,
            "last_name": last_name,
            "phone": f"+212 600 000 {index:03d}",
            "birth_date": f"199{index}-0{index}-15",
            "gender": "Non renseigne",
            "city": candidate["city"],
            "address": "",
            "nationality": "Marocaine",
            "education_level": candidate["education_level"],
            "institution": candidate["institution"],
            "specialty": candidate["specialty"],
            "graduation_year": candidate["graduation_year"],
        })

        cv_path = cv_dir / f"demo-candidate-{index:02d}-cv.pdf"
        create_pdf(cv_path, [
            "CURRICULUM VITAE - DOCUMENT FICTIF",
            f"Nom: {candidate['full_name']}",
            f"Ville: {candidate['city']}",
            f"Formation: {candidate['education_level']} - {candidate['specialty']}",
            f"Etablissement: {candidate['institution']}",
            f"Competences: {candidate['skills']}",
            "Experience: projets academiques et stages fictifs.",
        ])

        document_paths = []
        for document_type in [*REQUIRED_DOCUMENTS[candidate["education_level"]], "cin"]:
            document_path = documents_dir / f"demo-candidate-{index:02d}-{document_type}.pdf"
            if document_type == "cin":
                lines = [
                    "CARTE D'IDENTITE - DOCUMENT FICTIF",
                    f"Nom: {candidate['full_name']}",
                    f"Reference fictive: DEMO-CIN-{index:02d}",
                    "Aucune donnee officielle.",
                ]
            else:
                lines = [
                    "DIPLOME - DOCUMENT FICTIF",
                    f"Nom: {candidate['full_name']}",
                    f"Niveau: {document_type.replace('diploma_', '')}",
                    f"Etablissement: {candidate['institution']}",
                    f"Annee: {candidate['graduation_year']}",
                ]
            create_pdf(document_path, lines)
            upsert_candidate_document(
                user_id,
                document_type,
                document_path,
                document_path.name,
            )
            document_paths.append(document_path)

        if not get_candidate_applications(user_id):
            job = jobs_by_external_id[
                DEMO_JOBS[(index - 1) % len(DEMO_JOBS)]["job_id"]
            ]
            requirements = dict(job["requirements"] or {})
            requirements.update({
                "job_title": job["title"],
                "job_description": job["description"],
            })
            create_application(
                candidate_name=candidate["full_name"],
                candidate_email=candidate["email"],
                job_title=job["title"],
                job_requirements=requirements,
                cv_path=cv_path,
                documents_paths=document_paths,
                user_id=user_id,
            )

    print("Donnees synthetiques creees: 5 profils candidats, 5 candidatures et 2 offres.")
    print(f"Base de demonstration: {os.environ['DATABASE_PATH']}")
    print(f"Stockage de demonstration: {storage_dir}")
    print("Les comptes candidats utilisent le mot de passe temporaire saisi ci-dessus.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("Generation annulee.")
