# Installation Guide — CareerVerse (macOS & Docker)

## Prerequisites
- Python **3.12** (do not use Python 3.14 — ML/NLP wheels lag)
- Node.js **20+** & npm
- PostgreSQL **16** (`brew install postgresql@16`) OR Docker Desktop
- macOS OpenMP runtime for XGBoost: `brew install libomp`

## Local Setup (Recommended on macOS)
```bash
# 1. Configure environment
cd /Users/gthanmai/Downloads/CareerVerse
cp .env.example .env
cp frontend/.env.example frontend/.env
# Generate a real JWT_SECRET_KEY and place it in .env:
backend/.venv/bin/python -c "import secrets; print(secrets.token_urlsafe(48))"
# Optional (for LLM synthesis in Engine 3): set GEMINI_API_KEY in .env

# 2. Database & OpenMP
brew install postgresql@16 libomp
brew services start postgresql@16
# Create user & DB matching .env DATABASE_URL, then migrate & seed:
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
cd ..
backend/.venv/bin/python ml/pipelines/train_career_models.py
backend/.venv/bin/python ml/pipelines/seed_database.py
backend/.venv/bin/python ml/pipelines/eval_matching.py

# 3. Start Backend (Terminal 1)
cd backend && source .venv/bin/activate
uvicorn app.main:app --reload --port 8000

# 4. Start Frontend (Terminal 2)
cd frontend && npm install && npm run dev
```

Open **`http://localhost:5173`** (Swagger API docs: `http://127.0.0.1:8000/docs`).

## Seeded Demo Accounts
- **Admin Coordinator:** `admin@careerverse.org` / `Admin@CareerVerse2026` *(change before deployment!)*
- **Student:** Register any account via `http://localhost:5173/auth?mode=register`

## Docker Compose Option
```bash
cp .env.example .env   # set JWT_SECRET_KEY
docker compose up --build
```
Frontend: `http://localhost:5173` · Backend API: `http://localhost:8000/docs`
