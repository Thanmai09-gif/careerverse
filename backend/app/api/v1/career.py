"""Engine 1 REST router: career roles, aptitude, RIASEC, recommendations & assessments."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.career import (
    AptitudeAttempt,
    AptitudeQuestion,
    Assessment,
    AssessmentResult,
    CareerCompetency,
    CareerRole,
    Recommendation,
)
from app.models.user import User
from app.services.career_service import (
    generate_career_recommendations,
    submit_aptitude_attempt,
    submit_technical_assessment,
)

router = APIRouter()


class AptitudeSubmitRequest(BaseModel):
    answers: dict[str, int] = Field(min_length=1)


class TechAssessmentSubmitRequest(BaseModel):
    answers: dict[str, int] = Field(min_length=1)


@router.get("/roles")
def list_roles(
    domain: str | None = None,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(CareerRole)
        .options(joinedload(CareerRole.competencies).joinedload(CareerCompetency.skill))
        .order_by(CareerRole.title)
    )
    if domain:
        stmt = stmt.where(CareerRole.domain_category == domain)
    roles = db.scalars(stmt).unique().all()
    return [
        {
            "id": str(r.id),
            "title": r.title,
            "onet_soc_code": r.onet_soc_code,
            "domain_category": r.domain_category,
            "description": r.description,
            "experience_band": r.experience_band,
            "competency_count": len(r.competencies),
            "top_skills": [
                c.skill.name
                for c in sorted(r.competencies, key=lambda x: -float(x.importance_weight))[:5]
            ],
        }
        for r in roles
    ]


@router.get("/roles/{role_id}")
def get_role_detail(
    role_id: UUID,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = (
        db.scalars(
            select(CareerRole)
            .options(joinedload(CareerRole.competencies).joinedload(CareerCompetency.skill))
            .where(CareerRole.id == role_id)
        )
        .unique()
        .first()
    )
    if role is None:
        raise HTTPException(status_code=404, detail="Career role not found.")
    return {
        "id": str(role.id),
        "title": role.title,
        "onet_soc_code": role.onet_soc_code,
        "domain_category": role.domain_category,
        "description": role.description,
        "experience_band": role.experience_band,
        "riasec_profile": role.riasec_profile,
        "aptitude_weights": role.aptitude_weights,
        "roadmap_stages": role.roadmap_stages,
        "competencies": [
            {
                "skill_id": str(c.skill_id),
                "skill_name": c.skill.name,
                "category": c.skill.category,
                "required_proficiency": float(c.required_proficiency),
                "importance_weight": float(c.importance_weight),
                "is_core": c.is_core,
            }
            for c in sorted(role.competencies, key=lambda x: -float(x.importance_weight))
        ],
    }


@router.get("/roles/{role_id}/roadmap")
def get_role_roadmap(
    role_id: UUID,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = db.get(CareerRole, role_id)
    if role is None:
        raise HTTPException(status_code=404, detail="Career role not found.")
    return {
        "career_role_id": str(role.id),
        "title": role.title,
        "stages": role.roadmap_stages,
    }


@router.get("/aptitude/questions")
def get_aptitude_questions(
    _user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    """Return aptitude MCQs WITHOUT answer keys or explanations."""
    questions = db.scalars(
        select(AptitudeQuestion).order_by(AptitudeQuestion.dimension, AptitudeQuestion.difficulty)
    ).all()
    return [
        {
            "id": str(q.id),
            "dimension": q.dimension,
            "difficulty": q.difficulty,
            "question_text": q.question_text,
            "options": q.options_json,
        }
        for q in questions
    ]


@router.post("/aptitude/submit")
def submit_aptitude(
    payload: AptitudeSubmitRequest,
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    attempt = submit_aptitude_attempt(db, current_user, payload.answers)
    return {
        "attempt_id": str(attempt.id),
        "dimension_scores": attempt.dimension_scores,
        "overall_score": float(attempt.overall_score),
        "completed_at": attempt.completed_at.isoformat() if attempt.completed_at else None,
    }


@router.get("/aptitude/latest")
def get_latest_aptitude(
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    attempt = db.scalar(
        select(AptitudeAttempt)
        .where(AptitudeAttempt.user_id == current_user.id)
        .order_by(desc(AptitudeAttempt.created_at))
        .limit(1)
    )
    if attempt is None:
        return None
    return {
        "attempt_id": str(attempt.id),
        "dimension_scores": attempt.dimension_scores,
        "overall_score": float(attempt.overall_score),
        "completed_at": attempt.completed_at.isoformat() if attempt.completed_at else None,
    }


@router.post("/recommendations/generate")
def generate_recommendations(
    top_n: int = 6,
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    return generate_career_recommendations(db, current_user, top_n=min(max(top_n, 1), 15))


@router.get("/recommendations")
def get_latest_recommendations(
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    recs = db.scalars(
        select(Recommendation)
        .options(joinedload(Recommendation.career_role))
        .where(Recommendation.user_id == current_user.id)
        .order_by(desc(Recommendation.created_at), desc(Recommendation.suitability_score))
        .limit(6)
    ).all()
    return [
        {
            "id": str(r.id),
            "career_role_id": str(r.career_role_id),
            "career_title": r.career_role.title,
            "domain_category": r.career_role.domain_category,
            "suitability_score": float(r.suitability_score),
            "score_breakdown": r.score_breakdown,
            "explanation": r.explanation_json,
            "model_version": r.model_version,
        }
        for r in recs
    ]


@router.get("/assessments")
def list_technical_assessments(
    _user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(Assessment).where(Assessment.is_active.is_(True)).order_by(Assessment.title)
    ).all()
    return [
        {
            "id": str(a.id),
            "title": a.title,
            "skill_domain": a.skill_domain,
            "difficulty": a.difficulty,
            "question_count": len(a.questions_json),
            "questions": [
                {"idx": i, "q": q["q"], "options": q["options"], "topic": q.get("topic", "General")}
                for i, q in enumerate(a.questions_json)
            ],
        }
        for a in rows
    ]


@router.post("/assessments/{assessment_id}/submit")
def submit_assessment(
    assessment_id: UUID,
    payload: TechAssessmentSubmitRequest,
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    try:
        return submit_technical_assessment(db, current_user, assessment_id, payload.answers)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/assessments/results")
def list_assessment_results(
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(AssessmentResult)
        .where(AssessmentResult.user_id == current_user.id)
        .order_by(desc(AssessmentResult.created_at))
        .limit(20)
    ).all()
    return [
        {
            "id": str(r.id),
            "assessment_id": str(r.assessment_id),
            "score_pct": float(r.score_pct),
            "topic_breakdown": r.topic_breakdown,
            "completed_at": r.completed_at.isoformat() if r.completed_at else None,
        }
        for r in rows
    ]
