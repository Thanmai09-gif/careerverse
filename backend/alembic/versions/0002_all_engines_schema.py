"""Add all remaining Engine 1–4 tables (completes 25-table normalized schema).

Revision ID: 0002_all_engines_schema
Revises: 0001_phase2_auth_and_profile
Create Date: 2026-12-29
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0002_all_engines_schema"
down_revision: str | None = "0001_phase2_auth_and_profile"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _ts_cols() -> list[sa.Column]:
    return [
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    ]


def upgrade() -> None:
    # --- Engine 2: Skills Taxonomy ---
    op.create_table(
        "skills",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("esco_uri", sa.String(length=255), nullable=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("aliases", sa.JSON(), nullable=False),
        sa.Column("related_skill_names", sa.JSON(), nullable=False),
        sa.Column("prerequisite_skill_id", sa.Uuid(), nullable=True),
        sa.Column("proficiency_scale_max", sa.Integer(), nullable=False),
        *_ts_cols(),
        sa.CheckConstraint("proficiency_scale_max BETWEEN 1 AND 10", name="ck_skills_scale_max"),
        sa.ForeignKeyConstraint(["prerequisite_skill_id"], ["skills.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("esco_uri"),
    )
    op.create_index(op.f("ix_skills_name"), "skills", ["name"], unique=True)
    op.create_index(op.f("ix_skills_category"), "skills", ["category"], unique=False)

    op.create_table(
        "student_skills",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_profile_id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.Column("reported_proficiency", sa.Numeric(precision=4, scale=2), nullable=True),
        sa.Column("assessed_proficiency", sa.Numeric(precision=4, scale=2), nullable=True),
        sa.Column("confidence_score", sa.Numeric(precision=4, scale=2), nullable=False),
        sa.Column("verification_status", sa.String(length=20), nullable=False),
        sa.Column("evidence_source", sa.String(length=80), nullable=False),
        sa.Column("evidence_details", sa.JSON(), nullable=False),
        sa.Column("last_assessed_at", sa.DateTime(timezone=True), nullable=True),
        *_ts_cols(),
        sa.CheckConstraint(
            "reported_proficiency IS NULL OR reported_proficiency BETWEEN 0 AND 5",
            name="ck_student_skills_reported_range",
        ),
        sa.CheckConstraint(
            "assessed_proficiency IS NULL OR assessed_proficiency BETWEEN 0 AND 5",
            name="ck_student_skills_assessed_range",
        ),
        sa.CheckConstraint(
            "verification_status IN ('unverified', 'evidenced', 'verified')",
            name="ck_student_skills_verification_status",
        ),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["student_profile_id"], ["student_profiles.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("student_profile_id", "skill_id", name="uq_student_skill_pair"),
    )
    op.create_index(
        op.f("ix_student_skills_student_profile_id"),
        "student_skills",
        ["student_profile_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_student_skills_skill_id"), "student_skills", ["skill_id"], unique=False
    )

    op.create_table(
        "learning_resources",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("resource_type", sa.String(length=40), nullable=False),
        sa.Column("difficulty", sa.String(length=20), nullable=False),
        sa.Column("url", sa.String(length=500), nullable=True),
        sa.Column("summary", sa.Text(), nullable=False),
        *_ts_cols(),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_learning_resources_skill_id"), "learning_resources", ["skill_id"], unique=False
    )

    # --- Engine 1: Career Intelligence ---
    op.create_table(
        "career_roles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("onet_soc_code", sa.String(length=32), nullable=True),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("domain_category", sa.String(length=80), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("riasec_profile", sa.JSON(), nullable=False),
        sa.Column("aptitude_weights", sa.JSON(), nullable=False),
        sa.Column("roadmap_stages", sa.JSON(), nullable=False),
        sa.Column("experience_band", sa.String(length=60), nullable=False),
        *_ts_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("onet_soc_code"),
    )
    op.create_index(op.f("ix_career_roles_title"), "career_roles", ["title"], unique=True)
    op.create_index(
        op.f("ix_career_roles_domain_category"), "career_roles", ["domain_category"], unique=False
    )

    op.create_table(
        "career_competencies",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("career_role_id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.Column("required_proficiency", sa.Numeric(precision=4, scale=2), nullable=False),
        sa.Column("importance_weight", sa.Numeric(precision=4, scale=2), nullable=False),
        sa.Column("is_core", sa.Boolean(), nullable=False),
        *_ts_cols(),
        sa.CheckConstraint("required_proficiency BETWEEN 1 AND 5", name="ck_career_comp_req_prof"),
        sa.CheckConstraint("importance_weight > 0", name="ck_career_comp_importance"),
        sa.ForeignKeyConstraint(["career_role_id"], ["career_roles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("career_role_id", "skill_id", name="uq_career_role_skill"),
    )
    op.create_index(
        op.f("ix_career_competencies_career_role_id"),
        "career_competencies",
        ["career_role_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_career_competencies_skill_id"), "career_competencies", ["skill_id"], unique=False
    )

    op.create_table(
        "skill_gap_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("career_role_id", sa.Uuid(), nullable=False),
        sa.Column("readiness_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("gap_items_json", sa.JSON(), nullable=False),
        sa.Column("summary_stats", sa.JSON(), nullable=False),
        *_ts_cols(),
        sa.CheckConstraint("readiness_pct BETWEEN 0 AND 100", name="ck_gap_readiness_pct"),
        sa.ForeignKeyConstraint(["career_role_id"], ["career_roles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_skill_gap_reports_user_id"), "skill_gap_reports", ["user_id"], unique=False
    )
    op.create_index(
        op.f("ix_skill_gap_reports_career_role_id"),
        "skill_gap_reports",
        ["career_role_id"],
        unique=False,
    )

    op.create_table(
        "aptitude_questions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dimension", sa.String(length=30), nullable=False),
        sa.Column("difficulty", sa.String(length=20), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("options_json", sa.JSON(), nullable=False),
        sa.Column("correct_option_idx", sa.Integer(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        *_ts_cols(),
        sa.CheckConstraint(
            "dimension IN ('logical', 'numerical', 'analytical', 'verbal', 'problem_solving')",
            name="ck_apt_question_dimension",
        ),
        sa.CheckConstraint("correct_option_idx BETWEEN 0 AND 3", name="ck_apt_correct_idx"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_aptitude_questions_dimension"), "aptitude_questions", ["dimension"], unique=False
    )

    op.create_table(
        "aptitude_attempts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("dimension_scores", sa.JSON(), nullable=False),
        sa.Column("overall_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        *_ts_cols(),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_aptitude_attempts_user_id"), "aptitude_attempts", ["user_id"], unique=False
    )

    op.create_table(
        "aptitude_responses",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("attempt_id", sa.Uuid(), nullable=False),
        sa.Column("question_id", sa.Uuid(), nullable=False),
        sa.Column("selected_option_idx", sa.Integer(), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        *_ts_cols(),
        sa.ForeignKeyConstraint(["attempt_id"], ["aptitude_attempts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["question_id"], ["aptitude_questions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("attempt_id", "question_id", name="uq_attempt_question"),
    )
    op.create_index(
        op.f("ix_aptitude_responses_attempt_id"),
        "aptitude_responses",
        ["attempt_id"],
        unique=False,
    )

    op.create_table(
        "assessments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("skill_domain", sa.String(length=80), nullable=False),
        sa.Column("difficulty", sa.String(length=20), nullable=False),
        sa.Column("questions_json", sa.JSON(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        *_ts_cols(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("title"),
    )
    op.create_index(
        op.f("ix_assessments_skill_domain"), "assessments", ["skill_domain"], unique=False
    )

    op.create_table(
        "assessment_results",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("assessment_id", sa.Uuid(), nullable=False),
        sa.Column("score_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("topic_breakdown", sa.JSON(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        *_ts_cols(),
        sa.ForeignKeyConstraint(["assessment_id"], ["assessments.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_assessment_results_user_id"), "assessment_results", ["user_id"], unique=False
    )
    op.create_index(
        op.f("ix_assessment_results_assessment_id"),
        "assessment_results",
        ["assessment_id"],
        unique=False,
    )

    op.create_table(
        "recommendations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("career_role_id", sa.Uuid(), nullable=False),
        sa.Column("rec_type", sa.String(length=40), nullable=False),
        sa.Column("suitability_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("score_breakdown", sa.JSON(), nullable=False),
        sa.Column("explanation_json", sa.JSON(), nullable=False),
        sa.Column("model_version", sa.String(length=60), nullable=False),
        *_ts_cols(),
        sa.CheckConstraint("suitability_score BETWEEN 0 AND 100", name="ck_rec_suitability_score"),
        sa.ForeignKeyConstraint(["career_role_id"], ["career_roles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_recommendations_user_id"), "recommendations", ["user_id"], unique=False
    )
    op.create_index(
        op.f("ix_recommendations_career_role_id"),
        "recommendations",
        ["career_role_id"],
        unique=False,
    )

    # --- Engine 3: Adaptive AI Learning ---
    op.create_table(
        "uploaded_documents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("storage_path", sa.String(length=500), nullable=False),
        sa.Column("file_type", sa.String(length=10), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256_hash", sa.String(length=64), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=False),
        sa.Column("ingestion_status", sa.String(length=30), nullable=False),
        sa.Column("faiss_index_key", sa.String(length=120), nullable=True),
        *_ts_cols(),
        sa.CheckConstraint("file_type IN ('pdf', 'pptx', 'txt')", name="ck_doc_file_type"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_uploaded_documents_user_id"), "uploaded_documents", ["user_id"], unique=False
    )

    op.create_table(
        "document_chunks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("page_or_slide_num", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("token_count", sa.Integer(), nullable=False),
        sa.Column("faiss_vector_id", sa.BigInteger(), nullable=False),
        *_ts_cols(),
        sa.ForeignKeyConstraint(["document_id"], ["uploaded_documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_document_chunks_document_id"), "document_chunks", ["document_id"], unique=False
    )
    op.create_index(
        op.f("ix_document_chunks_faiss_vector_id"),
        "document_chunks",
        ["faiss_vector_id"],
        unique=False,
    )

    op.create_table(
        "learning_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("messages_json", sa.JSON(), nullable=False),
        *_ts_cols(),
        sa.ForeignKeyConstraint(["document_id"], ["uploaded_documents.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_learning_sessions_user_id"), "learning_sessions", ["user_id"], unique=False
    )

    op.create_table(
        "generated_quizzes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=True),
        sa.Column("skill_id", sa.Uuid(), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("difficulty", sa.String(length=20), nullable=False),
        sa.Column("question_count", sa.Integer(), nullable=False),
        sa.Column("generation_model", sa.String(length=80), nullable=False),
        *_ts_cols(),
        sa.ForeignKeyConstraint(["document_id"], ["uploaded_documents.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_generated_quizzes_user_id"), "generated_quizzes", ["user_id"], unique=False
    )

    op.create_table(
        "quiz_questions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("quiz_id", sa.Uuid(), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("options_json", sa.JSON(), nullable=False),
        sa.Column("correct_option_idx", sa.Integer(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("topic_tag", sa.String(length=120), nullable=False),
        sa.Column("difficulty", sa.String(length=20), nullable=False),
        sa.Column("source_page", sa.Integer(), nullable=True),
        *_ts_cols(),
        sa.CheckConstraint("correct_option_idx BETWEEN 0 AND 3", name="ck_quiz_q_correct_idx"),
        sa.ForeignKeyConstraint(["quiz_id"], ["generated_quizzes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_quiz_questions_quiz_id"), "quiz_questions", ["quiz_id"], unique=False
    )

    op.create_table(
        "quiz_attempts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("quiz_id", sa.Uuid(), nullable=False),
        sa.Column("answers_json", sa.JSON(), nullable=False),
        sa.Column("correct_count", sa.Integer(), nullable=False),
        sa.Column("total_count", sa.Integer(), nullable=False),
        sa.Column("accuracy_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("topic_metrics", sa.JSON(), nullable=False),
        sa.Column("difficulty_metrics", sa.JSON(), nullable=False),
        sa.Column("weak_topics", sa.JSON(), nullable=False),
        sa.Column("skill_updates_json", sa.JSON(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        *_ts_cols(),
        sa.ForeignKeyConstraint(["quiz_id"], ["generated_quizzes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_quiz_attempts_user_id"), "quiz_attempts", ["user_id"], unique=False
    )
    op.create_index(
        op.f("ix_quiz_attempts_quiz_id"), "quiz_attempts", ["quiz_id"], unique=False
    )

    # --- Engine 4: Industry Intelligence ---
    op.create_table(
        "job_descriptions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_name", sa.String(length=160), nullable=False),
        sa.Column("job_title", sa.String(length=160), nullable=False),
        sa.Column("raw_description", sa.Text(), nullable=False),
        sa.Column("opportunity_type", sa.String(length=30), nullable=False),
        sa.Column("location", sa.String(length=120), nullable=False),
        sa.Column("min_education", sa.String(length=120), nullable=False),
        sa.Column("min_gpa", sa.Numeric(precision=4, scale=2), nullable=True),
        sa.Column("min_experience_yrs", sa.Numeric(precision=4, scale=1), nullable=False),
        sa.Column("application_deadline", sa.Date(), nullable=True),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("parsed_meta_json", sa.JSON(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("embedding_json", sa.JSON(), nullable=True),
        *_ts_cols(),
        sa.CheckConstraint(
            "opportunity_type IN ('internship', 'full_time', 'part_time', 'research')",
            name="ck_jd_opportunity_type",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_job_descriptions_job_title"), "job_descriptions", ["job_title"], unique=False
    )
    op.create_index(
        op.f("ix_job_descriptions_opportunity_type"),
        "job_descriptions",
        ["opportunity_type"],
        unique=False,
    )
    op.create_index(
        op.f("ix_job_descriptions_is_active"), "job_descriptions", ["is_active"], unique=False
    )

    op.create_table(
        "job_skills",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("job_id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.Column("requirement_type", sa.String(length=20), nullable=False),
        sa.Column("target_proficiency", sa.Numeric(precision=4, scale=2), nullable=False),
        sa.Column("extraction_confidence", sa.Numeric(precision=4, scale=2), nullable=False),
        sa.Column("matched_span", sa.String(length=120), nullable=False),
        *_ts_cols(),
        sa.CheckConstraint(
            "requirement_type IN ('required', 'preferred')", name="ck_job_skill_req_type"
        ),
        sa.ForeignKeyConstraint(["job_id"], ["job_descriptions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("job_id", "skill_id", name="uq_job_skill"),
    )
    op.create_index(op.f("ix_job_skills_job_id"), "job_skills", ["job_id"], unique=False)
    op.create_index(op.f("ix_job_skills_skill_id"), "job_skills", ["skill_id"], unique=False)

    op.create_table(
        "saved_opportunities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("job_id", sa.Uuid(), nullable=False),
        *_ts_cols(),
        sa.ForeignKeyConstraint(["job_id"], ["job_descriptions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "job_id", name="uq_saved_opp_user_job"),
    )
    op.create_index(
        op.f("ix_saved_opportunities_user_id"), "saved_opportunities", ["user_id"], unique=False
    )
    op.create_index(
        op.f("ix_saved_opportunities_job_id"), "saved_opportunities", ["job_id"], unique=False
    )

    op.create_table(
        "job_applications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("job_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("applied_date", sa.Date(), nullable=True),
        sa.Column("interview_date", sa.Date(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=False),
        *_ts_cols(),
        sa.CheckConstraint(
            "status IN ('saved', 'applied', 'assessment', 'interview', 'offer', 'rejected', 'withdrawn')",
            name="ck_job_app_status",
        ),
        sa.ForeignKeyConstraint(["job_id"], ["job_descriptions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "job_id", name="uq_job_app_user_job"),
    )
    op.create_index(
        op.f("ix_job_applications_user_id"), "job_applications", ["user_id"], unique=False
    )
    op.create_index(
        op.f("ix_job_applications_job_id"), "job_applications", ["job_id"], unique=False
    )


def downgrade() -> None:
    for table in [
        "job_applications",
        "saved_opportunities",
        "job_skills",
        "job_descriptions",
        "quiz_attempts",
        "quiz_questions",
        "generated_quizzes",
        "learning_sessions",
        "document_chunks",
        "uploaded_documents",
        "recommendations",
        "assessment_results",
        "assessments",
        "aptitude_responses",
        "aptitude_attempts",
        "aptitude_questions",
        "skill_gap_reports",
        "career_competencies",
        "career_roles",
        "learning_resources",
        "student_skills",
        "skills",
    ]:
        op.drop_table(table)
