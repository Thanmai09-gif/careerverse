"""User, StudentProfile, and EducationRecord ORM models (Phase 2 Foundation)."""

from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin


class User(Base, TimestampMixin):
    """Authentication & authorization identity table."""

    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('student', 'admin')", name="ck_users_role"),)

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="student", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    student_profile: Mapped["StudentProfile | None"] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )


class StudentProfile(Base, TimestampMixin):
    """Structured student profile feeding all four CareerVerse engines."""

    __tablename__ = "student_profiles"
    __table_args__ = (
        CheckConstraint(
            "profile_completion_pct BETWEEN 0 AND 100",
            name="ck_student_profiles_completion_pct",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    career_goal: Mapped[str | None] = mapped_column(String(200), nullable=True)

    # Flexible structured fields stored as portable JSON (JSONB in Postgres later if indexed).
    programming_languages: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    preferred_industries: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    preferred_locations: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    projects_json: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    certifications_json: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    interests_riasec: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    profile_completion_pct: Mapped[int] = mapped_column(Integer, default=20, nullable=False)

    user: Mapped["User"] = relationship(back_populates="student_profile")
    education_records: Mapped[list["EducationRecord"]] = relationship(
        back_populates="student_profile",
        cascade="all, delete-orphan",
    )


class EducationRecord(Base, TimestampMixin):
    """Academic history entries linked to a student profile."""

    __tablename__ = "education_records"
    __table_args__ = (
        CheckConstraint("gpa_scale > 0", name="ck_education_gpa_scale_positive"),
        CheckConstraint("gpa_value >= 0 AND gpa_value <= gpa_scale", name="ck_education_gpa_range"),
        CheckConstraint(
            "graduation_year BETWEEN 1990 AND 2040",
            name="ck_education_graduation_year",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    student_profile_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("student_profiles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    degree: Mapped[str] = mapped_column(String(120), nullable=False)
    branch: Mapped[str] = mapped_column(String(120), nullable=False)
    institution: Mapped[str] = mapped_column(String(200), nullable=False)
    gpa_value: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    gpa_scale: Mapped[float] = mapped_column(Numeric(5, 2), default=10.0, nullable=False)
    graduation_year: Mapped[int] = mapped_column(Integer, nullable=False)

    student_profile: Mapped["StudentProfile"] = relationship(back_populates="education_records")
