# Software Requirements Specification (SRS) — CareerVerse

**Project Title:** CareerVerse: An AI-Powered Career Intelligence and Personalized Competency Development Platform  
**Tagline:** From Career Discovery to Industry Readiness  
**Version:** 1.0 (Aligned to implemented codebase)

## 1. Purpose & Scope
CareerVerse is a modular monolithic web application enabling college students and fresh graduates to discover aligned career paths, assess and verify technical competencies, bridge skill gaps through document-grounded RAG learning and adaptive quizzes, and match updated profiles against curated job/internship descriptions.

## 2. User Roles
- **Student (`student`):** Manages profile/education, takes aptitude/RIASEC/technical assessments, runs gap analyses, uploads study documents, uses RAG tutor & adaptive quizzes, ranks opportunities, bookmarks & tracks applications internally.
- **Admin / Coordinator (`admin`):** Inherits student view and additionally accesses `/admin` analytics and creates/auto-parses job descriptions.

## 3. Implemented Functional Requirements
1. **Auth & RBAC:** JWT Bearer auth (`HS256`), `bcrypt` salted password hashing, role enforcement (`require_roles`), public signup restricted to `student`.
2. **Engine 1 — Career Intelligence:** 15 O\*NET-referenced roles with 4-stage roadmaps, 40-question 5-dimension aptitude bank (answer keys withheld prior to submission), 6-dimension RIASEC questionnaire, dual-track scoring (75% deterministic content fit + 25% serialized ML probability), K-Means exploratory archetype assignment, and 5 domain technical verification quizzes.
3. **Engine 2 — Competency & Skill Gap:** 64-skill ESCO/O\*NET-aligned taxonomy with aliases & prerequisites, spaCy `EntityRuler` + boundary-safe regex NLP extraction (case-sensitive guards for `C`, `R`, `Go`, etc.), dual-track `reported` vs `assessed` scoring (unverified self-reports capped at `2.0/5`), live JD demand weighting, gap clamping `max(0, R - P)`, priority formula, radar/gap bar charts, and cross-role heatmap.
4. **Engine 3 — Adaptive AI Learning:** Validated PDF/PPTX/TXT upload (max 15 MB, UUID filenames), PyMuPDF / python-pptx extraction preserving page/slide numbers, recursive overlapping chunking, dense `all-MiniLM-L6-v2` embeddings, persistent vector store (FAISS `IndexIDMap2` on Linux; crash-free exact NumPy cosine matrix on macOS arm64), similarity-thresholded refusal gate, Gemini API (`google-genai`) grounded Q&A & MCQ generation with transparent extractive fallback when `GEMINI_API_KEY` is unset, deterministic quiz grading, weak-topic detection (`< 60%`), and adaptive skill updates into Engine 2.
5. **Engine 4 — Industry Intelligence:** 20 curated fresher/internship JDs parsed via Engine 2 NLP into `job_skills` (`required` vs `preferred`), configurable hybrid ranker (`w_req`, `w_pref`, `w_sem`), explicit eligibility indicator (`eligible` / `stretch`), bookmarks, and manual internal application status tracker (no external auto-submission).

## 4. Non-Functional Requirements
- **Security:** No secrets in frontend or Git; strict CORS in production (dev-only regex in `development`); Pydantic v2 input validation; DB `CHECK` & `UNIQUE` constraints.
- **Reliability:** Graceful degradation when `GEMINI_API_KEY` is unset or rate-limited; deterministic engines remain fully operational.
- **Explainability:** Every recommendation, gap report, adaptive update, and job match persists numeric component breakdowns.
