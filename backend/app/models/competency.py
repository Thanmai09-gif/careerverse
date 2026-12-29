"""Engine 2 ORM models: skills taxonomy, dual-track student skills, resources, and gap reports."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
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


class Skill(Base, TimestampMixin):
    """Canonical competency taxonomy node (ESCO/O*NET aligned)."""

    __tablename__ = "skills"
    __table_args__ = (
        CheckConstraint("proficiency_scale_max BETWEEN 1 AND 10", name="ck_skills_scale_max"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    esco_uri: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    aliases: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    related_skill_names: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    prerequisite_skill_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("skills.id", ondelete="SET NULL"),
        nullable=True,
    )
    proficiency_scale_max: Mapped[int] = mapped_column(Integer, default=5, nullable=False)

    prerequisite: Mapped["Skill | None"] = relationship(remote_side=[id])


class StudentSkill(Base, TimestampMixin):
    """Dual-track competency record separating reported vs assessed proficiency."""

    __tablename__ = "student_skills"
    __table_args__ = (
        UniqueConstraint("student_profile_id", "skill_id", name="uq_student_skill_pair"),
        CheckConstraint(
            "reported_proficiency IS NULL OR reported_proficiency BETWEEN 0 AND 5",
            name="ck_student_skills_reported_range",
        ),
        CheckConstraint(
            "assessed_proficiency IS NULL OR assessed_proficiency BETWEEN 0 AND 5",
            name="ck_student_skills_assessed_range",
        ),
        CheckConstraint(
            "verification_status IN ('unverified', 'evidenced', 'verified')",
            name="ck_student_skills_verification_status",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    student_profile_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("student_profiles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    skill_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("skills.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    reported_proficiency: Mapped[float | None] = mapped_column(Numeric(4, 2), nullable=True)
    assessed_proficiency: Mapped[float | None] = mapped_column(Numeric(4, 2), nullable=True)
    confidence_score: Mapped[float] = mapped_column(Numeric(4, 2), default=0.0, nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(20), default="unverified", nullable=False
    )
    evidence_source: Mapped[str] = mapped_column(String(80), default="self_report", nullable=False)
    evidence_details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    last_assessed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    skill: Mapped["Skill"] = relationship()


class LearningResource(Base, TimestampMixin):
    """Curated learning intervention linked to a canonical skill."""

    __tablename__ = "learning_resources"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    skill_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("skills.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(40), default="guide", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), default="beginner", nullable=False)
    url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)

    skill: Mapped["Skill"] = relationship()


class SkillGapReport(Base, TimestampMixin):
    """Snapshot of a student's competency gap analysis for a target career role."""

    __tablename__ = "skill_gap_reports"
    __table_args__ = (
        CheckConstraint("readiness_pct BETWEEN 0 AND 100", name="ck_gap_readiness_pct"),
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
    readiness_pct: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    gap_items_json: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    summary_stats: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
