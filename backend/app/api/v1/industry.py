"""Engine 4 REST router: job descriptions, hybrid matching, bookmarks, and application tracker."""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.industry import JobApplication, JobDescription, JobSkill, SavedOpportunity
from app.models.user import User
from app.services.industry_service import (
    create_job_with_parsing,
    match_opportunities,
    toggle_save_opportunity,
    upsert_application,
)

router = APIRouter()


class JobCreateRequest(BaseModel):
    company_name: str = Field(min_length=2, max_length=160)
    job_title: str = Field(min_length=2, max_length=160)
    raw_description: str = Field(min_length=20, max_length=20000)
    opportunity_type: str = Field(pattern="^(internship|full_time|part_time|research)$")
    location: str = Field(default="India", max_length=120)
    min_education: str = Field(default="B.Tech / B.E.", max_length=120)
    min_gpa: float | None = Field(default=None, ge=0.0, le=10.0)
    min_experience_yrs: float = Field(default=0.0, ge=0.0, le=20.0)
    application_deadline: date | None = None
    source_url: str | None = None


class MatchRequest(BaseModel):
    w_req: float = Field(default=0.55, ge=0.0, le=1.0)
    w_pref: float = Field(default=0.15, ge=0.0, le=1.0)
    w_sem: float = Field(default=0.30, ge=0.0, le=1.0)
    opportunity_type: str | None = None
    location_filter: str | None = None


class ApplicationUpsertRequest(BaseModel):
    job_id: UUID
    status: str = Field(
        default="applied",
        pattern="^(saved|applied|assessment|interview|offer|rejected|withdrawn)$",
    )
    notes: str = Field(default="", max_length=2000)
    applied_date: date | None = None
    interview_date: date | None = None


class ApplicationPatchRequest(BaseModel):
    status: str | None = Field(
        default=None,
        pattern="^(saved|applied|assessment|interview|offer|rejected|withdrawn)$",
    )
    notes: str | None = Field(default=None, max_length=2000)
    interview_date: date | None = None


@router.get("/jobs")
def list_jobs(
    opportunity_type: str | None = None,
    location: str | None = None,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(JobDescription)
        .options(joinedload(JobDescription.skills).joinedload(JobSkill.skill))
        .where(JobDescription.is_active.is_(True))
        .order_by(desc(JobDescription.created_at))
    )
    if opportunity_type:
        stmt = stmt.where(JobDescription.opportunity_type == opportunity_type)
    if location:
        stmt = stmt.where(JobDescription.location.ilike(f"%{location.strip()}%"))
    jobs = db.scalars(stmt).unique().all()
    return [
        {
            "id": str(j.id),
            "company_name": j.company_name,
            "job_title": j.job_title,
            "opportunity_type": j.opportunity_type,
            "location": j.location,
            "min_education": j.min_education,
            "min_gpa": float(j.min_gpa) if j.min_gpa is not None else None,
            "min_experience_yrs": float(j.min_experience_yrs),
            "application_deadline": j.application_deadline.isoformat()
            if j.application_deadline
            else None,
            "required_skills": [s.skill.name for s in j.skills if s.requirement_type == "required"],
            "preferred_skills": [
                s.skill.name for s in j.skills if s.requirement_type == "preferred"
            ],
        }
        for j in jobs
    ]


@router.get("/jobs/{job_id}")
def get_job_detail(
    job_id: UUID,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = (
        db.scalars(
            select(JobDescription)
            .options(joinedload(JobDescription.skills).joinedload(JobSkill.skill))
            .where(JobDescription.id == job_id)
        )
        .unique()
        .first()
    )
    if job is None:
        raise HTTPException(status_code=404, detail="Job description not found.")
    return {
        "id": str(job.id),
        "company_name": job.company_name,
        "job_title": job.job_title,
        "raw_description": job.raw_description,
        "opportunity_type": job.opportunity_type,
        "location": job.location,
        "min_education": job.min_education,
        "min_gpa": float(job.min_gpa) if job.min_gpa is not None else None,
        "min_experience_yrs": float(job.min_experience_yrs),
        "application_deadline": job.application_deadline.isoformat()
        if job.application_deadline
        else None,
        "source_url": job.source_url,
        "parsed_meta": job.parsed_meta_json,
        "skills": [
            {
                "skill_id": str(s.skill_id),
                "skill_name": s.skill.name,
                "requirement_type": s.requirement_type,
                "target_proficiency": float(s.target_proficiency),
                "matched_span": s.matched_span,
                "confidence": float(s.extraction_confidence),
            }
            for s in job.skills
        ],
    }


@router.post("/jobs", status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobCreateRequest,
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    job = create_job_with_parsing(db, payload.model_dump())
    return {"id": str(job.id), "job_title": job.job_title, "parsed_meta": job.parsed_meta_json}


@router.post("/match")
def run_opportunity_matching(
    payload: MatchRequest,
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    return match_opportunities(
        db=db,
        user=current_user,
        w_req=payload.w_req,
        w_pref=payload.w_pref,
        w_sem=payload.w_sem,
        opportunity_type=payload.opportunity_type,
        location_filter=payload.location_filter,
    )


@router.post("/jobs/{job_id}/save")
def save_or_unsave_job(
    job_id: UUID,
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    saved = toggle_save_opportunity(db, current_user, job_id)
    return {"job_id": str(job_id), "is_saved": saved}


@router.get("/saved")
def list_saved_opportunities(
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(SavedOpportunity)
        .options(joinedload(SavedOpportunity.job))
        .where(SavedOpportunity.user_id == current_user.id)
    ).all()
    return [
        {
            "job_id": str(r.job_id),
            "company_name": r.job.company_name,
            "job_title": r.job.job_title,
            "location": r.job.location,
            "opportunity_type": r.job.opportunity_type,
        }
        for r in rows
    ]


@router.get("/applications")
def list_applications(
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(JobApplication)
        .options(joinedload(JobApplication.job))
        .where(JobApplication.user_id == current_user.id)
        .order_by(desc(JobApplication.updated_at))
    ).all()
    return [
        {
            "id": str(a.id),
            "job_id": str(a.job_id),
            "company_name": a.job.company_name,
            "job_title": a.job.job_title,
            "status": a.status,
            "applied_date": a.applied_date.isoformat() if a.applied_date else None,
            "interview_date": a.interview_date.isoformat() if a.interview_date else None,
            "notes": a.notes,
        }
        for a in rows
    ]


@router.post("/applications", status_code=status.HTTP_201_CREATED)
def track_application(
    payload: ApplicationUpsertRequest,
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    row = upsert_application(
        db=db,
        user=current_user,
        job_id=payload.job_id,
        status_val=payload.status,
        notes=payload.notes,
        applied_date=payload.applied_date,
        interview_date=payload.interview_date,
    )
    return {
        "id": str(row.id),
        "job_id": str(row.job_id),
        "status": row.status,
        "notes": row.notes,
        "applied_date": row.applied_date.isoformat() if row.applied_date else None,
    }


@router.patch("/applications/{app_id}")
def update_application(
    app_id: UUID,
    payload: ApplicationPatchRequest,
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    row = db.scalar(
        select(JobApplication).where(
            JobApplication.id == app_id, JobApplication.user_id == current_user.id
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Application entry not found.")
    if payload.status is not None:
        row.status = payload.status
    if payload.notes is not None:
        row.notes = payload.notes
    if payload.interview_date is not None:
        row.interview_date = payload.interview_date
    db.commit()
    db.refresh(row)
    return {"id": str(row.id), "status": row.status, "notes": row.notes}
