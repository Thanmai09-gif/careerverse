# CareerVerse Development Log

This log records completed tasks, architectural decisions, bugs caught & fixed, verification results, and known limitations.

## Environment Audit (2026-12-29)
- OS: macOS (Apple Silicon / arm64, Homebrew 6.0.20)
- Selected Python: `/Users/gthanmai/.local/bin/python3.12` (Python 3.12.13; avoided system 3.14.7)
- Node.js: v26.8.1, npm: 11.19.0
- PostgreSQL 16 installed & running via Homebrew (`postgresql@16`)
- OpenMP runtime installed via Homebrew (`libomp`) for XGBoost

## Phases 1–8 Completion Summary
- **Phase 1:** Full architecture blueprint, FR/NFR specs, 25-table ER diagram, formulas & scope guardrails approved.
- **Phase 2:** FastAPI, SQLAlchemy 2.x, Alembic (`0001`), JWT + direct `bcrypt` RBAC, React + Vite + Tailwind auth & profile UI.
- **Phase 3 (Engine 1):** 15 O\*NET-referenced roles, 40 aptitude MCQs, RIASEC questionnaire, 5 technical verification assessments, synthetic 1,800-row ML benchmark (`LogisticRegression` selected: CV Macro-F1 `0.7775`, Test Acc `0.8028`, OvR AUC `0.9894`), K-Means segmentation (`k=2`, sil `0.1412`), `CareerHubPage.tsx`.
- **Phase 4 (Engine 2):** 64-skill ESCO/O\*NET taxonomy with aliases & prerequisites, spaCy `EntityRuler` + boundary-safe regex extractor, dual-track `reported` vs `assessed` scoring (unverified cap `2.0/5`), live JD demand weights, gap prioritization, Recharts Radar & Bar charts, `CompetencyPage.tsx`.
- **Phase 5 (Engine 3):** PDF/PPTX/TXT validated upload (UUID filenames, SHA-256), `pymupdf`/`python-pptx` extraction, recursive overlapping chunking, `all-MiniLM-L6-v2` embeddings, persistent vector search (`faiss.IndexIDMap2` on Linux; exact NumPy cosine matrix on macOS arm64 to eliminate duplicate `libomp.dylib` abort), similarity refusal gate (`< 0.28`), `google-genai` wrapper with transparent extractive fallback, MCQ generation, weak-topic detection, adaptive skill update loop into Engine 2, `LearningStudioPage.tsx`.
- **Phase 6 (Engine 4):** 20 curated fresher/internship JDs parsed via Engine 2 NLP, configurable hybrid matcher (`55/15/30`, real ablation `NDCG@5 = 0.9745` vs semantic-only `0.8667`), bookmarks, manual internal application tracker, `IndustryHubPage.tsx`, `JobDetailPage.tsx`, `AdminPage.tsx`.
- **Phase 7:** Aggregated `/students/me/dashboard` pulling live metrics across all 4 engines, updated `DashboardPage.tsx`/`Layout.tsx`/`App.tsx`, and end-to-end `test_cross_engine_flow.py`.
- **Phase 8:** `backend/Dockerfile`, `frontend/Dockerfile`, updated `docker-compose.yml`, complete docs suite (`docs/*.md`, `data/README.md`, `README.md`).

## Real Engineering Bugs Caught & Fixed (Great Viva Talking Points!)
1. **CORS preflight `400`** when Vite's LAN IP (`192.168.29.55:5173`) was opened instead of `localhost:5173` → fixed with dev-only `allow_origin_regex` and `host: "localhost"`.
2. **macOS XGBoost missing `libomp.dylib`** → installed `brew install libomp` and documented Linux `libgomp1` in `backend/Dockerfile`.
3. **SQLAlchemy 2.x `InvalidRequestError`** on `joinedload` against collections without `.unique()` → caught by integration tests and added `.unique()` across all services/routers.
4. **spaCy tokenizer edge case on `"R."`** → tokenized as single abbreviation token; added case-sensitive boundary regex pass so `"R."` matches while lowercase `"r"`/`"c"` are rejected.
5. **macOS arm64 duplicate `libomp.dylib` abort (`OMP Error #15`)** when `xgboost` and `faiss-cpu` coexist inside FastAPI threads → implemented clean platform-aware vector index (FAISS on Linux/Docker, mathematically identical float32 NumPy cosine matrix on macOS).
6. **RFC `EmailStr` rejection of `.local` domain** → updated seeded admin email from `admin@careerverse.local` to `admin@careerverse.org`.

## Final Verification Results
- `ruff check app tests`: **0 errors**
- `pytest`: **7/7 passed** (including full 4-engine closed-loop test)
- `alembic upgrade head`: **applied `0001` & `0002` cleanly (25 PostgreSQL tables)**
- `seed_database.py`: **64 skills, 15 career roles, 40 aptitude Qs, 5 assessments, 20 JDs**
- `npm run build` (`tsc -b && vite build`): **0 errors**, built in 2.72s

## UI/UX Redesign & Launcher Scripts
- Redesigned the full frontend into a **Raycast-inspired dark obsidian glass aesthetic** (`#07080a` canvas, diagonal crimson/coral light beams, 1px hairline rim highlights, Inter + JetBrains Mono keycaps, dark-themed Recharts).
- Added lightweight 60fps 3D perspective `<TiltCard>` bento cards with cursor-tracking specular sheen (`frontend/src/components/TiltCard.tsx`).
- Added interactive **`⌘K` / `Ctrl+K` Command Palette** (`frontend/src/components/CommandPalette.tsx`) for instant keyboard navigation across all engines and pages.
- Added detached background launcher scripts (`start_careerverse.sh`, `stop_careerverse.sh`) so servers can stay running even after Terminal is closed.
- Verified: `npm run build` (0 errors, 2.73s), `pytest` (7/7 passed, 5.67s), and live visual verification at `http://localhost:5173/` with zero console errors.

## Known Limitations
- Engine 1 supervised ML model uses a clearly labeled synthetic benchmark (`is_synthetic: true`).
- `GEMINI_API_KEY` is currently empty; Engine 3 runs in transparent extractive fallback mode until you paste a Google AI Studio key into `.env`.
- Rotate local `JWT_SECRET_KEY` and seeded admin password before any public deployment.
