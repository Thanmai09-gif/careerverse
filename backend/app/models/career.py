"""Engine 1 ORM models: career roles, competencies, aptitude, assessments, recommendations."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin


class CareerRole(Base, TimestampMixin):
    """Target industry occupation grounded in O*NET / ESCO reference profiles."""

    __tablename__ = "career_roles"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    onet_soc_code: Mapped[str | None] = mapped_column(String(32), unique=True, nullable=True)
    title: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    domain_category: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    riasec_profile: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    aptitude_weights: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    roadmap_stages: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    experience_band: Mapped[str] = mapped_column(
        String(60), default="Entry / Fresher", nullable=False
    )

    competencies: Mapped[list["CareerCompetency"]] = relationship(
        back_populates="career_role",
        cascade="all, delete-orphan",
    )


class CareerCompetency(Base, TimestampMixin):
    """Required skill and importance weight for a specific career role."""

    __tablename__ = "career_competencies"
    __table_args__ = (
        UniqueConstraint("career_role_id", "skill_id", name="uq_career_role_skill"),
        CheckConstraint("required_proficiency BETWEEN 1 AND 5", name="ck_career_comp_req_prof"),
        CheckConstraint("importance_weight > 0", name="ck_career_comp_importance"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    career_role_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("career_roles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    skill_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("skills.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    required_proficiency: Mapped[float] = mapped_column(Numeric(4, 2), nullable=False)
    importance_weight: Mapped[float] = mapped_column(Numeric(4, 2), default=1.0, nullable=False)
    is_core: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    career_role: Mapped["CareerRole"] = relationship(back_populates="competencies")
    skill: Mapped["Skill"] = relationship()  # noqa: F821


class AptitudeQuestion(Base, TimestampMixin):
    """MCQ bank item evaluating 5 aptitude dimensions."""

    __tablename__ = "aptitude_questions"
    __table_args__ = (
        CheckConstraint(
            "dimension IN ('logical', 'numerical', 'analytical', 'verbal', 'problem_solving')",
            name="ck_apt_question_dimension",
        ),
        CheckConstraint("correct_option_idx BETWEEN 0 AND 3", name="ck_apt_correct_idx"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    dimension: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    options_json: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    correct_option_idx: Mapped[int] = mapped_column(Integer, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)


class AptitudeAttempt(Base, TimestampMixin):
    """Completed aptitude assessment attempt storing normalized 0–100 sub-scores."""

    __tablename__ = "aptitude_attempts"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    dimension_scores: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    overall_score: Mapped[float] = mapped_column(Numeric(5, 2), default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="completed", nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    responses: Mapped[list["AptitudeResponse"]] = relationship(
        back_populates="attempt",
        cascade="all, delete-orphan",
    )


class AptitudeResponse(Base, TimestampMixin):
    """Individual question response inside an aptitude attempt."""

    __tablename__ = "aptitude_responses"
    __table_args__ = (UniqueConstraint("attempt_id", "question_id", name="uq_attempt_question"),)

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    attempt_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("aptitude_attempts.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    question_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("aptitude_questions.id", ondelete="CASCADE"),
        nullable=False,
    )
    selected_option_idx: Mapped[int] = mapped_column(Integer, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)

    attempt: Mapped["AptitudeAttempt"] = relationship(back_populates="responses")


class Assessment(Base, TimestampMixin):
    """Structured technical skill assessment definition."""

    __tablename__ = "assessments"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    title: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    skill_domain: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    questions_json: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class AssessmentResult(Base, TimestampMixin):
    """Recorded technical assessment score feeding Engine 2 verified proficiency."""

    __tablename__ = "assessment_results"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    assessment_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("assessments.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    score_pct: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    topic_breakdown: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Recommendation(Base, TimestampMixin):
    """Explainable career recommendation record persisted per generation run."""

    __tablename__ = "recommendations"
    __table_args__ = (
        CheckConstraint("suitability_score BETWEEN 0 AND 100", name="ck_rec_suitability_score"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    career_role_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("career_roles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    rec_type: Mapped[str] = mapped_column(String(40), default="career_hybrid", nullable=False)
    suitability_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    score_breakdown: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    explanation_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    model_version: Mapped[str] = mapped_column(String(60), default="v1.0", nullable=False)

    career_role: Mapped["CareerRole"] = relationship()
