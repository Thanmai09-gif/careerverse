# System Architecture — CareerVerse

## Overview
CareerVerse uses a **Modular Monolith** architecture:
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, React Router, Recharts, Axios (`frontend/`).
- **Backend:** FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic (`backend/app/`).
- **Database:** PostgreSQL 16 (25 normalized tables managed by Alembic revisions `0001` & `0002`).
- **AI / ML / NLP / RAG Adapters (`backend/app/ai/`):**
  - `ml_predictor.py`: Loads serialized `career_classifier.joblib`, `career_label_encoder.joblib`, `kmeans_archetypes.joblib`, and `career_metrics.json`.
  - `nlp_extractor.py`: spaCy `EntityRuler` + boundary-safe regex extractor for canonical skills, spans, confidence, and `required`/`preferred` section labels.
  - `embeddings.py`: Lazy-loaded `sentence-transformers/all-MiniLM-L6-v2` (384-dim, L2-normalized).
  - `rag_pipeline.py`: Extraction (`pymupdf`, `python-pptx`, UTF-8 text) → chunking (`langchain-text-splitters`) → persistent vector storage (`faiss.IndexIDMap2(IndexFlatIP)` on Linux/Docker; exact NumPy cosine matrix on macOS arm64 to avoid duplicate OpenMP `libomp.dylib` abort with XGBoost).
  - `gemini_client.py`: Official `google-genai` SDK wrapper with exponential backoff, citation prompts, Pydantic-validated MCQ JSON, and honest extractive fallback when no API key is set.

## Closed-Loop Data Flow
1. Student updates profile, takes Aptitude & RIASEC tests → **Engine 1** ranks 15 career roles and stores `recommendations`.
2. Target role feeds **Engine 2**, which combines `student_skills` + `career_competencies` + active `job_skills` demand to produce prioritized `skill_gap_reports`.
3. Student uploads notes to **Engine 3**, studies via grounded RAG chat, and completes skill-linked adaptive quizzes. Quiz results call `competency_service.apply_adaptive_skill_update`, updating `student_skills` to `verified`.
4. **Engine 2** recalculates lower skill gaps; **Engine 4** re-ranks active JDs using updated verified competencies + dense embeddings.
5. Aggregated dashboard (`/api/v1/students/me/dashboard`) pulls live counts and metrics from all four engines.
