from typing import Any
from pydantic import BaseModel, Field, AliasChoices, field_validator, model_validator


def _ensure_str_list(v: Any) -> list[str]:
    """Convertit automatiquement une chaîne, un dictionnaire ou une liste en list[str]."""
    if v is None:
        return []
    if isinstance(v, str):
        return [v.strip()] if v.strip() else []
    if isinstance(v, dict):
        result = []
        for k, val in v.items():
            if isinstance(val, list):
                result.extend(str(item) for item in val if item)
            elif val:
                result.append(f"{k}: {val}")
        return result
    if isinstance(v, list):
        result = []
        for item in v:
            if isinstance(item, str) and item.strip():
                result.append(item.strip())
            elif isinstance(item, dict):
                # Si le modèle renvoie une liste d'objets au lieu de strings
                vals = [str(val) for val in item.values() if val]
                if vals:
                    result.append(" - ".join(vals))
        return result
    return [str(v)]


# 1. Coordonnées du candidat
class ContactInfo(BaseModel):
    email: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("email", "emails", "courriel"),
        description="Adresses email du candidat"
    )
    phone: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("phone", "telephone", "tel", "phones"),
        description="Numéros de téléphone"
    )
    location: str | None = Field(
        default=None,
        validation_alias=AliasChoices("location", "localisation", "adresse", "ville"),
        description="Ville, région ou pays indiqué dans le CV"
    )
    linkedin: list[str] = Field(
        default_factory=list,
        description="Liens vers les profils LinkedIn"
    )
    github: list[str] = Field(
        default_factory=list,
        description="Liens vers les profils GitHub"
    )
    portfolio: list[str] = Field(
        default_factory=list,
        description="Liens vers les portfolios ou sites personnels"
    )

    @field_validator("email", "phone", "linkedin", "github", "portfolio", mode="before")
    @classmethod
    def validate_lists(cls, v: Any) -> list[str]:
        return _ensure_str_list(v)


# 2. Formation académique / Diplômes obtenus
class Education(BaseModel):
    degree: str | None = Field(
        default=None,
        validation_alias=AliasChoices("degree", "diplome", "titre"),
        description="Nom du diplôme ou de la formation"
    )
    field_of_study: str | None = Field(
        default=None,
        validation_alias=AliasChoices("field_of_study", "specialite", "domaine"),
        description="Spécialité ou domaine d'étude"
    )
    institution: str | None = Field(
        default=None,
        validation_alias=AliasChoices("institution", "etablissement", "ecole", "universite"),
        description="Nom de l'établissement"
    )
    location: str | None = Field(
        default=None,
        validation_alias=AliasChoices("location", "localisation", "lieu"),
        description="Localisation de l'établissement"
    )
    start_date: str | None = Field(
        default=None,
        validation_alias=AliasChoices("start_date", "date_debut", "periode"),
        description="Date de début ou période de la formation"
    )
    end_date: str | None = Field(
        default=None,
        validation_alias=AliasChoices("end_date", "date_fin"),
        description="Date de fin ou année d'obtention"
    )


# 3. Expériences professionnelles & Stages
class WorkExperience(BaseModel):
    job_title: str | None = Field(
        default=None,
        validation_alias=AliasChoices("job_title", "titre", "poste", "role"),
        description="Intitulé du poste occupé"
    )
    company: str | None = Field(
        default=None,
        validation_alias=AliasChoices("company", "entreprise", "organisation"),
        description="Nom de l'entreprise ou organisation"
    )
    location: str | None = Field(
        default=None,
        validation_alias=AliasChoices("location", "localisation", "lieu"),
        description="Lieu de travail"
    )
    employment_type: str | None = Field(
        default=None,
        validation_alias=AliasChoices("employment_type", "type_contrat", "type"),
        description="Type de contrat (Stage, CDI, CDD, Freelance...)"
    )
    start_date: str | None = Field(
        default=None,
        validation_alias=AliasChoices("start_date", "date_debut", "periode"),
        description="Date de début ou période"
    )
    end_date: str | None = Field(
        default=None,
        validation_alias=AliasChoices("end_date", "date_fin"),
        description="Date de fin ou Present"
    )
    responsibilities: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("responsibilities", "missions", "taches", "description"),
        description="Missions et responsabilités"
    )
    achievements: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("achievements", "realisations", "resultats"),
        description="Réalisations et résultats mentionnés"
    )

    @field_validator("responsibilities", "achievements", mode="before")
    @classmethod
    def validate_lists(cls, v: Any) -> list[str]:
        return _ensure_str_list(v)


# 4. Certifications
class Certification(BaseModel):
    name: str | None = Field(
        default=None,
        validation_alias=AliasChoices("name", "nom", "titre"),
        description="Nom de la certification"
    )
    issuer: str | None = Field(
        default=None,
        validation_alias=AliasChoices("issuer", "organisme", "emetteur"),
        description="Organisme délivrant la certification"
    )
    issue_date: str | None = Field(
        default=None,
        validation_alias=AliasChoices("issue_date", "date", "date_obtention"),
        description="Date d'obtention"
    )


# 5. Langues
class Language(BaseModel):
    name: str | None = Field(
        default=None,
        validation_alias=AliasChoices("name", "langue", "nom"),
        description="Nom de la langue"
    )
    proficiency: str | None = Field(
        default=None,
        validation_alias=AliasChoices("proficiency", "niveau"),
        description="Niveau exact indiqué dans le CV"
    )


# 6. Projets
class Project(BaseModel):
    name: str | None = Field(
        default=None,
        validation_alias=AliasChoices("name", "nom", "titre"),
        description="Nom du projet"
    )
    category: str | None = Field(
        default=None,
        validation_alias=AliasChoices("category", "categorie", "type"),
        description="Projet académique, personnel ou professionnel"
    )
    description: str | None = Field(
        default=None,
        description="Description du projet"
    )
    technologies: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("technologies", "outils", "stack"),
        description="Technologies et outils utilisés"
    )
    outcomes: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("outcomes", "resultats", "realisations"),
        description="Résultats ou réalisations du projet"
    )

    @field_validator("technologies", "outcomes", mode="before")
    @classmethod
    def validate_lists(cls, v: Any) -> list[str]:
        return _ensure_str_list(v)


# 7. Schéma Principal d'Extraction du CV
class CVExtraction(BaseModel):
    name: str | None = Field(
        default=None,
        validation_alias=AliasChoices("name", "nom", "full_name"),
        description="Nom complet du candidat"
    )
    contact: ContactInfo = Field(
        default_factory=ContactInfo,
        validation_alias=AliasChoices("contact", "coordonnees"),
        description="Coordonnées et liens professionnels"
    )
    professional_summary: str | None = Field(
        default=None,
        validation_alias=AliasChoices("professional_summary", "profil_professionnel", "profil", "resume"),
        description="Résumé ou profil professionnel présent dans le CV"
    )
    education: list[Education] = Field(
        default_factory=list,
        validation_alias=AliasChoices("education", "formation", "formations", "diplomes"),
        description="Formations et diplômes obtenus par le candidat"
    )
    experience: list[WorkExperience] = Field(
        default_factory=list,
        validation_alias=AliasChoices("experience", "experiences_professionnelles", "experiences", "stages"),
        description="Expériences professionnelles et stages"
    )
    technical_skills: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("technical_skills", "competences_techniques", "competences", "skills"),
        description="Langages, frameworks, bibliothèques, outils et technologies"
    )
    soft_skills: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("soft_skills", "competences_comportementales", "qualites"),
        description="Compétences comportementales et relationnelles"
    )
    certifications: list[Certification] = Field(
        default_factory=list,
        description="Certifications et accréditations obtenues"
    )
    languages: list[Language] = Field(
        default_factory=list,
        validation_alias=AliasChoices("languages", "langues"),
        description="Langues et niveaux de maîtrise"
    )
    projects: list[Project] = Field(
        default_factory=list,
        validation_alias=AliasChoices("projects", "projets"),
        description="Projets académiques, personnels et professionnels"
    )
    volunteer_experience: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("volunteer_experience", "engagement_associatif", "benevolat", "parascolaire"),
        description="Expériences associatives et bénévolat"
    )
    interests: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("interests", "centres_interet", "loisirs"),
        description="Centres d'intérêt mentionnés dans le CV"
    )

    @field_validator("professional_summary", mode="before")
    @classmethod
    def validate_summary(cls, v: Any) -> str | None:
        if isinstance(v, dict):
            return " ".join(str(val) for val in v.values() if val)
        return str(v) if v is not None else None

    @field_validator("technical_skills", "soft_skills", "volunteer_experience", "interests", mode="before")
    @classmethod
    def validate_skill_lists(cls, v: Any) -> list[str]:
        return _ensure_str_list(v)