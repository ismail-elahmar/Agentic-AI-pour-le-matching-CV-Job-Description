from __future__ import annotations

import re
import unicodedata
from typing import Any

from pydantic import BaseModel, Field, ConfigDict


class CriterionScores(BaseModel):
    required_skills: float = Field(ge=0, le=100)
    experience: float = Field(ge=0, le=100)
    degree: float = Field(ge=0, le=100)
    preferred_skills: float = Field(ge=0, le=100)
    languages: float = Field(ge=0, le=100)
    documents: float = Field(ge=0, le=100)


class MatchingResult(BaseModel):
    global_score: float = Field(ge=0, le=100)
    criteria_scores: CriterionScores
    matched_skills: list[str]
    missing_skills: list[str]
    matched_preferred_skills: list[str]
    missing_preferred_skills: list[str]
    explanation: str


class MatchingAgent:
    """
    Agent 4: compare les exigences structurées du poste avec le profil candidat.

    Pondérations du cahier des charges :
      compétences obligatoires 40 %, expérience 20 %, diplôme 15 %,
      compétences souhaitées 10 %, langues 5 %, cohérence documents 10 %.

    Le score est calculé exclusivement en Python (pas par le LLM).
    """

    WEIGHTS = {
        "required_skills": 0.40,
        "experience": 0.20,
        "degree": 0.15,
        "preferred_skills": 0.10,
        "languages": 0.05,
        "documents": 0.10,
    }

    # Alias simples pour éviter de considérer certaines variantes comme différentes.
    ALIASES = {
        "ml": "machine learning",
        "machine-learning": "machine learning",
        "deep-learning": "deep learning",
        "js": "javascript",
        "node": "node.js",
        "postgres": "postgresql",
        "powerbi": "power bi",
        "scikit learn": "scikit-learn",
        "sklearn": "scikit-learn",
        "nlp": "natural language processing",
    }

    DEGREE_LEVELS = {
        "bac": 1, "baccalaureat": 1, "baccalauréat": 1,
        "bac+2": 2, "technicien": 2, "dut": 2, "bts": 2,
        "licence": 3, "bachelor": 3, "bac+3": 3,
        "master": 5, "ingenieur": 5, "ingénieur": 5, "bac+5": 5,
        "doctorat": 8, "phd": 8,
    }

    def run(self, job_requirements: dict[str, Any], candidate_profile: dict[str, Any],
            document_verification: dict[str, Any] | None = None) -> dict[str, Any]:
        job = job_requirements or {}
        profile = candidate_profile or {}
        verification = document_verification or {}

        required = self._list(job, "required_skills", "mandatory_skills", "competences_obligatoires")
        preferred = self._list(job, "preferred_skills", "desired_skills", "competences_souhaitees")
        candidate_skills = self._list(profile, "skills", "competences", "technical_skills")

        matched_required, missing_required = self._match_lists(required, candidate_skills)
        matched_preferred, missing_preferred = self._match_lists(preferred, candidate_skills)

        required_score = self._coverage_score(required, matched_required)
        preferred_score = self._coverage_score(preferred, matched_preferred)

        required_years = self._number(job, "min_experience_years", "minimum_experience",
                                      "experience_minimale", "required_experience")
        candidate_years = self._number(profile, "experience_years", "total_experience_years",
                                       "years_of_experience", "annees_experience")
        experience_score = self._experience_score(required_years, candidate_years)

        required_degree = self._first(job, "required_degree", "degree", "diploma",
                                      "diplome_demande", "education_requirement")
        candidate_education = self._education_text(profile)
        degree_score = self._degree_score(str(required_degree or ""), candidate_education)

        required_languages = self._list(job, "languages", "required_languages", "langues")
        candidate_languages = self._list(profile, "languages", "spoken_languages", "langues")
        matched_languages, _ = self._match_lists(required_languages, candidate_languages)
        language_score = self._coverage_score(required_languages, matched_languages)

        documents_score = self._document_score(verification)

        scores = CriterionScores(
            required_skills=required_score,
            experience=experience_score,
            degree=degree_score,
            preferred_skills=preferred_score,
            languages=language_score,
            documents=documents_score,
        )
        total = sum(getattr(scores, key) * weight for key, weight in self.WEIGHTS.items())
        total = round(max(0.0, min(100.0, total)), 2)

        explanations = []
        if missing_required:
            explanations.append("Compétences obligatoires à renforcer : " + ", ".join(missing_required))
        else:
            explanations.append("Toutes les compétences obligatoires identifiées sont présentes.")
        if required_years and candidate_years < required_years:
            explanations.append(f"Expérience déclarée ({candidate_years} an(s)) inférieure au minimum ({required_years} an(s)).")
        if degree_score < 100:
            explanations.append("Le diplôme doit être vérifié par le recruteur selon son intitulé et son niveau.")
        if documents_score < 100:
            explanations.append("Le dossier documentaire nécessite une vérification complémentaire.")
        if not explanations:
            explanations.append("Le profil correspond aux critères analysés.")

        result = MatchingResult(
            global_score=total,
            criteria_scores=scores,
            matched_skills=matched_required,
            missing_skills=missing_required,
            matched_preferred_skills=matched_preferred,
            missing_preferred_skills=missing_preferred,
            explanation=" ".join(explanations),
        )
        return result.model_dump()

    @staticmethod
    def _norm(value: Any) -> str:
        text = unicodedata.normalize("NFKD", str(value or "").lower())
        text = "".join(c for c in text if not unicodedata.combining(c))
        text = re.sub(r"[^a-z0-9+#.]+", " ", text)
        return " ".join(text.split())

    @classmethod
    def _canonical(cls, value: Any) -> str:
        norm = cls._norm(value)
        return cls.ALIASES.get(norm, norm)

    @staticmethod
    def _first(data: dict, *keys, default=None):
        for key in keys:
            value = data.get(key)
            if value is not None and value != "":
                return value
        return default

    @classmethod
    def _list(cls, data: dict, *keys) -> list[str]:
        value = cls._first(data, *keys, default=[])
        if isinstance(value, str):
            value = [value]
        if not isinstance(value, (list, tuple, set)):
            return []
        return [str(x).strip() for x in value if str(x).strip()]

    @classmethod
    def _number(cls, data: dict, *keys) -> float:
        value = cls._first(data, *keys, default=0)
        try:
            return max(0.0, float(value))
        except (TypeError, ValueError):
            return 0.0

    @classmethod
    def _match_lists(cls, required: list[str], available: list[str]):
        available_norm = {cls._canonical(x) for x in available}
        matched, missing = [], []
        for item in required:
            canonical = cls._canonical(item)
            if canonical in available_norm:
                matched.append(item)
            else:
                missing.append(item)
        return matched, missing

    @staticmethod
    def _coverage_score(required: list[str], matched: list[str]) -> float:
        if not required:
            return 100.0
        return round((len(matched) / len(required)) * 100, 2)

    @staticmethod
    def _experience_score(required: float, candidate: float) -> float:
        if required <= 0:
            return 100.0
        return round(min(candidate / required, 1.0) * 100, 2)

    @classmethod
    def _education_text(cls, profile: dict) -> str:
        education = cls._first(profile, "education", "educations", "formation", "formations", default=[])
        if isinstance(education, str):
            return education
        if isinstance(education, dict):
            education = [education]
        parts = []
        if isinstance(education, list):
            for item in education:
                if isinstance(item, dict):
                    parts.extend(str(v) for v in item.values() if v)
                else:
                    parts.append(str(item))
        for key in ("degree", "highest_degree", "diploma", "diplome"):
            if profile.get(key):
                parts.append(str(profile[key]))
        return " ".join(parts)

    @classmethod
    def _degree_score(cls, required: str, candidate_text: str) -> float:
        if not required:
            return 100.0
        req = cls._norm(required)
        cand = cls._norm(candidate_text)
        if not cand:
            return 0.0
        if req and req in cand:
            return 100.0

        req_level = max((level for token, level in cls.DEGREE_LEVELS.items() if token in req), default=0)
        cand_level = max((level for token, level in cls.DEGREE_LEVELS.items() if token in cand), default=0)
        if req_level and cand_level:
            if cand_level >= req_level:
                return 100.0
            return round(cand_level / req_level * 100, 2)
        # Domaine/intitulé non comparable automatiquement : ne pas supposer une équivalence.
        return 50.0 if any(word in cand for word in req.split() if len(word) > 4) else 0.0

    @classmethod
    def _document_score(cls, verification: dict) -> float:
        for key in ("compliance_score", "document_score", "verification_score", "score_conformite"):
            if verification.get(key) is not None:
                try:
                    return max(0.0, min(100.0, float(verification[key])))
                except (TypeError, ValueError):
                    pass
        status = str(cls._first(verification, "verification_status", "status", default="")).lower()
        if status in {"verified", "valid", "conforme", "passed", "success"}:
            return 100.0
        if status in {"warning", "partial", "partially_verified"}:
            return 60.0
        if status in {"failed", "invalid", "non_conforme", "rejected"}:
            return 0.0
        # Pas de données de vérification : score neutre, à confirmer manuellement.
        return 50.0
