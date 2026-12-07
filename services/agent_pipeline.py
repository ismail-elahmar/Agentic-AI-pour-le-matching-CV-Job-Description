import json
from pathlib import Path
from datetime import datetime

from Agents.cv_extraction_agents import CvExtractionAgent
from Agents.document_extraction_agent import DocumentExtractionAgent
from Agents.document_verification_agent import DocumentVerificationAgent
from Agents.matching_agent import MatchingAgent
from Agents.report_agent import ReportAgent

from utils.cv_reader import read_cv
from utils.document_reader import read_document


BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"


def save_json(data, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)

    return path


def calculate_experience(experiences):
    total_months = 0

    for experience in experiences:
        start = experience.get("start_date")
        end = experience.get("end_date")

        if not start or not end:
            continue

        try:
            start_date = datetime.strptime(start[:7], "%Y-%m")
            end_date = datetime.strptime(end[:7], "%Y-%m")

            months = (
                (end_date.year - start_date.year) * 12
                + end_date.month - start_date.month
            )

            if months > 0:
                total_months += months

        except (ValueError, TypeError):
            continue

    return round(total_months / 12, 2)


def normalize_profile(cv_data):
    profile = dict(cv_data)

    profile["candidate_name"] = cv_data.get("name") or "Candidat"
    profile["skills"] = cv_data.get("technical_skills", [])

    profile["languages"] = [
        language["name"]
        for language in cv_data.get("languages", [])
        if isinstance(language, dict) and language.get("name")
    ]

    profile["experience_years"] = calculate_experience(
        cv_data.get("experience", [])
    )

    return profile


def run_all_agents(application):
    """
    application contient :
      - id
      - cv_path
      - documents_paths
      - job_requirements
      - candidate_name
    """

    application_id = application["id"]

    cv_path = Path(application["cv_path"])
    documents_paths = [
        Path(path) for path in application["documents_paths"]
    ]

    job_requirements = application["job_requirements"]

    if not cv_path.exists():
        raise FileNotFoundError(f"CV introuvable : {cv_path}")

    for path in documents_paths:
        if not path.exists():
            raise FileNotFoundError(f"Document introuvable : {path}")

    output_dir = OUTPUT_DIR / f"application_{application_id}"
    output_dir.mkdir(parents=True, exist_ok=True)

    # =================================================
    # AGENT 1 : EXTRACTION DU CV
    # =================================================

    print("\n========== AGENT 1 : CV EXTRACTION ==========")

    cv_text = read_cv(str(cv_path))

    cv_agent = CvExtractionAgent()
    cv_result = cv_agent.analyze(cv_text)

    cv_data = cv_result.model_dump()

    cv_json_path = save_json(
        cv_data,
        output_dir / "cv_extraction.json"
    )

    # =================================================
    # AGENT 2 : EXTRACTION DES DOCUMENTS
    # =================================================

    print("\n========== AGENT 2 : DOCUMENT EXTRACTION ==========")

    document_agent = DocumentExtractionAgent()
    extracted_documents = []

    for document_path in documents_paths:
        ocr_text = read_document(str(document_path))

        if not ocr_text.strip():
            print(f"Aucun texte OCR : {document_path.name}")
            continue

        result = document_agent.analyze(
            document_name=document_path.name,
            ocr_text=ocr_text
        )

        extracted_documents.extend(
            document.model_dump()
            for document in result.documents
        )

    documents_data = {
        "documents": extracted_documents
    }

    documents_json_path = save_json(
        documents_data,
        output_dir / "documents_extraction.json"
    )

    # =================================================
    # AGENT 3 : VERIFICATION
    # =================================================

    print("\n========== AGENT 3 : DOCUMENT VERIFICATION ==========")

    if extracted_documents:
        verification_agent = DocumentVerificationAgent()

        verification_result = verification_agent.verify(
            str(cv_json_path),
            str(documents_json_path)
        )

        verification_data = verification_result.model_dump()

        total_results = len(verification_result.results)

        compliance_score = (
            round(
                verification_result.matched / total_results * 100,
                2
            )
            if total_results else 50.0
        )

        verification_data["compliance_score"] = compliance_score

        if verification_result.mismatched:
            verification_data["verification_status"] = "warning"
        elif verification_result.needs_review:
            verification_data["verification_status"] = "partial"
        else:
            verification_data["verification_status"] = "verified"

    else:
        verification_data = {
            "results": [],
            "total_documents": 0,
            "matched": 0,
            "not_found": 0,
            "mismatched": 0,
            "needs_review": 0,
            "compliance_score": 50.0,
            "verification_status": "not_provided"
        }

    save_json(
        verification_data,
        output_dir / "verification_result.json"
    )

    # =================================================
    # AGENT 4 : MATCHING
    # =================================================

    print("\n========== AGENT 4 : MATCHING ==========")

    candidate_profile = normalize_profile(cv_data)

    matching_agent = MatchingAgent()

    matching_result = matching_agent.run(
        job_requirements=job_requirements,
        candidate_profile=candidate_profile,
        document_verification=verification_data
    )

    save_json(
        matching_result,
        output_dir / "matching_result.json"
    )

    # =================================================
    # AGENT 5 : REPORT
    # =================================================

    print("\n========== AGENT 5 : REPORT ==========")

    report_agent = ReportAgent()

    final_report = report_agent.run(
        job_requirements=job_requirements,
        candidate_profile=candidate_profile,
        document_verification=verification_data,
        matching_result=matching_result
    )

    save_json(
        final_report,
        output_dir / "final_report.json"
    )

    return {
        "cv_extraction": cv_data,
        "documents_extraction": documents_data,
        "verification_result": verification_data,
        "matching_result": matching_result,
        "final_report": final_report
    }