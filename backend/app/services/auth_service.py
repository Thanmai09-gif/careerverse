"""Authentication and student profile business logic."""

import logging

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import EducationRecord, StudentProfile, User
from app.schemas.auth import LoginRequest, RegisterRequest, UserResponse
from app.schemas.student import EducationCreateRequest, StudentProfileUpdateRequest

logger = logging.getLogger(__name__)


def _to_user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
        full_name=user.student_profile.full_name if user.student_profile else None,
        created_at=user.created_at,
    )


def _compute_profile_completion(profile: StudentProfile) -> int:
    """Transparent deterministic completeness score (0–100%)."""
    checks = [
        bool(profile.full_name),
        bool(profile.career_goal),
        bool(profile.bio),
        len(profile.programming_languages) > 0,
        len(profile.preferred_industries) > 0,
        len(profile.preferred_locations) > 0,
        len(profile.projects_json) > 0,
        len(profile.certifications_json) > 0,
        len(profile.education_records) > 0,
        bool(profile.interests_riasec),
    ]
    return round((sum(checks) / len(checks)) * 100)


def register_student(db: Session, payload: RegisterRequest) -> tuple[str, UserResponse]:
    """Create a new student User + linked empty StudentProfile atomically."""
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        role="student",  # Public registration never grants elevated admin role.
        is_active=True,
    )
    profile = StudentProfile(user=user, full_name=payload.full_name, profile_completion_pct=10)
    db.add(user)
    db.add(profile)
    db.commit()
    db.refresh(user)
    db.refresh(profile)

    logger.info("Registered new student account: user_id=%s", user.id)
    token = create_access_token(user_id=user.id, role=user.role)
    return token, _to_user_response(user)


def authenticate_user(db: Session, payload: LoginRequest) -> tuple[str, UserResponse]:
    """Validate credentials and issue a signed JWT access token."""
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.password_hash):
        logger.warning("Failed login attempt for email=%s", payload.email)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated.",
        )

    token = create_access_token(user_id=user.id, role=user.role)
    return token, _to_user_response(user)


def get_or_create_student_profile(db: Session, user: User) -> StudentProfile:
    """Return the student's profile, creating a minimal one if missing."""
    if user.student_profile is not None:
        return user.student_profile
    profile = StudentProfile(user_id=user.id, full_name=user.email.split("@")[0])
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def update_student_profile(
    db: Session,
    user: User,
    payload: StudentProfileUpdateRequest,
) -> StudentProfile:
    """Update profile fields supplied in payload and recalculate completeness."""
    profile = get_or_create_student_profile(db, user)
    update_data = payload.model_dump(exclude_unset=True)

    list_fields = {"programming_languages", "preferred_industries", "preferred_locations"}
    for key, value in update_data.items():
        if key in list_fields and value is not None:
            # Strip whitespace and deduplicate while preserving order.
            cleaned = list(dict.fromkeys(item.strip() for item in value if item.strip()))
            setattr(profile, key, cleaned)
        else:
            setattr(profile, key, value)

    profile.profile_completion_pct = _compute_profile_completion(profile)
    db.commit()
    db.refresh(profile)
    return profile


def add_education_record(
    db: Session,
    user: User,
    payload: EducationCreateRequest,
) -> EducationRecord:
    """Attach a new academic record to the student's profile."""
    profile = get_or_create_student_profile(db, user)
    record = EducationRecord(
        student_profile_id=profile.id,
        **payload.model_dump(),
    )
    db.add(record)
    db.flush()
    db.refresh(profile)
    profile.profile_completion_pct = _compute_profile_completion(profile)
    db.commit()
    db.refresh(record)
    return record
