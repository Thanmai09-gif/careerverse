"""Student profile and education DTOs (Pydantic v2)."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProjectItem(BaseModel):
    title: str = Field(min_length=2, max_length=150)
    description: str = Field(default="", max_length=1000)
    tech_stack: list[str] = Field(default_factory=list)


class CertificationItem(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    issuer: str = Field(default="", max_length=150)
    year: int | None = Field(default=None, ge=1990, le=2040)


class EducationCreateRequest(BaseModel):
    degree: str = Field(min_length=2, max_length=120)
    branch: str = Field(min_length=2, max_length=120)
    institution: str = Field(min_length=2, max_length=200)
    gpa_value: float = Field(ge=0)
    gpa_scale: float = Field(default=10.0, gt=0, le=100)
    graduation_year: int = Field(ge=1990, le=2040)

    @model_validator(mode="after")
    def validate_gpa_bounds(self) -> "EducationCreateRequest":
        if self.gpa_value > self.gpa_scale:
            raise ValueError("gpa_value cannot exceed gpa_scale.")
        return self


class EducationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    degree: str
    branch: str
    institution: str
    gpa_value: float
    gpa_scale: float
    graduation_year: int


class StudentProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    bio: str | None = Field(default=None, max_length=1000)
    career_goal: str | None = Field(default=None, max_length=200)
    programming_languages: list[str] | None = None
    preferred_industries: list[str] | None = None
    preferred_locations: list[str] | None = None
    projects_json: list[ProjectItem] | None = None
    certifications_json: list[CertificationItem] | None = None


class StudentProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    full_name: str
    bio: str | None
    career_goal: str | None
    programming_languages: list[str]
    preferred_industries: list[str]
    preferred_locations: list[str]
    projects_json: list[dict]
    certifications_json: list[dict]
    interests_riasec: dict
    profile_completion_pct: int
    education_records: list[EducationResponse] = Field(default_factory=list)
    updated_at: datetime
