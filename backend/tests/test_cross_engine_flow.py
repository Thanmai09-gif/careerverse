"""End-to-end integration tests verifying all 4 CareerVerse engines and their closed loop."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.models.career import AptitudeQuestion, Assessment, CareerCompetency, CareerRole
from app.models.competency import Skill
from app.models.industry import JobDescription, JobSkill
from app.models.user import User

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data" / "processed"


def _seed_minimal_reference_data(db_session) -> tuple[Skill, CareerRole, JobDescription]:
    skills_data = json.loads((DATA_DIR / "skills_taxonomy.json").read_text(encoding="utf-8"))[:20]
    skill_map: dict[str, Skill] = {}
    for item in skills_data:
        sk = Skill(
            name=item["name"],
            category=item["category"],
            esco_uri=item.get("esco_uri"),
            description=item.get("description", ""),
            aliases=item.get("aliases", []),
        )
        db_session.add(sk)
        db_session.flush()
        skill_map[sk.name] = sk

    # Ensure key DS skills exist even beyond the first 20 slice.
    for extra_name, extra_cat in [
        ("Machine Learning", "Machine Learning & AI"),
        ("Statistics", "Analytics & BI"),
        ("Pandas", "Analytics & BI"),
        ("Docker", "Cloud & DevOps"),
    ]:
        if extra_name not in skill_map:
            sk = Skill(name=extra_name, category=extra_cat, description="", aliases=[])
            db_session.add(sk)
            db_session.flush()
            skill_map[extra_name] = sk

    # Link a real prerequisite so gap-analysis prerequisite logic is always regression-tested.
    skill_map["Machine Learning"].prerequisite_skill_id = skill_map["Statistics"].id
    db_session.flush()

    role = CareerRole(
        title="Data Scientist",
        onet_soc_code="15-2051.00",
        domain_category="AI & Data Science",
        description="Builds ML models.",
        riasec_profile={"R": 0.3, "I": 0.95, "A": 0.3, "S": 0.35, "E": 0.45, "C": 0.7},
        aptitude_weights={
            "logical": 0.25,
            "numerical": 0.25,
            "analytical": 0.25,
            "verbal": 0.1,
            "problem_solving": 0.15,
        },
        roadmap_stages=[
            {"stage": 1, "title": "Core", "skills": ["Python", "SQL"], "milestone": "Lab"}
        ],
    )
    db_session.add(role)
    db_session.flush()
    for sname, req in [
        ("Python", 4.0),
        ("SQL", 4.0),
        ("Machine Learning", 4.0),
        ("Statistics", 3.5),
    ]:
        db_session.add(
            CareerCompetency(
                career_role_id=role.id,
                skill_id=skill_map[sname].id,
                required_proficiency=req,
                importance_weight=1.4,
                is_core=True,
            )
        )

    db_session.add(
        AptitudeQuestion(
            dimension="logical",
            difficulty="easy",
            question_text="2, 4, 6, ?",
            options_json=["7", "8", "9", "10"],
            correct_option_idx=1,
            explanation="Adds 2",
        )
    )
    db_session.add(
        Assessment(
            title="SQL Basics",
            skill_domain="SQL",
            difficulty="medium",
            questions_json=[
                {
                    "q": "Which filters groups?",
                    "options": ["WHERE", "HAVING", "FROM", "ORDER"],
                    "correct": 1,
                    "topic": "Joins",
                }
            ],
            is_active=True,
        )
    )
    job = JobDescription(
        company_name="Acme Data",
        job_title="Junior Data Scientist",
        raw_description="Required skills: Python, SQL, Machine Learning. Preferred: Docker.",
        opportunity_type="internship",
        location="Remote",
        min_education="B.Tech",
        min_experience_yrs=0,
        is_active=True,
    )
    db_session.add(job)
    db_session.flush()
    for sname, rtype in [
        ("Python", "required"),
        ("SQL", "required"),
        ("Machine Learning", "required"),
        ("Docker", "preferred"),
    ]:
        db_session.add(
            JobSkill(
                job_id=job.id,
                skill_id=skill_map[sname].id,
                requirement_type=rtype,
                target_proficiency=3.5 if rtype == "required" else 2.5,
                extraction_confidence=0.95,
                matched_span=sname,
            )
        )
    db_session.add(
        User(
            email="admin@careerverse.org",
            password_hash=hash_password("AdminPassword123!"),
            role="admin",
            is_active=True,
        )
    )
    db_session.commit()
    return skill_map["SQL"], role, job


def _fake_embed_texts(texts: list[str]) -> np.ndarray:
    """Fast deterministic unit vectors for unit tests (keeps pytest fast & offline)."""
    rng = np.random.default_rng(7)
    out = []
    for t in texts:
        tl = t.lower()
        v = np.zeros(384, dtype=np.float32)
        if any(w in tl for w in ("sql", "join", "database", "query")):
            v[0] = 1.0
        elif any(w in tl for w in ("python", "data", "machine learning")):
            v[1] = 1.0
        else:
            v[200] = 1.0  # Orthogonal out-of-scope topic.
        v += rng.normal(0, 0.01, size=384).astype(np.float32)
        v /= np.linalg.norm(v)
        out.append(v)
    return np.stack(out)


def test_full_closed_loop_four_engines(client: TestClient, db_session, tmp_path):
    sql_skill, role, job = _seed_minimal_reference_data(db_session)

    # Register student.
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "loop@example.com",
            "password": "StrongPassword123!",
            "full_name": "Loop Tester",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # --- Engine 1: Aptitude (no answer key leaked), Recommendations ---
    aq = client.get("/api/v1/career/aptitude/questions", headers=headers).json()
    assert len(aq) == 1
    assert "correct_option_idx" not in aq[0]
    apt_res = client.post(
        "/api/v1/career/aptitude/submit", headers=headers, json={"answers": {aq[0]["id"]: 1}}
    )
    assert apt_res.status_code == 200
    assert apt_res.json()["overall_score"] == 100.0

    recs = client.post("/api/v1/career/recommendations/generate?top_n=3", headers=headers)
    assert recs.status_code == 200
    assert recs.json()["recommendations"][0]["career_title"] == "Data Scientist"

    # --- Engine 2: NLP Skill Extraction + Self-report Cap + Gap Report ---
    ext = client.post(
        "/api/v1/competencies/extract-skills",
        headers=headers,
        json={
            "text": "I built APIs with Python, FastAPI, PostgreSQL, C++, and a report in R. Not random letters c or r.",
            "save_as_project_evidence": True,
        },
    )
    assert ext.status_code == 200
    names = {s["skill_name"] for s in ext.json()["skills"]}
    assert {"Python", "FastAPI", "PostgreSQL", "C++", "R"}.issubset(names)

    # Self-reporting 5/5 for SQL MUST remain unverified and capped at 2.0 in gap report!
    client.put(
        "/api/v1/competencies/my-skills",
        headers=headers,
        json={"items": [{"skill_id": str(sql_skill.id), "reported_proficiency": 5.0}]},
    )
    gap_before = client.post(
        "/api/v1/competencies/gap-analysis",
        headers=headers,
        json={"career_role_id": str(role.id)},
    ).json()
    sql_item_before = next(g for g in gap_before["gap_items"] if g["skill_name"] == "SQL")
    assert sql_item_before["verification_status"] == "unverified"
    assert sql_item_before["effective_proficiency"] == 2.0  # Capped!
    assert sql_item_before["gap"] == 2.0

    # --- Engine 3: Upload -> FAISS Index -> Grounded RAG + Refusal -> Quiz -> Skill Update ---
    study_text = (
        "SQL joins combine rows from two or more tables using related keys. "
        "An INNER JOIN returns only matching rows across both database tables. "
        "A LEFT JOIN keeps every row from the left table and fills NULL for unmatched right rows."
    )
    with (
        patch("app.ai.rag_pipeline.embed_texts", side_effect=_fake_embed_texts),
        patch("app.ai.rag_pipeline.embed_query", side_effect=lambda q: _fake_embed_texts([q])[0]),
        patch(
            "app.services.industry_service.embed_query",
            side_effect=lambda q: _fake_embed_texts([q])[0],
        ),
    ):
        upload_res = client.post(
            "/api/v1/learning/documents/upload",
            headers=headers,
            files={"file": ("sql_notes.txt", study_text.encode("utf-8"), "text/plain")},
        )
        assert upload_res.status_code == 201, upload_res.text
        doc_id = upload_res.json()["id"]

        # In-scope question returns grounded answer with citation.
        chat_ok = client.post(
            "/api/v1/learning/chat",
            headers=headers,
            json={"question": "How do SQL joins work?", "document_id": doc_id},
        ).json()
        assert chat_ok["refused"] is False
        assert chat_ok["grounded"] is True
        assert len(chat_ok["citations"]) >= 1

        # Out-of-scope question answers via general knowledge mode with NO fake citations.
        with patch(
            "app.services.learning_service.generate_general_tutor_answer",
            return_value=("Quantum chromodynamics studies the strong interaction between quarks.", "gemini-test"),
        ):
            chat_general = client.post(
                "/api/v1/learning/chat",
                headers=headers,
                json={"question": "Explain quantum chromodynamics quarks.", "document_id": doc_id},
            ).json()
        assert chat_general["grounded"] is False
        assert chat_general["refused"] is False
        assert chat_general["answer_mode"] == "general"
        assert chat_general["citations"] == []
        assert len(chat_general["answer"]) > 10

        # Generate quiz linked to SQL skill -> answer correctly -> Engine 2 SQL jumps to verified!
        qz = client.post(
            "/api/v1/learning/quizzes/generate",
            headers=headers,
            json={
                "document_id": doc_id,
                "num_questions": 2,
                "difficulty": "medium",
                "skill_id": str(sql_skill.id),
            },
        )
        assert qz.status_code == 201
        qid = qz.json()["id"]
        q_payload = client.get(f"/api/v1/learning/quizzes/{qid}", headers=headers).json()
        assert "correct_option_idx" not in q_payload["questions"][0]

        sub = client.post(
            f"/api/v1/learning/quizzes/{qid}/submit",
            headers=headers,
            json={"answers": {q["id"]: 0 for q in q_payload["questions"]}},
        )
        assert sub.status_code == 200
        assert len(sub.json()["skill_updates"]) == 1
        assert sub.json()["skill_updates"][0]["verification_status"] == "verified"

        # Verify Engine 2 gap report now reflects verified SQL skill!
        gap_after = client.post(
            "/api/v1/competencies/gap-analysis",
            headers=headers,
            json={"career_role_id": str(role.id)},
        ).json()
        sql_item_after = next(g for g in gap_after["gap_items"] if g["skill_name"] == "SQL")
        assert sql_item_after["verification_status"] == "verified"
        assert sql_item_after["effective_proficiency"] > 2.0

        # --- Engine 4: Hybrid Match + Bookmark + Application Tracker ---
        match_res = client.post(
            "/api/v1/industry/match",
            headers=headers,
            json={"w_req": 0.55, "w_pref": 0.15, "w_sem": 0.30},
        )
        assert match_res.status_code == 200
        assert match_res.json()["matches"][0]["job_title"] == "Junior Data Scientist"

        save_res = client.post(f"/api/v1/industry/jobs/{job.id}/save", headers=headers)
        assert save_res.json()["is_saved"] is True

        app_res = client.post(
            "/api/v1/industry/applications",
            headers=headers,
            json={"job_id": str(job.id), "status": "applied", "notes": "Tailored SQL projects"},
        )
        assert app_res.status_code == 201

        # Cleanup uploaded test doc & FAISS vectors cleanly.
        del_res = client.delete(f"/api/v1/learning/documents/{doc_id}", headers=headers)
        assert del_res.status_code == 204

    # --- Dashboard aggregates ALL 4 engines ---
    dash = client.get("/api/v1/students/me/dashboard", headers=headers).json()
    assert dash["engine1"]["aptitude_overall_score"] == 100.0
    assert dash["engine1"]["top_recommendation"]["title"] == "Data Scientist"
    assert dash["engine2"]["verified_skills"] >= 1
    assert dash["engine3"]["quizzes_completed"] == 1
    assert dash["engine4"]["saved_opportunities"] == 1
    assert dash["engine4"]["tracked_applications"] == 1

    # --- Admin Analytics RBAC ---
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@careerverse.org", "password": "AdminPassword123!"},
    ).json()
    admin_stats = client.get(
        "/api/v1/admin/analytics",
        headers={"Authorization": f"Bearer {admin_login['access_token']}"},
    )
    assert admin_stats.status_code == 200
    assert admin_stats.json()["active_jobs"] == 1
