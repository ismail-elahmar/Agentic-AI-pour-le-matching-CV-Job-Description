
from pydantic import BaseModel, Field


class DocumentInformation(BaseModel):
    document_name: str
    document_type: str | None = None

    holder_name: str | None = None
    birth_date: str | None = None
    birth_place: str | None = None

    degree: str | None = None
    field_of_study: str | None = None
    grade: str | None = None
    academic_year: str | None = None

    institution: str | None = None
    university: str | None = None

    company: str | None = None
    position: str | None = None
    certificate_name: str | None = None

    issue_date: str | None = None
    start_date: str | None = None
    end_date: str | None = None

    student_number: str | None = None

    skills: list[str] = Field(default_factory=list)
    additional_information: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(
        default_factory=list,
        description="Extraits exacts du texte OCR"
    )


class DocumentsExtraction(BaseModel):
    documents: list[DocumentInformation] = Field(
        default_factory=list
    )
