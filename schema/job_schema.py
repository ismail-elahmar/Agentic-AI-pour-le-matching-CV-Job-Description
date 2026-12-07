from pydantic import BaseModel, Field


class JobRequirements(BaseModel):
    job_title: str
    required_degree: str | None = None
    min_experience_years: float = Field(default=0, ge=0)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
