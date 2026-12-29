"""Engine 4 Service: JD parsing, hybrid semantic+explicit matching, and application tracking.

Hybrid Ranking Formula (configurable weights summing to 1.0):
    M(s, j) = 0.55 * ReqSkillCov(s, j) + 0.15 * PrefSkillCov(s, j) + 0.30 * SemSim(e_s, e_j)
Explicit eligibility check (degree / GPA / experience) is always surfaced clearly.
"""

from __future__ import annotations

import logging
from datetime import date
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.ai.embeddings import cosine_similarity, embed_query
from app.ai.nlp_extractor import extract_jd_metadata, extract_skills_from_text
from app.models.competency import Skill
from app.models.industry import JobApplication, JobDescription, JobSkill, SavedOpportunity
from app.models.user import User
from app.services.auth_service import get_or_create_student_profile
from app.services.competency_service import (
    compute_effective_proficiency,
    get_student_skills_map,
    load_taxonomy_dicts,
)

logger = logging.getLogger(__name__)


def create_job_with_parsing(db: Session, payload: dict) -> JobDescription:
    """Create a JD and automatically extract required/preferred skills into `job_skills`."""
    taxonomy = load_taxonomy_dicts(db)
    matches = extract_skills_from_text(payload["raw_description"], taxonomy)
    meta = extract_jd_metadata(payload["raw_description"], matches)

    job = JobDescription(
        company_name=payload["company_name"],
        job_title=payload["job_title"],
        raw_description=payload["raw_description"],
        opportunity_type=payload["opportunity_type"],
        location=payload.get("location", "India"),
        min_education=payload.get("min_education", "B.Tech / B.E."),
        min_gpa=payload.get("min_gpa"),
        min_experience_yrs=payload.get("min_experience_yrs", 0.0),
        application_deadline=payload.get("application_deadline"),
        source_url=payload.get("source_url"),
        parsed_meta_json=meta,
        is_active=True,
    )
    db.add(job)
    db.flush()

    skills_by_name = {s.name: s for s in db.scalars(select(Skill)).all()}
    for m in matches:
        sk = skills_by_name.get(m.skill_name)
        if not sk:
            continue
        db.add(
            JobSkill(
                job_id=job.id,
                skill_id=sk.id,
                requirement_type=m.requirement_type,
                target_proficiency=3.5 if m.requirement_type == "required" else 2.5,
                extraction_confidence=m.confidence,
                matched_span=m.matched_span,
            )
        )

    db.commit()
    db.refresh(job)
    return job


def _build_student_semantic_text(profile, ss_map: dict) -> str:
    skill_parts = []
    for ss in ss_map.values():
        eff, _ = compute_effective_proficiency(ss)
        if eff >= 1.5:
            skill_parts.append(f"{ss.skill.name} (level {eff:.1f})")
    langs = ", ".join(profile.programming_languages or [])
    goal = profile.career_goal or ""
    bio = profile.bio or ""
    return (
        f"Target role: {goal}. Programming languages: {langs}. "
        f"Skills: {', '.join(skill_parts)}. Profile: {bio}."
    ).strip()


def _check_eligibility(profile, job: JobDescription) -> tuple[str, list[str]]:
    notes: list[str] = []
    status_flag = "eligible"
    best_gpa_norm = None
    if profile.education_records:
        ratios = [
            (float(ed.gpa_value) / float(ed.gpa_scale)) * 10.0
            for ed in profile.education_records
            if float(ed.gpa_scale) > 0
        ]
        if ratios:
            best_gpa_norm = max(ratios)

    if job.min_gpa is not None and best_gpa_norm is not None:
        if best_gpa_norm < float(job.min_gpa):
            status_flag = "stretch"
            notes.append(f"GPA {best_gpa_norm:.2f} below listed {float(job.min_gpa):.2f} cutoff.")
    if float(job.min_experience_yrs) >= 1.0:
        status_flag = "stretch" if status_flag == "eligible" else status_flag
        notes.append(f"Lists {float(job.min_experience_yrs):.0f}+ yr experience preference.")
    return status_flag, notes


def _get_or_compute_job_embedding(db: Session, job: JobDescription) -> list[float] | None:
    if job.embedding_json:
        return job.embedding_json
    try:
        vec = embed_query(f"{job.job_title} at {job.company_name}. {job.raw_description}").tolist()
        job.embedding_json = vec
        db.commit()
        return vec
    except Exception as exc:
        logger.warning("Embedding unavailable for job %s: %s", job.id, exc)
        return None


def match_opportunities(
    db: Session,
    user: User,
    w_req: float = 0.55,
    w_pref: float = 0.15,
    w_sem: float = 0.30,
    opportunity_type: str | None = None,
    location_filter: str | None = None,
) -> dict:
    """Rank active JDs with configurable hybrid scoring and full explainability."""
    total_w = (w_req + w_pref + w_sem) or 1.0
    w_req, w_pref, w_sem = w_req / total_w, w_pref / total_w, w_sem / total_w

    profile = get_or_create_student_profile(db, user)
    ss_map = get_student_skills_map(db, user)
    saved_ids = set(
        db.scalars(select(SavedOpportunity.job_id).where(SavedOpportunity.user_id == user.id)).all()
    )

    stmt = (
        select(JobDescription)
        .options(joinedload(JobDescription.skills).joinedload(JobSkill.skill))
        .where(JobDescription.is_active.is_(True))
    )
    if opportunity_type:
        stmt = stmt.where(JobDescription.opportunity_type == opportunity_type)
    if location_filter:
        stmt = stmt.where(JobDescription.location.ilike(f"%{location_filter.strip()}%"))
    jobs = list(db.scalars(stmt).unique().all())

    student_text = _build_student_semantic_text(profile, ss_map)
    student_vec = None
    semantic_enabled = False
    try:
        student_vec = embed_query(student_text)
        semantic_enabled = True
    except Exception as exc:
        logger.warning("Semantic model unavailable, falling back to explicit coverage: %s", exc)

    results = []
    for job in jobs:
        req_skills = [js for js in job.skills if js.requirement_type == "required"]
        pref_skills = [js for js in job.skills if js.requirement_type == "preferred"]

        matched: list[str] = []
        missing: list[str] = []
        req_scores = []
        for js in req_skills:
            eff, _ = compute_effective_proficiency(ss_map.get(js.skill_id))
            cov = min(eff / float(js.target_proficiency), 1.0)
            req_scores.append(cov)
            if cov >= 0.6:
                matched.append(js.skill.name)
            else:
                missing.append(js.skill.name)
        req_cov = (sum(req_scores) / len(req_scores)) if req_scores else 0.0

        pref_scores = []
        for js in pref_skills:
            eff, _ = compute_effective_proficiency(ss_map.get(js.skill_id))
            cov = min(eff / float(js.target_proficiency), 1.0)
            pref_scores.append(cov)
            if cov >= 0.6:
                matched.append(f"{js.skill.name} (preferred)")
        pref_cov = (sum(pref_scores) / len(pref_scores)) if pref_scores else 0.0

        if semantic_enabled and student_vec is not None:
            j_vec = _get_or_compute_job_embedding(db, job)
            sem_sim = cosine_similarity(student_vec, j_vec) if j_vec else 0.0
            overall = (w_req * req_cov + w_pref * pref_cov + w_sem * sem_sim) * 100.0
        else:
            sem_sim = 0.0
            overall = ((w_req * req_cov + w_pref * pref_cov) / (w_req + w_pref)) * 100.0

        # Small transparent bonus if preferred location matches.
        pref_locs = [loc.lower() for loc in (profile.preferred_locations or [])]
        loc_bonus = (
            3.0 if (job.location.lower() in pref_locs or job.location.lower() == "remote") else 0.0
        )
        overall = round(min(100.0, overall + loc_bonus), 1)

        elig_status, elig_notes = _check_eligibility(profile, job)
        recs = [f"Bridge missing skill: {s}" for s in missing[:3]]
        if not recs:
            recs.append("Strong required skill match — tailor your resume highlights and apply.")

        results.append(
            {
                "job_id": str(job.id),
                "company_name": job.company_name,
                "job_title": job.job_title,
                "opportunity_type": job.opportunity_type,
                "location": job.location,
                "application_deadline": job.application_deadline.isoformat()
                if job.application_deadline
                else None,
                "is_saved": job.id in saved_ids,
                "match_score": overall,
                "score_breakdown": {
                    "required_coverage_pct": round(req_cov * 100.0, 1),
                    "preferred_coverage_pct": round(pref_cov * 100.0, 1),
                    "semantic_similarity_pct": round(sem_sim * 100.0, 1),
                    "location_bonus_pct": loc_bonus,
                    "semantic_enabled": semantic_enabled,
                },
                "matching_skills": sorted(set(matched)),
                "missing_skills": sorted(set(missing)),
                "eligibility_status": elig_status,
                "eligibility_notes": elig_notes,
                "recommended_improvements": recs,
            }
        )

    results.sort(key=lambda r: r["match_score"], reverse=True)
    return {
        "weights": {
            "required": round(w_req, 2),
            "preferred": round(w_pref, 2),
            "semantic": round(w_sem, 2),
        },
        "semantic_enabled": semantic_enabled,
        "total_opportunities": len(results),
        "matches": results,
    }


def toggle_save_opportunity(db: Session, user: User, job_id: UUID) -> bool:
    existing = db.scalar(
        select(SavedOpportunity).where(
            SavedOpportunity.user_id == user.id,
            SavedOpportunity.job_id == job_id,
        )
    )
    if existing:
        db.delete(existing)
        db.commit()
        return False
    if db.get(JobDescription, job_id) is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    db.add(SavedOpportunity(user_id=user.id, job_id=job_id))
    db.commit()
    return True


def upsert_application(
    db: Session,
    user: User,
    job_id: UUID,
    status_val: str = "applied",
    notes: str = "",
    applied_date: date | None = None,
    interview_date: date | None = None,
) -> JobApplication:
    if db.get(JobDescription, job_id) is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    app_row = db.scalar(
        select(JobApplication).where(
            JobApplication.user_id == user.id,
            JobApplication.job_id == job_id,
        )
    )
    if app_row is None:
        app_row = JobApplication(
            user_id=user.id,
            job_id=job_id,
            status=status_val,
            notes=notes,
            applied_date=applied_date or (date.today() if status_val == "applied" else None),
            interview_date=interview_date,
        )
        db.add(app_row)
    else:
        app_row.status = status_val
        app_row.notes = notes
        if applied_date is not None:
            app_row.applied_date = applied_date
        if interview_date is not None:
            app_row.interview_date = interview_date
    db.commit()
    db.refresh(app_row)
    return app_row
