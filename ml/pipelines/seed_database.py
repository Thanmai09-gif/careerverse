"""Idempotent PostgreSQL seeding script for all CareerVerse reference data.

Seeds:
- ESCO/O*NET-aligned skills taxonomy + prerequisite links
- Curated learning resources per skill
- 15 target career roles + career_competencies + roadmaps
- 40 original aptitude MCQs (5 dimensions)
- 5 domain technical assessments
- 20 curated fresher/internship JDs parsed via Engine 2 NLP extractor
- Default admin coordinator account (if ADMIN_EMAIL / ADMIN_PASSWORD or dev default)
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
DATA_PROCESSED = REPO_ROOT / "data" / "processed"
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402

from app.ai.nlp_extractor import extract_jd_metadata, extract_skills_from_text  # noqa: E402
from app.core.database import SessionLocal  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models.career import (  # noqa: E402
    AptitudeQuestion,
    Assessment,
    CareerCompetency,
    CareerRole,
)
from app.models.competency import LearningResource, Skill  # noqa: E402
from app.models.industry import JobDescription, JobSkill  # noqa: E402
from app.models.user import User  # noqa: E402


def seed_all() -> None:
    skills_data = json.loads((DATA_PROCESSED / "skills_taxonomy.json").read_text(encoding="utf-8"))
    roles_data = json.loads((DATA_PROCESSED / "career_roles.json").read_text(encoding="utf-8"))
    apt_data = json.loads((DATA_PROCESSED / "aptitude_questions.json").read_text(encoding="utf-8"))
    assess_data = json.loads((DATA_PROCESSED / "technical_assessments.json").read_text(encoding="utf-8"))
    jd_data = json.loads((DATA_PROCESSED / "job_descriptions.json").read_text(encoding="utf-8"))

    with SessionLocal() as db:
        # 1. Seed skills (two-pass for prerequisite self-references).
        skill_map: dict[str, Skill] = {}
        for item in skills_data:
            existing = db.scalar(select(Skill).where(Skill.name == item["name"]))
            if existing is None:
                existing = Skill(
                    name=item["name"],
                    category=item["category"],
                    esco_uri=item.get("esco_uri"),
                    description=item.get("description", ""),
                    aliases=item.get("aliases", []),
                    related_skill_names=item.get("related", []),
                    proficiency_scale_max=5,
                )
                db.add(existing)
                db.flush()
            skill_map[existing.name] = existing

        for item in skills_data:
            prereq_name = item.get("prerequisite")
            if prereq_name and prereq_name in skill_map:
                skill = skill_map[item["name"]]
                if skill.prerequisite_skill_id is None:
                    skill.prerequisite_skill_id = skill_map[prereq_name].id

        # 2. Seed one structured learning resource per skill if none exists.
        for name, skill in skill_map.items():
            has_res = db.scalar(
                select(LearningResource).where(LearningResource.skill_id == skill.id)
            )
            if has_res is None:
                db.add(
                    LearningResource(
                        skill_id=skill.id,
                        title=f"{name} — Structured Mastery Guide & Practice",
                        resource_type="guide",
                        difficulty="beginner",
                        url=None,
                        summary=(
                            f"Review core {name} concepts ({skill.category}), upload lecture notes "
                            "to Learning Studio, and verify mastery via an adaptive quiz."
                        ),
                    )
                )

        # 3. Seed 15 career roles & competency requirements.
        for role_item in roles_data:
            role = db.scalar(select(CareerRole).where(CareerRole.title == role_item["title"]))
            if role is None:
                role = CareerRole(
                    title=role_item["title"],
                    onet_soc_code=role_item.get("onet_soc_code"),
                    domain_category=role_item["domain_category"],
                    description=role_item["description"],
                    riasec_profile=role_item["riasec_profile"],
                    aptitude_weights=role_item["aptitude_weights"],
                    roadmap_stages=role_item["roadmap_stages"],
                    experience_band=role_item.get("experience_band", "Entry / Fresher"),
                )
                db.add(role)
                db.flush()

            for comp in role_item["competencies"]:
                sk = skill_map.get(comp["skill"])
                if not sk:
                    continue
                exists = db.scalar(
                    select(CareerCompetency).where(
                        CareerCompetency.career_role_id == role.id,
                        CareerCompetency.skill_id == sk.id,
                    )
                )
                if exists is None:
                    db.add(
                        CareerCompetency(
                            career_role_id=role.id,
                            skill_id=sk.id,
                            required_proficiency=comp["required"],
                            importance_weight=comp["weight"],
                            is_core=bool(comp.get("core", True)),
                        )
                    )

        # 4. Seed 40 aptitude questions.
        existing_q_texts = set(db.scalars(select(AptitudeQuestion.question_text)).all())
        for q in apt_data:
            if q["question_text"] not in existing_q_texts:
                db.add(
                    AptitudeQuestion(
                        dimension=q["dimension"],
                        difficulty=q["difficulty"],
                        question_text=q["question_text"],
                        options_json=q["options"],
                        correct_option_idx=q["correct_option_idx"],
                        explanation=q.get("explanation", ""),
                    )
                )

        # 5. Seed 5 technical assessments.
        for a in assess_data:
            existing = db.scalar(select(Assessment).where(Assessment.title == a["title"]))
            if existing is None:
                db.add(
                    Assessment(
                        title=a["title"],
                        skill_domain=a["skill_domain"],
                        difficulty=a["difficulty"],
                        questions_json=a["questions"],
                        is_active=True,
                    )
                )

        # 6. Seed 20 curated job descriptions & parse with Engine 2 NLP extractor.
        taxonomy_dicts = [
            {
                "name": s.name,
                "category": s.category,
                "aliases": s.aliases,
            }
            for s in skill_map.values()
        ]
        for jd in jd_data:
            existing_jd = db.scalar(
                select(JobDescription).where(
                    JobDescription.company_name == jd["company_name"],
                    JobDescription.job_title == jd["job_title"],
                )
            )
            if existing_jd is not None:
                continue
            matches = extract_skills_from_text(jd["raw_description"], taxonomy_dicts)
            meta = extract_jd_metadata(jd["raw_description"], matches)
            deadline = date.fromisoformat(jd["application_deadline"]) if jd.get("application_deadline") else None
            job = JobDescription(
                company_name=jd["company_name"],
                job_title=jd["job_title"],
                raw_description=jd["raw_description"],
                opportunity_type=jd["opportunity_type"],
                location=jd["location"],
                min_education=jd["min_education"],
                min_gpa=jd.get("min_gpa"),
                min_experience_yrs=jd.get("min_experience_yrs", 0),
                application_deadline=deadline,
                source_url=jd.get("source_url"),
                parsed_meta_json=meta,
                is_active=True,
            )
            db.add(job)
            db.flush()
            for m in matches:
                sk = skill_map.get(m.skill_name)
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

        # 7. Seed demo admin coordinator account (configurable via ADMIN_EMAIL / ADMIN_PASSWORD).
        import os

        admin_email = os.getenv("ADMIN_EMAIL", "admin@careerverse.org").strip().lower()
        admin_password = os.getenv("ADMIN_PASSWORD", "Admin@CareerVerse2026")
        if db.scalar(select(User).where(User.email == admin_email)) is None:
            db.add(
                User(
                    email=admin_email,
                    password_hash=hash_password(admin_password),
                    role="admin",
                    is_active=True,
                )
            )

        db.commit()

        print(
            f"Seeded cleanly: {len(skill_map)} skills, {len(roles_data)} career roles, "
            f"{len(apt_data)} aptitude Qs, {len(assess_data)} assessments, {len(jd_data)} JDs."
        )


if __name__ == "__main__":
    seed_all()
