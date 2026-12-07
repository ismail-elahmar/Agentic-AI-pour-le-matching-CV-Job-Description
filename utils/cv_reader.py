
import pymupdf
from docx import Document
from pathlib import Path


def read_cv(file_path: str) -> str:

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"CV introuvable : {path}")

    extension = path.suffix.lower()

    if extension == ".pdf":

        text = []

        with pymupdf.open(file_path) as pdf:
            for page in pdf:
                text.append(page.get_text())

        result = "\n".join(text).strip()

    elif extension == ".docx":

        document = Document(file_path)
        parts = []

        for paragraph in document.paragraphs:
            if paragraph.text.strip():
                parts.append(paragraph.text)

        for table in document.tables:
            for row in table.rows:
                row_text = " | ".join(
                    cell.text.strip() for cell in row.cells
                )
                parts.append(row_text)

        result = "\n".join(parts).strip()

    else:
        raise ValueError("Format non supporté. Utilisez PDF ou DOCX.")

    if not result:
        raise ValueError(
            "Aucun texte détecté. Le document est peut-être scanné."
        )

    return result
