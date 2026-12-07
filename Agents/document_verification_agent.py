
import json
from pathlib import Path

from schema.verification_schema import VerificationResult
from utils.llm_config import get_llm
from utils.llm_json import parse_json, normalize_llm_content


class DocumentVerificationAgent:

    def __init__(self):

        # Gemini configuration
        self.llm = get_llm()

        # Même modèle pour les tentatives de récupération
        self.llm_fallback = get_llm()

    def verify(self, cv_json_path, documents_json_path):

        # ==========================================
        # 1. CHARGEMENT DES DONNEES
        # ==========================================

        with open(cv_json_path, "r", encoding="utf-8") as f:
            cv_data = json.load(f)

        with open(documents_json_path, "r", encoding="utf-8") as f:
            documents_data = json.load(f)

        compact_documents = self.prepare_documents(documents_data)

        cv_json = json.dumps(
            cv_data,
            ensure_ascii=False,
            indent=2
        )

        documents_json = json.dumps(
            compact_documents,
            ensure_ascii=False,
            indent=2
        )

        # ==========================================
        # 2. CONSTRUCTION DU PROMPT
        # ==========================================

        prompt = f"""
Tu es un expert en vérification de CV.

Compare les informations du CV avec les documents justificatifs.

CV :
{cv_json}

DOCUMENTS :
{documents_json}

Pour chaque information importante, crée un résultat.

Catégories :
education, experience, certification, skills,
languages, projects, other.

Statuts :

MATCHED :
Information confirmée dans les deux sources.

NOT_FOUND :
Information du document absente du CV.

MISMATCH :
Contradiction explicite entre les deux sources.

NEEDS_REVIEW :
Information ambiguë ou correspondance incertaine.

RÈGLES :

- Comparer les noms en ignorant les différences de casse.
- Comparer les diplômes et les spécialités.
- Comparer les établissements.
- Comparer les dates lorsqu'elles sont disponibles.
- Ne pas considérer une information absente comme une contradiction.
- Ne jamais inventer de preuves.
- Donner une explication en français.
- Examiner chaque document.
- Ne pas déclarer une correspondance parfaite si une information importante est contradictoire.

Retourne uniquement un JSON valide selon cette structure :

{{
    "results": [
        {{
            "document_name": "nom du document",
            "category": "education",
            "document_information": "information du document",
            "cv_information": null,
            "status": "NOT_FOUND",
            "document_evidence": "preuve du document",
            "cv_evidence": null,
            "explanation": "explication"
        }}
    ]
}}
"""

        # ==========================================
        # 3. APPEL AU MODELE
        # ==========================================

        print("\nNombre de caractères du CV :", len(cv_json))
        print("Nombre de caractères des documents :", len(documents_json))
        print("Nombre de caractères du prompt :", len(prompt))

        data = None
        result = None
        last_error = None

        llm_attempts = [
            self.llm,
            self.llm,
            self.llm_fallback
        ]

        for attempt, llm in enumerate(llm_attempts, start=1):

            try:

                response = llm.invoke(prompt)

                # IMPORTANT : convertir la réponse Gemini en texte
                raw_output = normalize_llm_content(response.content)

                print(
                    f"\n===== REPONSE BRUTE VERIFICATION "
                    f"(tentative {attempt}/3) ====="
                )
                print(raw_output)

                print("\nMétadonnées du modèle :")
                print(response.response_metadata)

                if not raw_output:
                    raise ValueError("Réponse vide du LLM.")

                # ==========================================
                # 4. CONVERSION JSON ET VALIDATION PYDANTIC
                # ==========================================

                data = parse_json(raw_output)

                result = VerificationResult.model_validate(data)

                print("\nJSON et validation Pydantic réussis.")

                break

            except Exception as error:

                last_error = error
                data = None
                result = None

                print(
                    f"\nTentative {attempt}/3 échouée : {error}"
                )

        if result is None:

            raise ValueError(
                f"Échec de la vérification après 3 tentatives : "
                f"{last_error}. Vérifie la clé API, le quota "
                f"Gemini et la réponse du modèle."
            )

        # ==========================================
        # 5. CALCUL DES STATISTIQUES
        # ==========================================

        result.total_documents = len(
            documents_data.get("documents", [])
        )

        result.matched = sum(
            item.status == "MATCHED"
            for item in result.results
        )

        result.not_found = sum(
            item.status == "NOT_FOUND"
            for item in result.results
        )

        result.mismatched = sum(
            item.status == "MISMATCH"
            for item in result.results
        )

        result.needs_review = sum(
            item.status == "NEEDS_REVIEW"
            for item in result.results
        )

        # ==========================================
        # 6. SAUVEGARDE
        # ==========================================

        output_path = Path("outputs/verification_result.json")

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(output_path, "w", encoding="utf-8") as f:

            json.dump(
                result.model_dump(),
                f,
                ensure_ascii=False,
                indent=4
            )

        print("\n========== VERIFICATION TERMINEE ==========")
        print("Nombre de documents :", result.total_documents)
        print("Correspondances :", result.matched)
        print("Informations absentes :", result.not_found)
        print("Contradictions :", result.mismatched)
        print("À vérifier :", result.needs_review)
        print("Fichier sauvegardé :", output_path)

        return result

    def prepare_documents(self, documents_data):

        compact_documents = []

        for doc in documents_data.get("documents", []):

            compact_documents.append({

                "document_name": doc.get("document_name"),
                "document_type": doc.get("document_type"),
                "holder_name": doc.get("holder_name"),
                "birth_date": doc.get("birth_date"),
                "birth_place": doc.get("birth_place"),
                "degree": doc.get("degree"),
                "field_of_study": doc.get("field_of_study"),
                "grade": doc.get("grade"),
                "academic_year": doc.get("academic_year"),
                "institution": doc.get("institution"),
                "university": doc.get("university"),
                "issue_date": doc.get("issue_date"),
                "evidence": doc.get("evidence", [])

            })

        return {"documents": compact_documents}
