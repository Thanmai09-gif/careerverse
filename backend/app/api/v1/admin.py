"""Admin analytics router for placement coordinators / faculty."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models.career import CareerRole, Recommendation
from app.models.competency import Skill, SkillGapReport
from app.models.industry import JobApplication, JobDescription
from app.models.learning import UploadedDocument
from app.models.user import User

router = APIRouter()


@router.get("/analytics")
def get_admin_analytics(
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    return {
        "total_students": db.scalar(select(func.count(User.id)).where(User.role == "student")) or 0,
        "total_career_roles": db.scalar(select(func.count(CareerRole.id))) or 0,
        "total_skills_in_taxonomy": db.scalar(select(func.count(Skill.id))) or 0,
        "active_jobs": db.scalar(
            select(func.count(JobDescription.id)).where(JobDescription.is_active.is_(True))
        )
        or 0,
        "total_recommendations": db.scalar(select(func.count(Recommendation.id))) or 0,
        "total_gap_reports": db.scalar(select(func.count(SkillGapReport.id))) or 0,
        "total_uploaded_docs": db.scalar(select(func.count(UploadedDocument.id))) or 0,
        "total_tracked_applications": db.scalar(select(func.count(JobApplication.id))) or 0,
    }
