"""SQLAlchemy ORM models package (all 25 normalized CareerVerse tables).

Importing all models here ensures Alembic `target_metadata` discovers every table.
"""

from app.models.career import (
    AptitudeAttempt,
    AptitudeQuestion,
    AptitudeResponse,
    Assessment,
    AssessmentResult,
    CareerCompetency,
    CareerRole,
    Recommendation,
)
from app.models.competency import LearningResource, Skill, SkillGapReport, StudentSkill
from app.models.industry import JobApplication, JobDescription, JobSkill, SavedOpportunity
from app.models.learning import (
    DocumentChunk,
    GeneratedQuiz,
    LearningSession,
    QuizAttempt,
    QuizQuestion,
    UploadedDocument,
)
from app.models.user import EducationRecord, StudentProfile, User

__all__ = [
    "User",
    "StudentProfile",
    "EducationRecord",
    "Skill",
    "StudentSkill",
    "LearningResource",
    "SkillGapReport",
    "CareerRole",
    "CareerCompetency",
    "AptitudeQuestion",
    "AptitudeAttempt",
    "AptitudeResponse",
    "Assessment",
    "AssessmentResult",
    "Recommendation",
    "UploadedDocument",
    "DocumentChunk",
    "LearningSession",
    "GeneratedQuiz",
    "QuizQuestion",
    "QuizAttempt",
    "JobDescription",
    "JobSkill",
    "SavedOpportunity",
    "JobApplication",
]
