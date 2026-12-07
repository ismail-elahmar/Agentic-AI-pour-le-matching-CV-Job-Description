import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from Agents.cv_extraction_agents import CvExtractionAgent
from Agents.document_extraction_agent import DocumentExtractionAgent
from Agents.document_verification_agent import DocumentVerificationAgent
from Agents.job_requirement_agent import JobRequirementAgent
from Agents.matching_agent import MatchingAgent
from Agents.report_agent import ReportAgent
from utils.cv_reader import read_cv
from utils.document_reader import read_document

logger = logging.getLogger(__name__)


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
    """Run the job/CV agents in parallel, then verify, match and report."""
    application_id = application["id"]
    cv_path = Path(application["cv_path"])
    document_paths = [Path(path) for path in application["documents_paths"]]

    if not cv_path.is_file():
        raise FileNotFoundError(f"CV introuvable pour la candidature {application_id}.")
    for path in document_paths:
        if not path.is_file():
            raise FileNotFoundError(
                f"Document introuvable pour la candidature {application_id}."
            )

    raw_requirements = application["job_requirements"]
    job_title = (
        raw_requirements.get("job_title")
        or raw_requirements.get("title")
        or application["job_title"]
    )
    job_description = raw_requirements.get("job_description", "")
    cv_text = read_cv(str(cv_path))

    logger.info("Starting job requirement and CV extraction for application %s", application_id)
    with ThreadPoolExecutor(max_workers=2) as executor:
        job_future = executor.submit(
            JobRequirementAgent().analyze,
            job_title,
            job_description,
            raw_requirements,
        )
        cv_future = executor.submit(CvExtractionAgent().analyze, cv_text)
        job_requirements = job_future.result().model_dump()
        cv_data = cv_future.result().model_dump()

    logger.info("Extracting supporting documents for application %s", application_id)
    document_agent = DocumentExtractionAgent()
    extracted_documents = []
    for document_path in document_paths:
        ocr_text = read_document(str(document_path))
        result = document_agent.analyze(
            document_name=document_path.name,
            ocr_text=ocr_text,
        )
        extracted_documents.extend(
            document.model_dump() for document in result.documents
        )

    documents_data = {"documents": extracted_documents}
    if extracted_documents:
        verification_result = DocumentVerificationAgent().verify(
            cv_data,
            documents_data,
        )
        verification_data = verification_result.model_dump()
        total_results = len(verification_result.results)
        verification_data["compliance_score"] = (
            round(verification_result.matched / total_results * 100, 2)
            if total_results else 50.0
        )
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
            "verification_status": "not_provided",
        }

    candidate_profile = normalize_profile(cv_data)
    matching_result = MatchingAgent().run(
        job_requirements=job_requirements,
        candidate_profile=candidate_profile,
        document_verification=verification_data,
    )
    final_report = ReportAgent().run(
        job_requirements=job_requirements,
        candidate_profile=candidate_profile,
        document_verification=verification_data,
        matching_result=matching_result,
    )
    logger.info("Completed agent workflow for application %s", application_id)
    return {
        "job_requirements": job_requirements,
        "cv_extraction": cv_data,
        "documents_extraction": documents_data,
        "verification_result": verification_data,
        "matching_result": matching_result,
        "final_report": final_report,
    }
