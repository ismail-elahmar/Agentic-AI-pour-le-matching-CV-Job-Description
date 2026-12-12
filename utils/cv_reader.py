
import os
import pymupdf
import pytesseract
from docx import Document
from io import BytesIO
from pathlib import Path
from PIL import Image


def _configure_tesseract():
    """Use an explicitly configured executable, or the platform default."""
    executable = os.getenv("TESSERACT_CMD")
    if executable:
        pytesseract.pytesseract.tesseract_cmd = executable
    elif os.name == "nt":
        windows_executable = Path(
            r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        )
        if windows_executable.is_file():
            pytesseract.pytesseract.tesseract_cmd = str(windows_executable)


def _ocr_pdf(file_path: str) -> str:
    _configure_tesseract()
    language = os.getenv("TESSERACT_LANG", "fra+eng")
    pages = []
    with pymupdf.open(file_path) as pdf:
        for page in pdf:
            pixmap = page.get_pixmap(matrix=pymupdf.Matrix(3, 3), alpha=False)
            image = Image.open(BytesIO(pixmap.tobytes("png")))
            pages.append(pytesseract.image_to_string(image, lang=language))
    return "\n".join(pages).strip()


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
        # Preserve native PDF text extraction; use OCR only for image-only PDFs.
        if not result:
            result = _ocr_pdf(str(path))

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
