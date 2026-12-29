# Database Schema — CareerVerse (PostgreSQL 16, 25 Tables)

Managed via Alembic migrations:
- `backend/alembic/versions/0001_phase2_auth_and_profile.py` (3 tables)
- `backend/alembic/versions/0002_all_engines_schema.py` (22 tables)

## Table Summary
| Domain | Tables |
| :--- | :--- |
| **Core / Auth** | `users`, `student_profiles`, `education_records` |
| **Engine 1 (Career)** | `career_roles`, `career_competencies`, `aptitude_questions`, `aptitude_attempts`, `aptitude_responses`, `assessments`, `assessment_results`, `recommendations` |
| **Engine 2 (Competency)** | `skills`, `student_skills`, `learning_resources`, `skill_gap_reports` |
| **Engine 3 (Learning/RAG)** | `uploaded_documents`, `document_chunks`, `learning_sessions`, `generated_quizzes`, `quiz_questions`, `quiz_attempts` |
| **Engine 4 (Industry)** | `job_descriptions`, `job_skills`, `saved_opportunities`, `job_applications` |

## Key Integrity Rules
- UUID primary keys across all entities; timezone-aware `created_at` / `updated_at` timestamps.
- `CHECK` constraints enforce valid user roles (`student`/`admin`), proficiency ranges (`0–5` / `1–5`), GPA bounds (`0 <= gpa_value <= gpa_scale`), file types (`pdf`/`pptx`/`txt`), and application statuses.
- `UNIQUE` constraints prevent duplicate `(student_profile_id, skill_id)`, `(career_role_id, skill_id)`, `(job_id, skill_id)`, `(user_id, job_id)` bookmarks/applications, and `(attempt_id, question_id)`.
- Large binary files (PDF/PPTX/TXT) are stored on disk under UUID filenames inside `backend/storage/uploaded_docs/`; PostgreSQL stores metadata, SHA-256 hash, chunk text, and vector IDs.
