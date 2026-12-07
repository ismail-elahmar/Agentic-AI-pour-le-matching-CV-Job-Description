
from typing import Literal
from pydantic import BaseModel, Field


class VerificationItem(BaseModel):

    document_name: str

    category: Literal[
        "education",
        "experience",
        "certification",
        "skills",
        "languages",
        "projects",
        "other"
    ]

    document_information: str

    cv_information: str | None = None

    status: Literal[
        "MATCHED",
        "NOT_FOUND",
        "MISMATCH",
        "NEEDS_REVIEW"
    ]

    document_evidence: str

    cv_evidence: str | None = None

    explanation: str


class VerificationResult(BaseModel):

    total_documents: int = 0
    matched: int = 0
    not_found: int = 0
    mismatched: int = 0
    needs_review: int = 0

    results: list[VerificationItem] = Field(
        default_factory=list
    )
