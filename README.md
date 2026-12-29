# CareerVerse

**An AI-Powered Career Intelligence and Personalized Competency Development Platform**  
*From Career Discovery to Industry Readiness.*

A complete, modular B.Tech Computer Science & Engineering (Data Science) mini-project connecting **4 intelligent engines** in a continuous closed-loop workflow backed by **PostgreSQL 16, FastAPI, React + TypeScript, Scikit-learn, XGBoost, spaCy, Sentence Transformers, FAISS/NumPy vector search, and Google Gemini API**.

## Implementation Status — All 8 Phases Complete

| Phase | Module | Status |
| :--- | :--- | :--- |
| Phase 1 | Requirement Analysis & Architecture Blueprint | Complete |
| Phase 2 | Environment, PostgreSQL 16, JWT Auth & React Foundation | Complete & Verified |
| Phase 3 | Engine 1 — Career Intelligence (15 roles, Aptitude, RIASEC, ML + K-Means) | Complete & Tested |
| Phase 4 | Engine 2 — Competency & Skill Gaps (64-skill taxonomy, spaCy NLP, Dual-Track, Recharts) | Complete & Tested |
| Phase 5 | Engine 3 — Adaptive AI Learning (PDF/PPTX/TXT RAG, Citations, Refusal Gate, Adaptive Quizzes) | Complete & Tested |
| Phase 6 | Engine 4 — Industry Intelligence (20 JDs, NLP Parse, Hybrid Matcher, Ablation, Tracker) | Complete & Tested |
| Phase 7 | Full Cross-Engine Integration & Live Dashboard | Complete & Tested |
| Phase 8 | Dockerfiles, `docker-compose.yml`, Full Docs & QA | Complete |

## Measured Benchmarks (No Fabricated Metrics)
- **Engine 1 (Synthetic 1,800-row benchmark — pipeline validation only):** Logistic Regression selected (`CV Macro-F1 = 0.7775`, `Test Acc = 0.8028`, `OvR AUC = 0.9894`), outperforming Random Forest (`0.7339`) and XGBoost (`0.7296`).
- **Engine 4 (4 graded personas × 20 curated JDs):** Hybrid `55/15/30` achieves **`NDCG@5 = 0.9745`** vs Semantic-Only **`0.8667`**.
- **Automated Tests:** `pytest` **7/7 passed** (including full 4-engine closed-loop test), `ruff` **0 errors**, React `tsc -b && vite build` **0 errors**.

## Quickstart
See [docs/INSTALLATION_GUIDE.md](docs/INSTALLATION_GUIDE.md).

## Documentation Index
- [SRS](docs/SRS.md)
- [System Architecture](docs/SYSTEM_ARCHITECTURE.md)
- [Database Schema (25 tables)](docs/DATABASE_SCHEMA.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [ML & Retrieval Methodology](docs/ML_METHODOLOGY.md)
- [Dataset Documentation](docs/DATASET_DOCUMENTATION.md)
- [Testing Documentation](docs/TESTING_DOCUMENTATION.md)
- [Installation Guide](docs/INSTALLATION_GUIDE.md)
- [Research Methodology](docs/RESEARCH_METHODOLOGY.md)
- [Development Log](DEVELOPMENT_LOG.md)
