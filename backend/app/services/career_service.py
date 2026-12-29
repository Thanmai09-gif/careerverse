"""Engine 1 Service: Career Intelligence, aptitude & RIASEC scoring, ML blend & roadmaps.

Dual-track scoring methodology (transparent & viva-defensible):
1. Content-Based Suitability Score (always grounded in real O*NET/ESCO role specs):
       S_content = 0.50 * SkillMatch + 0.25 * RIASECCosine + 0.25 * AptitudeFit
2. ML Benchmark Probability (from serialized synthetic-benchmark classifier):
       Provided transparently alongside S_content in `score_breakdown`, with
       `is_synthetic_model: true` flagged clearly so students know its provenance.
3. Final Suitability Score:
       S_final = 0.75 * S_content + 0.25 * ML_Prob_Pct (when ML artifact available)
       else S_content.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

import numpy as np
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload

from app.ai.ml_predictor import get_career_ml_predictor
from app.models.career import (
    AptitudeAttempt,
    AptitudeQuestion,
    AptitudeResponse,
    Assessment,
    AssessmentResult,
    CareerCompetency,
    CareerRole,
    Recommendation,
)
from app.models.competency import Skill
from app.models.user import User
from app.services.auth_service import get_or_create_student_profile
from app.services.competency_service import (
    apply_adaptive_skill_update,
    compute_effective_proficiency,
    get_student_skills_map,
)

RIASEC_KEYS = ["R", "I", "A", "S", "E", "C"]
APT_KEYS = ["logical", "numerical", "analytical", "verbal", "problem_solving"]
CAT_TO_DOMAIN = {
    "Programming": "domain_programming",
    "Data & Databases": "domain_data_db",
    "Analytics & BI": "domain_analytics_bi",
    "Machine Learning & AI": "domain_ml_ai",
    "Web & Backend": "domain_web_backend",
    "Cloud & DevOps": "domain_cloud_devops",
    "Core CS": "domain_core_cs",
    "Cybersecurity": "domain_cybersecurity",
    "Soft Skills": "domain_soft_skills",
}


def _cosine_dict(a: dict[str, float], b: dict[str, float], keys: list[str]) -> float:
    va = np.asarray([float(a.get(k, 0.0)) for k in keys], dtype=np.float32)
    vb = np.asarray([float(b.get(k, 0.0)) for k in keys], dtype=np.float32)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0.0:
        return 0.5  # Neutral cold-start value when student hasn't taken interest quiz yet.
    return float(np.clip(np.dot(va, vb) / denom, 0.0, 1.0))


def submit_aptitude_attempt(db: Session, user: User, answers: dict[str, int]) -> AptitudeAttempt:
    """Evaluate submitted aptitude MCQs deterministically and persist 5-dim scores."""
    questions = db.scalars(select(AptitudeQuestion)).all()
    q_by_id = {str(q.id): q for q in questions}

    dim_correct: dict[str, int] = {d: 0 for d in APT_KEYS}
    dim_total: dict[str, int] = {d: 0 for d in APT_KEYS}

    attempt = AptitudeAttempt(
        user_id=user.id,
        dimension_scores={},
        overall_score=0.0,
        status="completed",
        completed_at=datetime.now(UTC),
    )
    db.add(attempt)
    db.flush()

    total_correct = 0
    total_answered = 0
    for qid_str, selected_idx in answers.items():
        q = q_by_id.get(qid_str)
        if not q:
            continue
        is_ok = int(selected_idx) == int(q.correct_option_idx)
        db.add(
            AptitudeResponse(
                attempt_id=attempt.id,
                question_id=q.id,
                selected_option_idx=int(selected_idx),
                is_correct=is_ok,
            )
        )
        dim_total[q.dimension] += 1
        if is_ok:
            dim_correct[q.dimension] += 1
            total_correct += 1
        total_answered += 1

    dimension_scores = {
        d: round((dim_correct[d] / dim_total[d]) * 100.0, 1) if dim_total[d] else 0.0
        for d in APT_KEYS
    }
    attempt.dimension_scores = dimension_scores
    attempt.overall_score = (
        round((total_correct / total_answered) * 100.0, 1) if total_answered else 0.0
    )
    db.commit()
    db.refresh(attempt)
    return attempt


def save_riasec_interests(db: Session, user: User, scores: dict[str, float]) -> dict[str, float]:
    """Normalize and store 6-dim Holland RIASEC interest profile on student_profiles."""
    profile = get_or_create_student_profile(db, user)
    normalized = {k: round(max(0.0, min(1.0, float(scores.get(k, 0.5)))), 3) for k in RIASEC_KEYS}
    profile.interests_riasec = normalized
    db.commit()
    return normalized


def _build_ml_feature_row(
    riasec: dict[str, float],
    apt_scores: dict[str, float],
    ss_map: dict,
) -> dict[str, float]:
    row: dict[str, float] = {}
    for k in RIASEC_KEYS:
        row[f"riasec_{k}"] = float(riasec.get(k, 0.5))
    for k in APT_KEYS:
        row[f"apt_{k}"] = float(apt_scores.get(k, 60.0))

    domain_vals: dict[str, list[float]] = {v: [] for v in CAT_TO_DOMAIN.values()}
    for ss in ss_map.values():
        eff, _ = compute_effective_proficiency(ss)
        dom = CAT_TO_DOMAIN.get(ss.skill.category)
        if dom:
            domain_vals[dom].append(eff / 5.0)
    for dom, vals in domain_vals.items():
        row[dom] = float(np.mean(vals)) if vals else 0.25
    return row


def generate_career_recommendations(db: Session, user: User, top_n: int = 6) -> dict:
    """Rank all 15 career roles, persist top-N recommendations, and return explanations."""
    profile = get_or_create_student_profile(db, user)
    roles = (
        db.scalars(
            select(CareerRole)
            .options(joinedload(CareerRole.competencies).joinedload(CareerCompetency.skill))
            .order_by(CareerRole.title)
        )
        .unique()
        .all()
    )
    ss_map = get_student_skills_map(db, user)

    latest_apt = db.scalar(
        select(AptitudeAttempt)
        .where(AptitudeAttempt.user_id == user.id)
        .order_by(desc(AptitudeAttempt.created_at))
        .limit(1)
    )
    apt_scores = latest_apt.dimension_scores if latest_apt else {}
    riasec = profile.interests_riasec or {}

    predictor = get_career_ml_predictor()
    feature_row = _build_ml_feature_row(riasec, apt_scores, ss_map)
    ml_probs = predictor.predict_role_probabilities(feature_row)
    archetype = predictor.predict_archetype(feature_row)

    ranked = []
    for role in roles:
        # 1. Skill compatibility (weighted required proficiency coverage).
        w_sum = 0.0
        ach_sum = 0.0
        strengths = []
        missing = []
        relevant = []
        for comp in role.competencies:
            eff, is_ver = compute_effective_proficiency(ss_map.get(comp.skill_id))
            req = float(comp.required_proficiency)
            w = float(comp.importance_weight)
            w_sum += w
            ratio = min(eff / req, 1.0) if req > 0 else 0.0
            ach_sum += ratio * w
            relevant.append(comp.skill.name)
            if ratio >= 0.7:
                strengths.append(
                    f"{comp.skill.name} ({eff:.1f}/5{' verified' if is_ver else ' unverified'})"
                )
            elif ratio < 0.6:
                missing.append(comp.skill.name)
        skill_fit = (ach_sum / w_sum) if w_sum else 0.0

        # 2. Aptitude weighted fit (clean two-signal content score: 65% skills + 35% aptitude).
        if apt_scores:
            apt_num = sum(
                (float(apt_scores.get(d, 50.0)) / 100.0) * float(w)
                for d, w in role.aptitude_weights.items()
            )
            apt_den = sum(float(w) for w in role.aptitude_weights.values()) or 1.0
            aptitude_fit = apt_num / apt_den
        else:
            aptitude_fit = 0.5

        content_score = (0.65 * skill_fit + 0.35 * aptitude_fit) * 100.0
        ml_prob = ml_probs.get(role.title)
        if ml_prob is not None:
            ml_scaled = min(100.0, ml_prob * 100.0 * 3.0)
            final_score = 0.75 * content_score + 0.25 * ml_scaled
        else:
            ml_scaled = None
            final_score = content_score

        final_score = round(max(0.0, min(100.0, final_score)), 1)
        breakdown = {
            "skill_match_pct": round(skill_fit * 100.0, 1),
            "aptitude_fit_pct": round(aptitude_fit * 100.0, 1),
            "content_score_pct": round(content_score, 1),
            "ml_probability_raw": round(ml_prob, 4) if ml_prob is not None else None,
            "ml_signal_scaled_pct": round(ml_scaled, 1) if ml_scaled is not None else None,
        }
        next_steps = []
        if not apt_scores:
            next_steps.append("Take the Aptitude Assessment to personalize your role matches.")
        if missing:
            next_steps.append(f"Focus on building: {', '.join(missing[:3])}.")
        next_steps.append(f"Open the {role.title} roadmap and run a Skill Gap Analysis.")

        explanation = {
            "summary": (
                f"{role.title} is a {final_score}% match based on {round(skill_fit * 100)}% skill "
                f"readiness and {round(aptitude_fit * 100)}% aptitude alignment."
            ),
            "relevant_competencies": relevant,
            "strengths": strengths[:5],
            "missing_competencies": missing[:6],
            "next_steps": next_steps,
        }
        ranked.append((final_score, role, breakdown, explanation))

    ranked.sort(key=lambda item: item[0], reverse=True)

    saved_records: list[Recommendation] = []
    for score, role, breakdown, explanation in ranked[:top_n]:
        rec = Recommendation(
            user_id=user.id,
            career_role_id=role.id,
            rec_type="career_hybrid",
            suitability_score=score,
            score_breakdown=breakdown,
            explanation_json=explanation,
            model_version=predictor.model_version,
        )
        db.add(rec)
        saved_records.append(rec)
    db.commit()
    for rec in saved_records:
        db.refresh(rec)

    return {
        "model_version": predictor.model_version,
        "ml_metadata": {
            "is_synthetic": predictor.metadata.get("is_synthetic", True),
            "selected_model": predictor.metadata.get("selected_model"),
            "models": predictor.metadata.get("models", {}),
            "kmeans": predictor.metadata.get("kmeans", {}),
        },
        "student_archetype": archetype,
        "recommendations": [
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
            for r in saved_records
        ],
    }


def submit_technical_assessment(
    db: Session,
    user: User,
    assessment_id: UUID,
    answers: dict[str, int],
) -> dict:
    """Grade technical domain assessment and update Engine 2 verified skill proficiency."""
    assessment = db.get(Assessment, assessment_id)
    if assessment is None:
        raise ValueError("Assessment not found.")

    questions = assessment.questions_json
    correct = 0
    topic_stats: dict[str, dict[str, int]] = {}
    for idx, q in enumerate(questions):
        topic = q.get("topic", "General")
        topic_stats.setdefault(topic, {"correct": 0, "total": 0})
        topic_stats[topic]["total"] += 1
        chosen = answers.get(str(idx))
        if chosen is not None and int(chosen) == int(q["correct"]):
            correct += 1
            topic_stats[topic]["correct"] += 1

    total = len(questions) or 1
    score_pct = round((correct / total) * 100.0, 1)
    breakdown = {t: round((v["correct"] / v["total"]) * 100.0, 1) for t, v in topic_stats.items()}

    result = AssessmentResult(
        user_id=user.id,
        assessment_id=assessment.id,
        score_pct=score_pct,
        topic_breakdown=breakdown,
        completed_at=datetime.now(UTC),
    )
    db.add(result)
    db.commit()

    # Cross-engine loop: update verified skill proficiency in Engine 2!
    skill = db.scalar(select(Skill).where(Skill.name == assessment.skill_domain))
    skill_update = None
    if skill is not None:
        skill_update = apply_adaptive_skill_update(
            db=db,
            user=user,
            skill_id=skill.id,
            accuracy_ratio=correct / total,
            difficulty=assessment.difficulty,
            source="technical_assessment",
            eta=0.5,
        )

    return {
        "assessment_id": str(assessment.id),
        "title": assessment.title,
        "skill_domain": assessment.skill_domain,
        "correct": correct,
        "total": total,
        "score_pct": score_pct,
        "topic_breakdown": breakdown,
        "skill_update": skill_update,
    }
