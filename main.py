from __future__ import annotations

import argparse
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from utils.cv_reader import read_cv
from utils.document_reader import read_document

from Agents.cv_extraction_agents import CvExtractionAgent
from Agents.document_extraction_agent import DocumentExtractionAgent
from Agents.document_verification_agent import DocumentVerificationAgent
from Agents.matching_agent import MatchingAgent
from Agents.report_agent import ReportAgent


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"

# Adapte ces chemins à tes fichiers.
DEFAULT_CV = BASE_DIR / "ISMAIL ELAHMAR.pdf"
DEFAULT_DOCUMENTS = [
    BASE_DIR / "diplome bac+2.pdf",
    BASE_DIR / "licence.pdf",
]

# Modifie ces critères selon le poste que tu veux tester.
DEFAULT_JOB_REQUIREMENTS = {
    "job_title": "Data Analyst / Data Scientist",
    "required_skills": ["Python", "SQL", "Machine Learning", "Power BI"],
    "preferred_skills": ["Docker", "Spark", "Deep Learning"],
    "min_experience_years": 1,
    "required_degree": "Master en Data Analytics ou Intelligence Artificielle",
    "languages": ["Français", "Anglais"],
}


def save_json(data: Any, filename: str) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / filename
    if hasattr(data, "model_dump"):
        data = data.model_dump()
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4, default=str)
    return path


def load_job_requirements(job_file: Path | None) -> dict:
    if job_file:
        if not job_file.exists():
            raise FileNotFoundError(f"Fichier exigences introuvable : {job_file}")
        with job_file.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("Le fichier job_requirements doit contenir un objet JSON.")
        return data

    # Si un fichier job_requirements.json existe dans le dossier, il est prioritaire.
    default_file = BASE_DIR / "job_requirements.json"
    if default_file.exists():
        with default_file.open("r", encoding="utf-8") as f:
            return json.load(f)

    return DEFAULT_JOB_REQUIREMENTS.copy()


def _parse_year(value: Any) -> int | None:
    if value is None:
        return None
    text = str(value).strip().lower()
    if not text:
        return None
    if text in {"en cours", "present", "présent", "current", "now"}:
        return date.today().year
    match = re.search(r"(19|20)\d{2}", text)
    return int(match.group(0)) if match else None


def estimate_experience_years(experiences: list) -> float:
    """Estimation simple à partir des dates explicites présentes dans le CV."""
    total_months = 0
    for item in experiences or []:
        if not isinstance(item, dict):
            continue
        start_year = _parse_year(item.get("start_date"))
        end_year = _parse_year(item.get("end_date"))
        if start_year and end_year and end_year >= start_year:
            # Estimation en années complètes lorsque seuls les mois/années sont connus.
            total_months += (end_year - start_year) * 12
    return round(total_months / 12, 1)


def normalize_candidate_profile(cv_data: dict) -> dict:
    """Adapte la sortie de CvExtractionAgent au format attendu par MatchingAgent."""
    profile = dict(cv_data or {})

    profile["candidate_name"] = (
        profile.get("name")
        or profile.get("full_name")
        or profile.get("candidate_name")
        or "Candidat"
    )
    profile["skills"] = profile.get("technical_skills") or profile.get("skills") or []

    # MatchingAgent attend une liste de chaînes, pas des objets {name, proficiency}.
    raw_languages = profile.get("languages") or []
    profile["languages"] = [
        item.get("name", "") if isinstance(item, dict) else str(item)
        for item in raw_languages
    ]
    profile["languages"] = [item for item in profile["languages"] if item]

    profile["experience_years"] = estimate_experience_years(
        profile.get("experience") or []
    )
    return profile


def normalize_verification(verification_data: dict) -> dict:
    """Ajoute les champs de score et d'incohérences attendus par les Agents 4 et 5."""
    verification = dict(verification_data or {})
    results = verification.get("results") or []

    matched = sum(1 for item in results if item.get("status") == "MATCHED")
    not_found = sum(1 for item in results if item.get("status") == "NOT_FOUND")
    mismatched = sum(1 for item in results if item.get("status") == "MISMATCH")
    needs_review = sum(1 for item in results if item.get("status") == "NEEDS_REVIEW")

    # Le score porte sur les contrôles renvoyés par l'agent, pas sur le nombre de fichiers.
    checked = matched + not_found + mismatched + needs_review
    compliance_score = round((matched / checked) * 100, 2) if checked else 50.0

    verification["compliance_score"] = compliance_score
    verification["verification_status"] = (
        "verified" if checked and mismatched == 0 and needs_review == 0 and not_found == 0
        else "warning" if checked
        else "not_provided"
    )
    verification["inconsistencies"] = [
        item for item in results
        if item.get("status") in {"MISMATCH", "NEEDS_REVIEW"}
    ]
    verification["matched"] = matched
    verification["not_found"] = not_found
    verification["mismatched"] = mismatched
    verification["needs_review"] = needs_review
    return verification


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pipeline complet : extraction CV, documents, vérification, matching et rapport."
    )
    parser.add_argument("--cv", type=Path, default=DEFAULT_CV, help="Chemin du CV PDF.")
    parser.add_argument(
        "--documents", nargs="*", type=Path, default=DEFAULT_DOCUMENTS,
        help="Chemins des diplômes/certificats à analyser."
    )
    parser.add_argument(
        "--job", type=Path, default=None,
        help="JSON des exigences du poste (facultatif)."
    )
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    job_requirements = load_job_requirements(args.job)

    # =====================================================
    # AGENT 1 — EXTRACTION DU CV
    # =====================================================
    print("\n========== AGENT 1 : CV EXTRACTION ==========")
    if not args.cv.exists():
        raise FileNotFoundError(f"CV introuvable : {args.cv}")

    cv_text = read_cv(str(args.cv))
    if not cv_text or not cv_text.strip():
        raise ValueError("Aucun texte n'a été extrait du CV.")

    cv_result = CvExtractionAgent().analyze(cv_text)
    cv_data = cv_result.model_dump() if hasattr(cv_result, "model_dump") else cv_result
    cv_json_path = save_json(cv_data, "cv_extraction.json")
    print(f"CV extrait et sauvegardé : {cv_json_path}")

    # =====================================================
    # AGENT 2 — OCR + EXTRACTION DES DOCUMENTS
    # =====================================================
    print("\n========== AGENT 2 : DOCUMENT EXTRACTION ==========")
    document_agent = DocumentExtractionAgent()
    extracted_documents = []

    for document_path in args.documents:
        print(f"\n--- Document : {document_path.name} ---")
        if not document_path.exists():
            print(f"ATTENTION : fichier introuvable, ignoré : {document_path}")
            continue

        try:
            ocr_text = read_document(str(document_path))
            if not ocr_text or not ocr_text.strip():
                print("ATTENTION : aucun texte OCR, document ignoré.")
                continue

            extraction = document_agent.analyze(
                document_name=document_path.name,
                ocr_text=ocr_text,
            )
            extracted_documents.extend(
                doc.model_dump() if hasattr(doc, "model_dump") else doc
                for doc in extraction.documents
            )
            print(f"Document extrait : {document_path.name}")
        except Exception as exc:
            print(f"ERREUR sur {document_path.name} : {exc}")

    documents_data = {"documents": extracted_documents}
    documents_json_path = save_json(documents_data, "documents_extraction.json")
    print(f"\nDocuments extraits : {len(extracted_documents)}")
    print(f"JSON sauvegardé : {documents_json_path}")

    # =====================================================
    # AGENT 3 — VÉRIFICATION DES DOCUMENTS
    # =====================================================
    print("\n========== AGENT 3 : DOCUMENT VERIFICATION ==========")
    if extracted_documents:
        verification_result = DocumentVerificationAgent().verify(
            str(cv_json_path),
            str(documents_json_path),
        )
        verification_data = (
            verification_result.model_dump()
            if hasattr(verification_result, "model_dump")
            else verification_result
        )
    else:
        print("Aucun document extrait : vérification documentaire non effectuée.")
        verification_data = {
            "results": [],
            "total_documents": 0,
            "matched": 0,
            "not_found": 0,
            "mismatched": 0,
            "needs_review": 0,
        }

    verification_data = normalize_verification(verification_data)
    verification_json_path = save_json(
        verification_data, "verification_result_normalized.json"
    )
    print(f"Résultat de vérification : {verification_json_path}")

    # =====================================================
    # AGENT 4 — MATCHING
    # =====================================================
    print("\n========== AGENT 4 : MATCHING ==========")
    candidate_profile = normalize_candidate_profile(cv_data)

    matching_result = MatchingAgent().run(
        job_requirements=job_requirements,
        candidate_profile=candidate_profile,
        document_verification=verification_data,
    )
    matching_json_path = save_json(matching_result, "matching_result.json")

    print(f"Score global : {matching_result['global_score']}/100")
    print("Scores par critère :")
    print(json.dumps(matching_result["criteria_scores"], ensure_ascii=False, indent=4))
    print(f"Compétences présentes : {matching_result['matched_skills']}")
    print(f"Compétences manquantes : {matching_result['missing_skills']}")
    print(f"Résultat Matching sauvegardé : {matching_json_path}")

    # =====================================================
    # AGENT 5 — RAPPORT FINAL
    # =====================================================
    print("\n========== AGENT 5 : REPORT ==========")
    report = ReportAgent().run(
        job_requirements=job_requirements,
        candidate_profile=candidate_profile,
        document_verification=verification_data,
        matching_result=matching_result,
    )
    report_json_path = save_json(report, "final_report.json")

    print("\n========== RAPPORT FINAL ==========")
    print(json.dumps(report, ensure_ascii=False, indent=4))
    print(f"\nRapport sauvegardé : {report_json_path}")

    print("\n========== PIPELINE COMPLET TERMINÉ ==========")
    print(f"Tous les résultats sont dans : {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
