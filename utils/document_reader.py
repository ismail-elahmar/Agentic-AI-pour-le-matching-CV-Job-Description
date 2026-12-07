
import pymupdf
import pytesseract

from PIL import Image
from pathlib import Path
from io import BytesIO


# Configuration Windows
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


def read_document(file_path: str) -> str:

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Document introuvable : {path}"
        )

    extension = path.suffix.lower()

    if extension == ".pdf":

        extracted_pages = []

        with pymupdf.open(file_path) as pdf:

            for number, page in enumerate(pdf, start=1):

                print(f"OCR : page {number}/{len(pdf)}")

                # Convertir la page en image haute résolution
                pix = page.get_pixmap(
                    matrix=pymupdf.Matrix(3, 3),
                    alpha=False
                )

                image = Image.open(
                    BytesIO(pix.tobytes("png"))
                )

                # OCR
                text = pytesseract.image_to_string(
                    image,
                    lang="fra+eng",
                    config="--psm 3"
                )
            
                print(f"\nTexte reconnu page {number}:")
                print(text)

                print("Nombre de caractères :", len(text))
                extracted_pages.append(
                    f"[Page {number}]\n{text}"
                )

        result = "\n".join(extracted_pages)

    elif extension in [".png", ".jpg", ".jpeg", ".tiff"]:

        image = Image.open(file_path)

        result = pytesseract.image_to_string(
            image,
            lang="fra+eng",
            config="--psm 3"
        )

    else:

        raise ValueError(
            "Formats acceptés : PDF, PNG, JPG, JPEG, TIFF"
        )

    if not result.strip():

        raise ValueError(
            "OCR impossible : aucun texte reconnu."
        )

    return result.strip()
