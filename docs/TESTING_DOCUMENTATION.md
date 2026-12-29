# Testing Documentation — CareerVerse

## Automated Verification Summary
| Suite | Command | Result |
| :--- | :--- | :--- |
| Backend lint | `cd backend && .venv/bin/ruff check app tests` | **0 errors** |
| Backend API & closed-loop tests | `cd backend && .venv/bin/pytest` | **7/7 passed** (5.38s) |
| Alembic DB migrations | `cd backend && .venv/bin/alembic upgrade head` | **Applied `0001` & `0002` cleanly to PostgreSQL 16** |
| ML pipeline & evaluation | `ml/pipelines/train_career_models.py` & `eval_matching.py` | **Artifacts & metrics generated** |
| Frontend TypeScript + Vite build | `cd frontend && npm run build` | **0 errors**, built in 2.72s |

## Test Coverage Breakdown
- `backend/tests/test_auth.py` (6 tests): `/health` ping, registration/normalization/duplicate 409, wrong password 401, JWT `/auth/me`, missing/invalid JWT 401, student→admin RBAC 403, CORS preflight 200, profile update + deduplication + GPA `CHECK`/422 validation.
- `backend/tests/test_cross_engine_flow.py` (1 comprehensive E2E test):
  1. Engine 1: aptitude bank hides answer keys, grading, RIASEC save, ML-blended recommendations.
  2. Engine 2: NLP extraction handles `C++`, `Python`, `FastAPI`, `PostgreSQL`, and `R.` while rejecting lowercase `c`/`r`; self-report `5.0` stays `unverified` and capped at `2.0` in gap analysis.
  3. Engine 3: `.txt` upload → chunking → vector index → grounded RAG answer with citations → out-of-scope refusal gate → quiz generation (no answer key leaked) → quiz grading updates Engine 2 SQL from `unverified (2.0)` to **`verified (> 2.0)`** → safe document deletion.
  4. Engine 4: hybrid ranking, bookmark toggle, manual application tracker.
  5. Dashboard aggregation across all 4 engines + Admin analytics RBAC.

## Note on Warnings
Test output shows benign SWIG/FAISS `DeprecationWarning` messages when `faiss` is imported on Python 3.12 (`SwigPyPacked`, `swigvarlink`). They do not affect correctness.
