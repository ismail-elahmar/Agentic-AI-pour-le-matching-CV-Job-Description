
from langchain_core.prompts import ChatPromptTemplate

from schema.cv_schema import CVExtraction
from utils.llm_config import get_llm


class CvExtractionAgent:

    def __init__(self):

        # Initialisation Gemini
        self.llm = get_llm()

        # Sortie structurée avec validation Pydantic
        self.structured_llm = self.llm.with_structured_output(
            CVExtraction,
            method="json_mode"
        )

        # ==========================================
        # PROMPT
        # ==========================================

        self.prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                """Tu es un expert en recrutement technique et analyse de CV.

Ta mission est d'extraire fidèlement toutes les informations
du candidat (diplômes, compétences techniques, expériences,
projets, langues, etc.) à partir du texte fourni.

Règles strictes :

1. Extraction sans hallucination :
N'extrais que ce qui est explicitement écrit dans le CV.

2. Données manquantes :
Utilise null pour les chaînes manquantes et [] pour les listes vides.

3. Format :
Tu dois renvoyer STRICTEMENT un objet JSON valide
suivant exactement cette structure :

{{
  "name": "Nom complet",
  "contact": {{
    "email": ["email@exemple.com"],
    "phone": ["+212 6..."],
    "location": "Ville, Pays",
    "linkedin": [],
    "github": [],
    "portfolio": []
  }},
  "professional_summary": "Résumé complet du profil professionnel",
  "education": [
    {{
      "degree": "Intitulé du diplôme",
      "field_of_study": "Spécialité",
      "institution": "Établissement / Université",
      "location": "Ville",
      "start_date": "Année début",
      "end_date": "Année fin ou En cours"
    }}
  ],
  "experience": [
    {{
      "job_title": "Titre du poste ou stage",
      "company": "Nom de l'entreprise",
      "location": "Ville",
      "employment_type": "Stage / CDI / CDD",
      "start_date": "YYYY-MM",
      "end_date": "YYYY-MM",
      "responsibilities": ["Mission 1", "Mission 2"],
      "achievements": []
    }}
  ],
  "technical_skills": [
    "Python",
    "SQL",
    "Machine Learning",
    "Power BI",
    "Docker"
  ],
  "soft_skills": [
    "Esprit d'équipe",
    "Communication"
  ],
  "certifications": [
    {{
      "name": "Nom certification",
      "issuer": "Organisme",
      "issue_date": "Date"
    }}
  ],
  "languages": [
    {{
      "name": "Langue",
      "proficiency": "Niveau"
    }}
  ],
  "projects": [
    {{
      "name": "Nom du projet",
      "category": "Académique / Personnel",
      "description": "Description",
      "technologies": ["Tech 1", "Tech 2"],
      "outcomes": []
    }}
  ],
  "volunteer_experience": [
    "Rôle associatif - Description des activités"
  ],
  "interests": [
    "Centre d'intérêt 1",
    "Centre d'intérêt 2"
  ]
}}

Retourne uniquement les informations présentes dans le CV.
Ne complète pas les informations manquantes par supposition.
"""
            ),
            (
                "human",
                "Voici le contenu du CV à analyser :\n\n{cv_text}"
            )
        ])

        # ==========================================
        # CONSTRUCTION DE LA CHAINE
        # ==========================================

        self.chain = self.prompt | self.structured_llm

    def analyze(self, cv_text: str) -> CVExtraction:

        if not cv_text or not cv_text.strip():
            raise ValueError("Le contenu du CV est vide.")

        print(
            f"-> Analyse en cours ({len(cv_text)} caractères)..."
        )

        extracted_data = self.chain.invoke({
            "cv_text": cv_text
        })

        # Sécurité : garantir le type Pydantic
        if isinstance(extracted_data, dict):
            extracted_data = CVExtraction.model_validate(
                extracted_data
            )

        if not isinstance(extracted_data, CVExtraction):
            raise TypeError(
                "Le résultat de l'extraction CV "
                "n'est pas un objet CVExtraction."
            )

        return extracted_data
