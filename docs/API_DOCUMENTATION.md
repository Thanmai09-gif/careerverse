# API Documentation — CareerVerse (`/api/v1`)

Interactive OpenAPI / Swagger UI is served automatically at **`http://127.0.0.1:8000/docs`**.

All protected endpoints require `Authorization: Bearer <access_token>`.

| Group | Method & Endpoint | Role | Purpose |
| :--- | :--- | :--- | :--- |
| **Health** | `GET /health` | Public | API + live PostgreSQL `SELECT 1` status |
| **Auth** | `POST /auth/register` | Public | Register `student` account + empty profile |
| | `POST /auth/login` | Public | Verify password & issue JWT |
| | `GET /auth/me` | Auth | Current user info |
| | `GET /auth/admin-check` | Admin | RBAC guard verification |
| **Students** | `GET/PUT /students/me/profile` | Auth | Read/update profile & completeness % |
| | `POST /students/me/education` | Auth | Add validated education record |
| | `GET /students/me/dashboard` | Auth | Live aggregation across all 4 engines |
| **Engine 1** | `GET /career/roles` | Auth | List 15 target roles |
| | `GET /career/roles/{role_id}` | Auth | Role competencies & 4-stage roadmap |
| | `GET /career/roles/{role_id}/roadmap` | Auth | Structured pathway stages |
| | `GET /career/aptitude/questions` | Auth | 40 MCQs (no answer keys exposed) |
| | `POST /career/aptitude/submit` | Auth | Grade 5-dim aptitude attempt |
| | `GET /career/aptitude/latest` | Auth | Latest aptitude sub-scores |
| | `POST /career/interests/submit` | Auth | Save normalized 6-dim RIASEC profile |
| | `POST /career/recommendations/generate` | Auth | Dual-track top-N ranking + K-Means archetype |
| | `GET /career/recommendations` | Auth | Fetch persisted latest recommendations |
| | `GET /career/assessments` | Auth | List 5 domain verification quizzes |
| | `POST /career/assessments/{id}/submit` | Auth | Grade & update Engine 2 verified skill |
| **Engine 2** | `GET /competencies/skills` | Auth | Search 64-skill taxonomy & prerequisites |
| | `POST /competencies/extract-skills` | Auth | spaCy NLP skill extraction + optional evidence save |
| | `GET/PUT /competencies/my-skills` | Auth | Dual-track reported vs assessed skills |
| | `POST /competencies/gap-analysis` | Auth | Compute & store prioritized gap report |
| | `GET /competencies/gap-reports/latest` | Auth | Latest gap report for charts |
| | `GET /competencies/heatmap` | Auth | Cross-role readiness comparison |
| **Engine 3** | `GET /learning/status` | Auth | Gemini configured vs extractive fallback |
| | `POST /learning/documents/upload` | Auth | Upload/validate/chunk/embed PDF, PPTX, or TXT |
| | `GET /learning/documents` | Auth | List user's uploaded docs |
| | `DELETE /learning/documents/{doc_id}` | Auth | Remove doc, chunks, vectors & disk file |
| | `POST /learning/chat` | Auth | Grounded RAG chat with citations & refusal gate |
| | `GET /learning/sessions` | Auth | Chat session history |
| | `POST /learning/quizzes/generate` | Auth | Generate grounded MCQs linked to optional skill |
| | `GET /learning/quizzes` / `/{quiz_id}` | Auth | List or fetch quiz (no answer keys) |
| | `POST /learning/quizzes/{quiz_id}/submit` | Auth | Grade, flag weak topics & update Engine 2 |
| | `GET /learning/progress` | Auth | Accuracy trend & recurring weak topics |
| **Engine 4** | `GET /industry/jobs` / `/{job_id}` | Auth | Browse JDs & NLP-parsed skills |
| | `POST /industry/jobs` | Admin | Create JD & auto-parse required/preferred skills |
| | `POST /industry/match` | Auth | Hybrid ranking with configurable weights |
| | `POST /industry/jobs/{job_id}/save` | Auth | Toggle bookmark |
| | `GET /industry/saved` | Auth | List bookmarked jobs |
| | `GET/POST /industry/applications` | Auth | Manual internal application tracker |
| | `PATCH /industry/applications/{app_id}` | Auth | Update tracked status/notes |
| **Admin** | `GET /admin/analytics` | Admin | Platform-wide summary counts |
