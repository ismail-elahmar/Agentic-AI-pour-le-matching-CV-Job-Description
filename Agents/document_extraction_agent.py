
import json
import re

from schema.document_schema import DocumentsExtraction
from utils.llm_config import get_llm
from utils.llm_json import normalize_llm_content


class DocumentExtractionAgent:

    def __init__(self):
        self.llm = get_llm()

    def _clean_json_response(self, raw_output: str) -> str:
        """Nettoie les balises Markdown et extrait l'objet JSON."""

        cleaned = raw_output.strip()

        # Supprimer les balises Markdown
        cleaned = re.sub(
            r"^```(?:json)?\s*",
            "",
            cleaned,
            flags=re.IGNORECASE
        )

        cleaned = re.sub(
            r"\s*```$",
            "",
            cleaned
        ).strip()

        # Extraire le premier objet JSON complet
        start = cleaned.find("{")
        end = cleaned.rfind("}")

        if start == -1 or end <= start:
            raise ValueError("Aucun objet JSON trouvé dans la réponse du LLM.")

        return cleaned[start:end + 1]

    def _parse_json(self, cleaned_output: str, document_name: str):
        """Parse le JSON et affiche un diagnostic en cas d'erreur."""

        try:
            return json.loads(cleaned_output)

        except json.JSONDecodeError as error:

            print("\nERREUR JSON DANS DOCUMENT EXTRACTION")
            print("Document :", document_name)
            print("Erreur :", error)
            print("Ligne :", error.lineno)
            print("Colonne :", error.colno)

            start = max(0, error.pos - 150)
            end = min(len(cleaned_output), error.pos + 150)

            print("Extrait problématique :")
            print(repr(cleaned_output[start:end]))

            raise

    def analyze(self, document_name: str, ocr_text: str):

        if not ocr_text or not ocr_text.strip():
            raise ValueError("Texte OCR vide.")

        print(f"\nAnalyse du document : {document_name}")

        prompt = f"""
Tu es un expert en extraction de données
à partir de documents administratifs.

Analyse attentivement le texte OCR fourni.

Retourne UN SEUL objet JSON contenant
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
    {json.dumps(document_name, ensure_ascii=False)}

RÈGLES JSON STRICTES :

- Retourner uniquement un objet JSON valide.
- Ne jamais utiliser de balises Markdown.
- Échapper les guillemets et caractères spéciaux.
- Ne jamais mettre de retour à la ligne brut dans une chaîne JSON.
- Utiliser \\n pour représenter un retour à la ligne dans une chaîne.
- Respecter exactement la structure demandée.
- Ne jamais ajouter de commentaires.

TEXTE OCR :

{ocr_text}

Retourne uniquement le JSON valide.
"""

        # Appel du LLM
        response = self.llm.invoke(prompt)

        raw_output = normalize_llm_content(response.content)

        if not raw_output:
            raise ValueError(
                f"Le LLM a retourné une réponse vide pour {document_name}"
            )

        cleaned_output = self._clean_json_response(raw_output)

        # Première tentative de parsing
        try:
            data = self._parse_json(cleaned_output, document_name)

        except json.JSONDecodeError:

            print("Tentative de correction du JSON par le LLM...")

            repair_prompt = f"""
Tu es un expert en correction JSON.

Corrige le JSON suivant afin qu'il soit strictement valide.

IMPORTANT :
- Conserve toutes les informations existantes.
- Ne modifie pas le sens des informations.
- N'invente aucune donnée.
- Échappe correctement les caractères spéciaux.
- Remplace les retours à la ligne bruts dans les chaînes
  par des caractères JSON échappés.
- Retourne uniquement le JSON corrigé.
- Respecte la structure originale.

JSON À CORRIGER :

{cleaned_output}
"""

            repair_response = self.llm.invoke(repair_prompt)

            repaired_output = normalize_llm_content(
                repair_response.content
            )

            if not repaired_output:
                raise ValueError(
                    f"Correction JSON vide pour {document_name}"
                )

            cleaned_output = self._clean_json_response(
                repaired_output
            )

            # Deuxième tentative
            data = self._parse_json(
                cleaned_output,
                document_name
            )

        # Validation du schéma Pydantic
        result = DocumentsExtraction.model_validate(data)

        if not result.documents:
            raise ValueError(
                "Aucun document n'a été extrait par le modèle."
            )

        for document in result.documents:
            document.document_name = document_name

        return result
