from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


class ReportAgent:
    """
    Agent 5: transforme les sorties des Agents 1 à 4 en rapport structuré.
    Le rapport reprend les résultats calculés et n'invente ni score ni preuve.
    """

    def run(self, job_requirements: dict[str, Any], candidate_profile: dict[str, Any],
            document_verification: dict[str, Any], matching_result: dict[str, Any]) -> dict[str, Any]:
        job = job_requirements or {}
        profile = candidate_profile or {}
        verification = document_verification or {}
        match = matching_result or {}

        candidate_name = (
            profile.get("candidate_name")
            or profile.get("full_name")
            or profile.get("name")
            or "Candidat"
        )
        job_title = job.get("job_title") or job.get("title") or "Poste"
        score = round(float(match.get("global_score", 0)), 2)
        criteria = match.get("criteria_scores", {}) or {}
        matched = match.get("matched_skills", []) or []
        missing = match.get("missing_skills", []) or []
        matched_preferred = match.get("matched_preferred_skills", []) or []
        missing_preferred = match.get("missing_preferred_skills", []) or []
        inconsistencies = (
            verification.get("inconsistencies")
            or verification.get("detected_inconsistencies")
            or verification.get("anomalies")
            or []
        )

        strengths = []
        if matched:
            strengths.append("Compétences obligatoires identifiées : " + ", ".join(matched))
        if matched_preferred:
            strengths.append("Compétences souhaitées identifiées : " + ", ".join(matched_preferred))
        if criteria.get("experience", 0) >= 100:
            strengths.append("Expérience déclarée au niveau ou au-dessus du minimum demandé.")
        if criteria.get("degree", 0) >= 100:
            strengths.append("Niveau de diplôme compatible selon les informations extraites.")

        improvement_points = []
        if missing:
            improvement_points.append("Compétences obligatoires non identifiées : " + ", ".join(missing))
        if missing_preferred:
            improvement_points.append("Compétences souhaitées non identifiées : " + ", ".join(missing_preferred))
        if criteria.get("experience", 100) < 100:
            improvement_points.append("Expérience déclarée inférieure au minimum ou informations insuffisantes.")
        if criteria.get("degree", 100) < 100:
            improvement_points.append("Diplôme à vérifier manuellement.")
        if inconsistencies:
            improvement_points.append(f"{len(inconsistencies)} incohérence(s) ou anomalie(s) documentaire(s) signalée(s).")

        if score >= 80:
            assessment = "Forte correspondance"
        elif score >= 60:
            assessment = "Correspondance moyenne"
        else:
            assessment = "Correspondance limitée"

        conclusion = (
            f"{candidate_name} obtient un score de correspondance de {score}/100 "
            f"pour le poste « {job_title} ». {assessment}. "
            "Ce résultat constitue une aide à l'évaluation et ne remplace pas la décision du recruteur."
        )

        return {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "candidate_name": candidate_name,
            "job_title": job_title,
            "global_score": score,
            "assessment": assessment,
            "criteria_scores": criteria,
            "matched_skills": matched,
            "missing_skills": missing,
            "matched_preferred_skills": matched_preferred,
            "missing_preferred_skills": missing_preferred,
            "document_verification": {
                "status": verification.get("verification_status") or verification.get("status") or "not_provided",
                "compliance_score": verification.get("compliance_score"),
                "inconsistencies": inconsistencies,
            },
            "strengths": strengths or ["Aucun point fort supplémentaire n'a pu être confirmé à partir des données disponibles."],
            "improvement_points": improvement_points or ["Aucun manque majeur détecté dans les critères fournis."],
            "matching_explanation": match.get("explanation", ""),
            "conclusion": conclusion,
            "human_review_required": True,
            "disclaimer": (
                "Rapport généré automatiquement à partir des informations fournies. "
                "Les diplômes, expériences et documents doivent être vérifiés par un recruteur. "
                "Le score ne constitue pas une décision automatique de recrutement."
            ),
        }
