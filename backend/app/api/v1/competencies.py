"""Engine 2 REST router: skills taxonomy, NLP extraction, dual-track skills & gap reports."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.competency import SkillGapReport
from app.models.user import User
from app.services.competency_service import (
    extract_skills,
    generate_skill_gap_report,
    get_competency_heatmap,
    get_student_skills_view,
    list_skills,
    record_project_evidence,
    upsert_reported_skills,
)

router = APIRouter()


class ExtractSkillsRequest(BaseModel):
    text: str = Field(min_length=5, max_length=25000)
    save_as_project_evidence: bool = False


class ReportedSkillItem(BaseModel):
    skill_id: UUID
    reported_proficiency: float = Field(ge=0.0, le=5.0)


class UpsertSkillsRequest(BaseModel):
    items: list[ReportedSkillItem] = Field(min_length=1)


class GapAnalysisRequest(BaseModel):
    career_role_id: UUID


@router.get("/skills")
def get_skills_taxonomy(
    category: str | None = None,
    q: str | None = None,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = list_skills(db, category=category, query=q)
    return [
        {
            "id": str(s.id),
            "name": s.name,
            "category": s.category,
            "esco_uri": s.esco_uri,
            "description": s.description,
            "aliases": s.aliases,
            "related_skill_names": s.related_skill_names,
            "prerequisite_skill": s.prerequisite.name if s.prerequisite else None,
            "proficiency_scale_max": s.proficiency_scale_max,
        }
        for s in rows
    ]


@router.post("/extract-skills")
def run_skill_extraction(
    payload: ExtractSkillsRequest,
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    matches = extract_skills(db, payload.text)
    evidenced_added = 0
    if payload.save_as_project_evidence and matches:
        evidenced_added = record_project_evidence(db, current_user, [m.skill_name for m in matches])
    return {
        "count": len(matches),
        "saved_as_evidence_count": evidenced_added,
        "skills": [
            {
                "skill_name": m.skill_name,
                "category": m.category,
                "matched_span": m.matched_span,
                "confidence": m.confidence,
                "requirement_type": m.requirement_type,
            }
            for m in matches
        ],
    }


@router.get("/my-skills")
def get_my_skills(
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    return get_student_skills_view(db, current_user)


@router.put("/my-skills")
def update_my_skills(
    payload: UpsertSkillsRequest,
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    return upsert_reported_skills(
        db,
        current_user,
        [item.model_dump() for item in payload.items],
    )


@router.post("/gap-analysis")
def create_gap_report(
    payload: GapAnalysisRequest,
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    try:
        report = generate_skill_gap_report(db, current_user, payload.career_role_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "id": str(report.id),
        "career_role_id": str(report.career_role_id),
        "readiness_pct": float(report.readiness_pct),
        "summary": report.summary_stats,
        "gap_items": report.gap_items_json,
        "created_at": report.created_at.isoformat(),
    }


@router.get("/gap-reports/latest")
def get_latest_gap_report(
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    report = db.scalar(
        select(SkillGapReport)
        .where(SkillGapReport.user_id == current_user.id)
        .order_by(desc(SkillGapReport.created_at))
        .limit(1)
    )
    if report is None:
        return None
    return {
        "id": str(report.id),
        "career_role_id": str(report.career_role_id),
        "readiness_pct": float(report.readiness_pct),
        "summary": report.summary_stats,
        "gap_items": report.gap_items_json,
        "created_at": report.created_at.isoformat(),
    }


@router.get("/heatmap")
def get_role_readiness_heatmap(
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    return get_competency_heatmap(db, current_user, limit_roles=10)
