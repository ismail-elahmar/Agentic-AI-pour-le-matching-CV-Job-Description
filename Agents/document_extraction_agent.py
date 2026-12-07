
import json
import re

from schema.document_schema import DocumentsExtraction
from utils.llm_config import get_llm
from utils.llm_json import normalize_llm_content


class DocumentExtractionAgent:

    def __init__(self):

        self.llm = get_llm()

    def analyze(self, document_name: str, ocr_text: str):

        if not ocr_text or not ocr_text.strip():
            raise ValueError("Texte OCR vide.")

        print(f"\nAnalyse du document : {document_name}")

        prompt = f"""
Tu es un expert en extraction de données
à partir de documents administratifs.

Analyse attentivement le texte OCR fourni.

Tu dois retourner UN SEUL objet JSON contenant
une liste "documents" avec exactement un document.

STRUCTURE OBLIGATOIRE :

{{
    "documents": [
        {{
            "document_name": "{document_name}",
            "document_type": null,
            "holder_name": null,
            "birth_date": null,
            "birth_place": null,
            "degree": null,
            "field_of_study": null,
            "grade": null,
            "academic_year": null,
            "institution": null,
            "university": null,
            "company": null,
            "position": null,
            "certificate_name": null,
            "issue_date": null,
            "start_date": null,
            "end_date": null,
            "student_number": null,
            "skills": [],
            "additional_information": [],
            "evidence": []
        }}
    ]
}}

RÈGLES D'EXTRACTION :

1. Extraire toutes les informations réellement présentes.
2. Ne jamais inventer une information.
3. Utiliser null pour les champs absents.
4. Utiliser [] pour les listes vides.
5. Ne pas confondre le nom de l'université
   avec celui de l'établissement.
6. Identifier le diplôme et sa spécialité séparément.
7. Extraire la mention : Bien, Assez bien, etc.
8. Extraire les dates lorsqu'elles sont lisibles.
9. Les preuves doivent être des extraits exacts du texte OCR.
10. Ne pas supprimer les informations utiles à cause
    des erreurs mineures de reconnaissance OCR.
11. Le document_name doit être exactement :
    {document_name}

TEXTE OCR :

{ocr_text}

Retourne uniquement le JSON valide.
"""

        # Appel Gemini
        response = self.llm.invoke(prompt)

        # Normalisation Gemini / Ollama
        raw_output = normalize_llm_content(response.content)

        print("\n===== REPONSE BRUTE GEMINI =====")
        print(raw_output)

        if not raw_output:
            raise ValueError(
                f"Le LLM a retourné une réponse vide pour {document_name}"
            )

        try:

            # Nettoyage des blocs Markdown
            cleaned_output = raw_output.strip()

            cleaned_output = re.sub(
                r"^```(?:json)?\s*|\s*```$",
                "",
                cleaned_output,
                flags=re.IGNORECASE
            ).strip()

            # Extraction JSON si le modèle ajoute du texte autour
            if not cleaned_output.startswith("{"):
                start = cleaned_output.find("{")
                end = cleaned_output.rfind("}")

                if start != -1 and end > start:
                    cleaned_output = cleaned_output[start:end + 1]

            # Conversion JSON vers dictionnaire
            data = json.loads(cleaned_output)

            # Validation Pydantic
            result = DocumentsExtraction.model_validate(data)

            if not result.documents:
                raise ValueError(
                    "Aucun document n'a été extrait par le modèle."
                )

            # Le nom du fichier Python est la référence
            for document in result.documents:
                document.document_name = document_name

            print("\nExtraction structurée réussie.")

            return result

        except Exception as error:

            print("\nErreur pendant la validation JSON :")
            print(error)

            print("\nRéponse reçue :")
            print(raw_output)

            raise
