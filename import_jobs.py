from pathlib import Path

from database import init_db, import_jobs_from_json

BASE_DIR = Path(__file__).resolve().parent
JSON_PATH = BASE_DIR / "data" / "jobs.json"

if __name__ == "__main__":
    init_db()

    if not JSON_PATH.exists():
        raise FileNotFoundError(
            f"Fichier introuvable : {JSON_PATH}"
        )

    result = import_jobs_from_json(JSON_PATH)

    print("\n========== IMPORTATION TERMINEE ==========")
    print(f"Offres dans le fichier : {result['total']}")
    print(f"Nouvelles offres       : {result['inserted']}")
    print(f"Offres mises à jour    : {result['updated']}")
    print("==========================================")