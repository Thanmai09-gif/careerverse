"""Engine 2 Service: Competency taxonomy, NLP extraction, dual-track scoring & skill gap analysis.

Mathematical formulas implemented deterministically:
1. Effective Proficiency (prevents self-report inflation):
   - If verified/evidenced `assessed_proficiency` exists -> use `assessed_proficiency`.
   - Else -> cap preview at `min(reported_proficiency, 2.0)` labeled `Unverified Estimate`.
2. Skill Gap (clamped at 0 for missing skills):
   - Gap_j = max(0, Required_j - Effective_j)
3. Priority Ranking:
   - Priority_j = Gap_j * (0.6 * Importance_j + 0.4 * Demand_j) * PrereqFactor_j
   where PrereqFactor_j = 1.0 if prerequisite met (or none), else 0.6.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.ai.nlp_extractor import ExtractedSkillMatch, extract_skills_from_text
from app.models.career import CareerCompetency, CareerRole
from app.models.competency import LearningResource, Skill, SkillGapReport, StudentSkill
from app.models.industry import JobDescription, JobSkill
from app.models.user import User
from app.services.auth_service import get_or_create_student_profile


def load_taxonomy_dicts(db: Session) -> list[dict]:
    """Load canonical taxonomy definitions for spaCy EntityRuler extraction."""
    skills = db.scalars(select(Skill).order_by(Skill.name)).all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "category": s.category,
            "aliases": s.aliases or [],
        }
        for s in skills
    ]


def extract_skills(db: Session, text: str) -> list[ExtractedSkillMatch]:
    taxonomy = load_taxonomy_dicts(db)
    return extract_skills_from_text(text, taxonomy)


def list_skills(db: Session, category: str | None = None, query: str | None = None) -> list[Skill]:
    stmt = (
        select(Skill).options(joinedload(Skill.prerequisite)).order_by(Skill.category, Skill.name)
    )
    if category:
        stmt = stmt.where(Skill.category == category)
    if query:
        q = f"%{query.strip()}%"
        stmt = stmt.where(Skill.name.ilike(q) | Skill.description.ilike(q))
    return list(db.scalars(stmt).all())


def compute_effective_proficiency(ss: StudentSkill | None) -> tuple[float, bool]:
    """Return `(effective_proficiency, is_verified)` without inflating self-reports."""
    if ss is None:
        return 0.0, False
    if ss.assessed_proficiency is not None and ss.verification_status in {"evidenced", "verified"}:
        return float(ss.assessed_proficiency), ss.verification_status == "verified"
    if ss.reported_proficiency is not None:
        return min(float(ss.reported_proficiency), 2.0), False
    return 0.0, False


def get_student_skills_map(db: Session, user: User) -> dict[UUID, StudentSkill]:
    profile = get_or_create_student_profile(db, user)
    rows = db.scalars(
        select(StudentSkill)
        .options(joinedload(StudentSkill.skill))
        .where(StudentSkill.student_profile_id == profile.id)
    ).all()
    return {row.skill_id: row for row in rows}


def get_student_skills_view(db: Session, user: User) -> list[dict]:
    ss_map = get_student_skills_map(db, user)
    result = []
    for ss in sorted(ss_map.values(), key=lambda x: x.skill.name):
        eff, is_ver = compute_effective_proficiency(ss)
        result.append(
            {
                "skill_id": ss.skill_id,
                "skill_name": ss.skill.name,
                "category": ss.skill.category,
                "reported_proficiency": float(ss.reported_proficiency)
                if ss.reported_proficiency is not None
                else None,
                "assessed_proficiency": float(ss.assessed_proficiency)
                if ss.assessed_proficiency is not None
                else None,
                "effective_proficiency": round(eff, 2),
                "confidence_score": float(ss.confidence_score),
                "verification_status": ss.verification_status,
                "is_verified": is_ver,
                "evidence_source": ss.evidence_source,
                "last_assessed_at": ss.last_assessed_at,
            }
        )
    return result


def upsert_reported_skills(db: Session, user: User, items: list[dict]) -> list[dict]:
    """Save self-reported proficiency (1–5). Never marks a skill as verified."""
    profile = get_or_create_student_profile(db, user)
    for item in items:
        skill_id = item["skill_id"]
        level = float(item["reported_proficiency"])
        existing = db.scalar(
            select(StudentSkill).where(
                StudentSkill.student_profile_id == profile.id,
                StudentSkill.skill_id == skill_id,
            )
        )
        if existing is None:
            existing = StudentSkill(
                student_profile_id=profile.id,
                skill_id=skill_id,
                reported_proficiency=level,
                assessed_proficiency=None,
                confidence_score=0.25,
                verification_status="unverified",
                evidence_source="self_report",
            )
            db.add(existing)
        else:
            existing.reported_proficiency = level
            # Do NOT downgrade an already verified skill or upgrade an unverified one.
            if existing.verification_status == "unverified":
                existing.evidence_source = "self_report"
    db.commit()
    return get_student_skills_view(db, user)


def record_project_evidence(db: Session, user: User, extracted_names: list[str]) -> int:
    """Attach weak project-mention evidence (`evidenced` at <=2.5) from NLP extraction."""
    profile = get_or_create_student_profile(db, user)
    if not extracted_names:
        return 0
    skills = db.scalars(select(Skill).where(Skill.name.in_(extracted_names))).all()
    count = 0
    for sk in skills:
        ss = db.scalar(
            select(StudentSkill).where(
                StudentSkill.student_profile_id == profile.id,
                StudentSkill.skill_id == sk.id,
            )
        )
        if ss is None:
            ss = StudentSkill(
                student_profile_id=profile.id,
                skill_id=sk.id,
                reported_proficiency=2.5,
                assessed_proficiency=2.2,
                confidence_score=0.45,
                verification_status="evidenced",
                evidence_source="project_nlp",
                evidence_details={"project_mentions": 1},
            )
            db.add(ss)
            count += 1
        elif ss.verification_status == "unverified":
            ss.assessed_proficiency = 2.2
            ss.confidence_score = 0.45
            ss.verification_status = "evidenced"
            ss.evidence_source = "project_nlp"
            count += 1
    db.commit()
    return count


def apply_adaptive_skill_update(
    db: Session,
    user: User,
    skill_id: UUID,
    accuracy_ratio: float,
    difficulty: str = "medium",
    source: str = "adaptive_quiz",
    eta: float = 0.35,
) -> dict:
    """Documented adaptive competency update rule used by Engine 3 & Technical Assessments.

    Formula:
        difficulty_factor d in {easy: 0.85, medium: 1.0, hard: 1.15}
        target_level = clamp(1 + 4 * min(1.0, accuracy * d), 1.0, 5.0)
        new_assessed = clamp((1 - eta) * old_level + eta * target_level, 1.0, 5.0)
    """
    profile = get_or_create_student_profile(db, user)
    diff_factor = {"easy": 0.85, "medium": 1.0, "hard": 1.15}.get(difficulty.lower(), 1.0)
    target_level = max(1.0, min(5.0, 1.0 + 4.0 * min(1.0, accuracy_ratio * diff_factor)))

    ss = db.scalar(
        select(StudentSkill).where(
            StudentSkill.student_profile_id == profile.id,
            StudentSkill.skill_id == skill_id,
        )
    )
    skill = db.get(Skill, skill_id)
    skill_name = skill.name if skill else str(skill_id)

    if ss is None:
        old_level = 1.0
        new_level = round(max(1.0, min(5.0, (1.0 - eta) * old_level + eta * target_level)), 2)
        ss = StudentSkill(
            student_profile_id=profile.id,
            skill_id=skill_id,
            reported_proficiency=None,
            assessed_proficiency=new_level,
            confidence_score=0.65,
            verification_status="verified",
            evidence_source=source,
            evidence_details={
                "last_accuracy": round(accuracy_ratio * 100, 1),
                "difficulty": difficulty,
            },
            last_assessed_at=datetime.now(UTC),
        )
        db.add(ss)
    else:
        old_level = (
            float(ss.assessed_proficiency)
            if ss.assessed_proficiency is not None
            else min(float(ss.reported_proficiency or 1.0), 2.5)
        )
        new_level = round(max(1.0, min(5.0, (1.0 - eta) * old_level + eta * target_level)), 2)
        ss.assessed_proficiency = new_level
        ss.confidence_score = min(0.95, round(max(float(ss.confidence_score), 0.65) + 0.05, 2))
        ss.verification_status = "verified"
        ss.evidence_source = source
        ss.evidence_details = {
            **(ss.evidence_details or {}),
            "last_accuracy": round(accuracy_ratio * 100, 1),
            "difficulty": difficulty,
            "previous_assessed": round(old_level, 2),
        }
        ss.last_assessed_at = datetime.now(UTC)

    db.commit()
    return {
        "skill_id": str(skill_id),
        "skill_name": skill_name,
        "previous_proficiency": round(old_level, 2),
        "new_proficiency": new_level,
        "target_level": round(target_level, 2),
        "learning_rate_eta": eta,
        "verification_status": "verified",
    }


def _compute_jd_demand_map(db: Session) -> dict[UUID, float]:
    """Compute normalized [0, 1] industry demand weight per skill from active JDs."""
    total_jobs = (
        db.scalar(select(func.count(JobDescription.id)).where(JobDescription.is_active.is_(True)))
        or 0
    )
    if total_jobs == 0:
        return {}

    rows = db.execute(
        select(JobSkill.skill_id, func.count(JobSkill.job_id))
        .join(JobDescription, JobDescription.id == JobSkill.job_id)
        .where(JobDescription.is_active.is_(True))
        .group_by(JobSkill.skill_id)
    ).all()
    max_count = max((cnt for _, cnt in rows), default=1)
    return {skill_id: round(cnt / max_count, 3) for skill_id, cnt in rows}


def generate_skill_gap_report(db: Session, user: User, career_role_id: UUID) -> SkillGapReport:
    """Compute and persist an explainable skill-gap report for the chosen target role."""
    role = (
        db.scalars(
            select(CareerRole)
            .options(
                joinedload(CareerRole.competencies)
                .joinedload(CareerCompetency.skill)
                .joinedload(Skill.prerequisite)
            )
            .where(CareerRole.id == career_role_id)
        )
        .unique()
        .first()
    )
    if role is None:
        raise ValueError("Career role not found.")

    ss_map = get_student_skills_map(db, user)
    demand_map = _compute_jd_demand_map(db)

    gap_items = []
    weighted_achieved = 0.0
    weighted_total = 0.0
    verified_count = 0
    missing_count = 0

    for comp in role.competencies:
        sk = comp.skill
        ss = ss_map.get(sk.id)
        eff, is_ver = compute_effective_proficiency(ss)
        reported = (
            float(ss.reported_proficiency) if ss and ss.reported_proficiency is not None else 0.0
        )
        assessed = (
            float(ss.assessed_proficiency) if ss and ss.assessed_proficiency is not None else None
        )
        req = float(comp.required_proficiency)
        imp = float(comp.importance_weight)
        demand = demand_map.get(sk.id, 0.3)

        gap = max(0.0, req - eff)
        if gap > 0.01:
            missing_count += 1
        if is_ver:
            verified_count += 1

        prereq_met = True
        prereq_name = None
        if sk.prerequisite is not None:
            prereq_name = sk.prerequisite.name
            prereq_eff, _ = compute_effective_proficiency(ss_map.get(sk.prerequisite_skill_id))
            prereq_met = prereq_eff >= 2.0

        prereq_factor = 1.0 if prereq_met else 0.6
        priority_score = round(gap * (0.6 * imp + 0.4 * (1.0 + demand)) * prereq_factor, 3)

        weighted_achieved += min(eff, req) * imp
        weighted_total += req * imp

        resource = db.scalar(
            select(LearningResource).where(LearningResource.skill_id == sk.id).limit(1)
        )

        gap_items.append(
            {
                "skill_id": str(sk.id),
                "skill_name": sk.name,
                "category": sk.category,
                "is_core": comp.is_core,
                "required_proficiency": round(req, 2),
                "reported_proficiency": round(reported, 2),
                "assessed_proficiency": round(assessed, 2) if assessed is not None else None,
                "effective_proficiency": round(eff, 2),
                "verification_status": ss.verification_status if ss else "missing",
                "gap": round(gap, 2),
                "importance_weight": round(imp, 2),
                "industry_demand_norm": round(demand, 2),
                "prerequisite_skill": prereq_name,
                "prerequisite_met": prereq_met,
                "priority_score": priority_score,
                "recommended_intervention": resource.title if resource else f"Study {sk.name}",
            }
        )

    gap_items.sort(key=lambda item: item["priority_score"], reverse=True)
    readiness_pct = (
        round((weighted_achieved / weighted_total) * 100.0, 1) if weighted_total else 0.0
    )

    summary = {
        "career_role_title": role.title,
        "total_required_skills": len(gap_items),
        "missing_skills_count": missing_count,
        "verified_skills_count": verified_count,
        "readiness_pct": readiness_pct,
        "priority_formula": "gap * (0.6 * importance + 0.4 * (1 + demand)) * prereq_factor",
    }

    report = SkillGapReport(
        user_id=user.id,
        career_role_id=role.id,
        readiness_pct=readiness_pct,
        gap_items_json=gap_items,
        summary_stats=summary,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def get_competency_heatmap(db: Session, user: User, limit_roles: int = 8) -> list[dict]:
    """Compare student's readiness across multiple career roles for heatmap display."""
    roles = (
        db.scalars(
            select(CareerRole)
            .options(joinedload(CareerRole.competencies).joinedload(CareerCompetency.skill))
            .order_by(CareerRole.title)
            .limit(limit_roles)
        )
        .unique()
        .all()
    )
    ss_map = get_student_skills_map(db, user)
    rows = []
    for role in roles:
        total_w = 0.0
        ach_w = 0.0
        cat_scores: dict[str, list[float]] = {}
        for comp in role.competencies:
            eff, _ = compute_effective_proficiency(ss_map.get(comp.skill_id))
            req = float(comp.required_proficiency)
            w = float(comp.importance_weight)
            ratio = min(eff / req, 1.0) if req > 0 else 0.0
            total_w += w
            ach_w += ratio * w
            cat_scores.setdefault(comp.skill.category, []).append(round(ratio * 100, 1))
        rows.append(
            {
                "role_id": str(role.id),
                "role_title": role.title,
                "domain": role.domain_category,
                "readiness_pct": round((ach_w / total_w) * 100, 1) if total_w else 0.0,
                "category_readiness": {
                    cat: round(sum(vals) / len(vals), 1) for cat, vals in cat_scores.items()
                },
            }
        )
    return sorted(rows, key=lambda r: r["readiness_pct"], reverse=True)
