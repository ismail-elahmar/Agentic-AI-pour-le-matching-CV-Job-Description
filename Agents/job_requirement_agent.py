from langchain_core.prompts import ChatPromptTemplate

from schema.job_schema import JobRequirements
from utils.llm_config import get_llm


class JobRequirementAgent:
    def __init__(self):
        structured_llm = get_llm().with_structured_output(
            JobRequirements,
            method="json_mode",
        )
        prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                """Tu structures une offre d'emploi pour un outil de matching.
N'invente aucun critère absent de la description et des exigences fournies.
Garde les compétences obligatoires et souhaitées dans leurs listes respectives.
Utilise 0 pour l'expérience minimale si elle n'est pas indiquée.
Utilise null pour un diplôme non précisé et [] pour une liste absente.
Réponds uniquement selon le schéma structuré fourni.""",
            ),
            (
                "human",
                "Titre : {job_title}\nDescription : {description}\n"
                "Exigences déjà renseignées : {requirements}",
            ),
        ])
        self.chain = prompt | structured_llm

    def analyze(
        self,
        job_title: str,
        description: str,
        requirements: dict,
    ) -> JobRequirements:
        result = self.chain.invoke({
            "job_title": job_title,
            "description": description,
            "requirements": requirements,
        })
        if isinstance(result, dict):
            result = JobRequirements.model_validate(result)
        if not isinstance(result, JobRequirements):
            raise TypeError("L'agent exigences n'a pas retourné JobRequirements.")
        return result
