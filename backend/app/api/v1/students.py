"""Student profile, education, and cross-engine aggregated dashboard REST endpoints."""

from fastapi import APIRouter, Depends, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import require_roles
from app.models.career import AptitudeAttempt, Recommendation
from app.models.competency import SkillGapReport, StudentSkill
from app.models.industry import JobApplication, SavedOpportunity
from app.models.learning import QuizAttempt, UploadedDocument
from app.models.user import User
from app.schemas.student import (
    EducationCreateRequest,
    EducationResponse,
    StudentProfileResponse,
    StudentProfileUpdateRequest,
)
from app.services.auth_service import (
    add_education_record,
    get_or_create_student_profile,
    update_student_profile,
)

router = APIRouter()


@router.get("/me/profile", response_model=StudentProfileResponse)
def get_my_profile(
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    return get_or_create_student_profile(db, current_user)


@router.put("/me/profile", response_model=StudentProfileResponse)
def update_my_profile(
    payload: StudentProfileUpdateRequest,
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    return update_student_profile(db, current_user, payload)


@router.post(
    "/me/education",
    response_model=EducationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_education_record(
    payload: EducationCreateRequest,
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    return add_education_record(db, current_user, payload)


@router.get("/me/dashboard")
def get_student_dashboard(
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    """Aggregated real-time summary across all four CareerVerse engines."""
    profile = get_or_create_student_profile(db, current_user)

    latest_apt = db.scalar(
        select(AptitudeAttempt)
        .where(AptitudeAttempt.user_id == current_user.id)
        .order_by(desc(AptitudeAttempt.created_at))
        .limit(1)
    )
    top_rec = db.scalar(
        select(Recommendation)
        .options(joinedload(Recommendation.career_role))
        .where(Recommendation.user_id == current_user.id)
        .order_by(desc(Recommendation.created_at), desc(Recommendation.suitability_score))
        .limit(1)
    )
    latest_gap = db.scalar(
        select(SkillGapReport)
        .where(SkillGapReport.user_id == current_user.id)
        .order_by(desc(SkillGapReport.created_at))
        .limit(1)
    )

    verified_skills = (
        db.scalar(
            select(func.count(StudentSkill.id)).where(
                StudentSkill.student_profile_id == profile.id,
                StudentSkill.verification_status == "verified",
            )
        )
        or 0
    )
    total_skills = (
        db.scalar(
            select(func.count(StudentSkill.id)).where(
                StudentSkill.student_profile_id == profile.id,
            )
        )
        or 0
    )
    docs_count = (
        db.scalar(
            select(func.count(UploadedDocument.id)).where(
                UploadedDocument.user_id == current_user.id
            )
        )
        or 0
    )
    quiz_attempts = db.scalars(
        select(QuizAttempt).where(QuizAttempt.user_id == current_user.id)
    ).all()
    avg_quiz_acc = (
        round(sum(float(a.accuracy_pct) for a in quiz_attempts) / len(quiz_attempts), 1)
        if quiz_attempts
        else None
    )
    saved_count = (
        db.scalar(
            select(func.count(SavedOpportunity.id)).where(
                SavedOpportunity.user_id == current_user.id
            )
        )
        or 0
    )
    apps_count = (
        db.scalar(
            select(func.count(JobApplication.id)).where(JobApplication.user_id == current_user.id)
        )
        or 0
    )

    return {
        "profile_completion_pct": profile.profile_completion_pct,
        "career_goal": profile.career_goal,
        "education_count": len(profile.education_records),
        "engine1": {
            "aptitude_overall_score": float(latest_apt.overall_score) if latest_apt else None,
            "has_riasec": bool(profile.interests_riasec),
            "top_recommendation": {
                "title": top_rec.career_role.title,
                "score": float(top_rec.suitability_score),
                "career_role_id": str(top_rec.career_role_id),
            }
            if top_rec
            else None,
        },
        "engine2": {
            "tracked_skills": total_skills,
            "verified_skills": verified_skills,
            "latest_readiness_pct": float(latest_gap.readiness_pct) if latest_gap else None,
            "latest_target_role": (latest_gap.summary_stats or {}).get("career_role_title")
            if latest_gap
            else None,
            "missing_skills_count": (latest_gap.summary_stats or {}).get("missing_skills_count")
            if latest_gap
            else None,
        },
        "engine3": {
            "documents_uploaded": docs_count,
            "quizzes_completed": len(quiz_attempts),
            "average_quiz_accuracy_pct": avg_quiz_acc,
        },
        "engine4": {
            "saved_opportunities": saved_count,
            "tracked_applications": apps_count,
        },
    }
