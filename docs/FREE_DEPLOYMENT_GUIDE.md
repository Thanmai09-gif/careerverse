# Free & Safe Deployment Guide — CareerVerse

Why this specific stack instead of putting everything on Render Free?
- **Render Free** only gives **512 MB RAM** (PyTorch + Sentence Transformers + XGBoost will crash with Out-Of-Memory) and expires free Postgres databases after **30 days**.
- This **100% free student stack** avoids both traps:

| Layer | Platform (Free Tier) | Why It Fits |
| :--- | :--- | :--- |
| **Database** | **Neon** (`neon.tech`) | 1 GB serverless PostgreSQL 16; **never paused or deleted** for inactivity |
| **Backend + AI** | **Hugging Face Spaces** (`Docker` SDK, CPU Basic) | Generous RAM for PyTorch + `all-MiniLM-L6-v2` + XGBoost + spaCy + FAISS |
| **Frontend** | **Vercel** (`vercel.com`, Hobby Free) | Fast global HTTPS hosting for React + Vite SPA |
| **Source Code** | **GitHub** (keep repo **private** if you prefer) | Connects cleanly to Vercel |

---

## Step 1 — Push Safe Code to GitHub (Zero Secrets!)

First, check that `.env`, `backend/.venv/`, `frontend/node_modules/`, and `backend/storage/` are ignored by `.gitignore`:
```bash
cd /Users/gthanmai/Downloads/CareerVerse
git init
git add .
git status   # DOUBLE-CHECK `.env` and `frontend/.env` are NOT listed!
git commit -m "Initial CareerVerse production-ready commit"
```
Create a repository on GitHub (e.g., `careerverse`) and push:
```bash
git remote add origin https://github.com/<your-username>/careerverse.git
git branch -M main
git push -u origin main
```

---

## Step 2 — Create Free PostgreSQL on Neon (`neon.tech`)
1. Sign up free at **https://neon.tech** (no credit card required).
2. Click **New Project** → name it `careerverse` → choose nearest region (e.g., Singapore `ap-southeast-1`).
3. Copy the **Connection String** (looks like `postgresql://neondb_owner:...@ep-xxx.neon.tech/neondb?sslmode=require`).
   - CareerVerse's `config.py` automatically converts `postgresql://` → `postgresql+psycopg://` for you!

---

## Step 3 — Deploy Backend on Hugging Face Spaces (Free Docker)
1. Sign up free at **https://huggingface.co** → **New Space**.
2. Name: `careerverse-api` · SDK: **Docker** · Hardware: **CPU basic (Free)**.
3. Inside Space **Settings → Variables and secrets**, add these **Secrets** (never commit them!):
   - `APP_ENV` = `production`
   - `DEBUG` = `false`
   - `DATABASE_URL` = *(paste your Neon connection string)*
   - `JWT_SECRET_KEY` = *(generate a brand-new key locally with: `backend/.venv/bin/python -c "import secrets; print(secrets.token_urlsafe(48))"`)*
   - `ADMIN_EMAIL` = `admin@careerverse.org` *(or your email)*
   - `ADMIN_PASSWORD` = *(strong unique password!)*
   - `ALLOWED_ORIGINS` = `https://<your-vercel-app>.vercel.app` *(update right after Step 4)*
   - `GEMINI_API_KEY` = *(optional — paste a Google AI Studio free key for LLM synthesis)*
4. Add this 4-line YAML header to the very top of `README.md` (required by Hugging Face Spaces so it launches our `Dockerfile` on port `7860`), commit it, and push to your HF Space Git remote:
   ```yaml
   ---
   title: CareerVerse API
   sdk: docker
   app_port: 7860
   ---
   ```
   ```bash
   git remote add space https://huggingface.co/spaces/<your-hf-username>/careerverse-api
   git push space main
   ```
   *(When prompted for password, use a Hugging Face **Write Access Token** from HF Settings → Access Tokens, not your account password.)*
5. Once status turns **Running**, note your backend URL:
   `https://<your-hf-username>-careerverse-api.hf.space/api/v1/health`
   (Should return `{"status":"ok","database":"connected",...}`.)

---

## Step 4 — Deploy Frontend on Vercel (`vercel.com`)
1. Sign up free at **https://vercel.com** (Hobby — free for non-commercial student projects).
2. Click **Add New → Project** → import your GitHub `careerverse` repo.
3. Configure:
   - **Root Directory:** `frontend`
   - **Framework Preset:** Vite
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
4. Add **Environment Variable**:
   - `VITE_API_BASE_URL` = `https://<your-hf-username>-careerverse-api.hf.space/api/v1`
5. Click **Deploy**. (`frontend/vercel.json` is already configured so refreshing routes like `/dashboard` or `/career` never gives 404!)
6. Copy your live Vercel URL (e.g., `https://careerverse-xyz.vercel.app`) and update `ALLOWED_ORIGINS` in your Hugging Face Space secrets (Step 3) to match it **exactly** (no trailing slash!).

---

## Important Security & Free-Tier Notes
- **Never commit `.env` or paste real keys into frontend code.**
- **Ephemeral files on free Spaces:** User accounts, profiles, scores, gaps, quizzes, and applications are permanently stored in **Neon Postgres**, while uploaded PDF/PPTX files stored on container disk reset if the Space rebuilds or restarts.
- **Cold starts:** Both Neon and free HF Spaces may wake up in a few seconds after idle periods—visit the URL 2 minutes before presenting to your guide!
- **Rotate local dev secrets:** Since you tested locally earlier, always generate a **fresh** `JWT_SECRET_KEY` and `ADMIN_PASSWORD` for cloud deployment.
