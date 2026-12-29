"""Engine 4 ORM models: job descriptions, parsed skills, bookmarks, and application tracker."""

from datetime import date
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin


class JobDescription(Base, TimestampMixin):
    """Job or internship posting used by Industry Intelligence & Matching."""

    __tablename__ = "job_descriptions"
    __table_args__ = (
        CheckConstraint(
            "opportunity_type IN ('internship', 'full_time', 'part_time', 'research')",
            name="ck_jd_opportunity_type",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    company_name: Mapped[str] = mapped_column(String(160), nullable=False)
    job_title: Mapped[str] = mapped_column(String(160), index=True, nullable=False)
    raw_description: Mapped[str] = mapped_column(Text, nullable=False)
    opportunity_type: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    location: Mapped[str] = mapped_column(String(120), default="India", nullable=False)
    min_education: Mapped[str] = mapped_column(String(120), default="B.Tech / B.E.", nullable=False)
    min_gpa: Mapped[float | None] = mapped_column(Numeric(4, 2), nullable=True)
    min_experience_yrs: Mapped[float] = mapped_column(Numeric(4, 1), default=0.0, nullable=False)
    application_deadline: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    parsed_meta_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    embedding_json: Mapped[list[float] | None] = mapped_column(JSON, nullable=True)

    skills: Mapped[list["JobSkill"]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan",
    )


class JobSkill(Base, TimestampMixin):
    """Extracted skill demand linked to a JobDescription."""

    __tablename__ = "job_skills"
    __table_args__ = (
        UniqueConstraint("job_id", "skill_id", name="uq_job_skill"),
        CheckConstraint(
            "requirement_type IN ('required', 'preferred')",
            name="ck_job_skill_req_type",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    job_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("job_descriptions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    skill_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("skills.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    requirement_type: Mapped[str] = mapped_column(String(20), default="required", nullable=False)
    target_proficiency: Mapped[float] = mapped_column(Numeric(4, 2), default=3.0, nullable=False)
    extraction_confidence: Mapped[float] = mapped_column(Numeric(4, 2), default=1.0, nullable=False)
    matched_span: Mapped[str] = mapped_column(String(120), default="", nullable=False)

    job: Mapped["JobDescription"] = relationship(back_populates="skills")
    skill: Mapped["Skill"] = relationship()  # noqa: F821


class SavedOpportunity(Base, TimestampMixin):
    """Student bookmark for a job/internship."""

    __tablename__ = "saved_opportunities"
    __table_args__ = (UniqueConstraint("user_id", "job_id", name="uq_saved_opp_user_job"),)

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    job_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("job_descriptions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    job: Mapped["JobDescription"] = relationship()


class JobApplication(Base, TimestampMixin):
    """Manual internal application status tracker (no external auto-submission)."""

    __tablename__ = "job_applications"
    __table_args__ = (
        UniqueConstraint("user_id", "job_id", name="uq_job_app_user_job"),
        CheckConstraint(
            "status IN ('saved', 'applied', 'assessment', 'interview', 'offer', 'rejected', 'withdrawn')",
            name="ck_job_app_status",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    job_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("job_descriptions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(30), default="applied", nullable=False)
    applied_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    interview_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)

    job: Mapped["JobDescription"] = relationship()
