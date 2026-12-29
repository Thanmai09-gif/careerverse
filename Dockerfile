# =====================================================================
# CareerVerse Backend Dockerfile (Free-tier friendly: Hugging Face Spaces / Docker)
# Builds from repository root so backend/, ml/artifacts/, and data/processed/
# are all available cleanly at runtime.
# =====================================================================
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    OMP_NUM_THREADS=1 \
    HF_HOME=/tmp/huggingface

WORKDIR /app

# OpenMP runtime required by XGBoost on Linux.
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Install CPU-only PyTorch first to avoid downloading 2+ GB of unused CUDA wheels.
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r /app/backend/requirements.txt

# Copy backend code, trained ML artifacts, and reference seed data.
COPY backend /app/backend
COPY ml /app/ml
COPY data/processed /app/data/processed

# Non-root writable directories (compatible with Hugging Face Spaces UID 1000).
RUN mkdir -p /app/backend/storage/uploaded_docs /app/backend/storage/faiss_indexes /tmp/huggingface \
    && chmod -R 777 /app/backend/storage /tmp/huggingface

# Pre-download the lightweight MiniLM embedding model (~90 MB) into image cache?
# Kept lazy-loaded on first use for faster container builds; cached in /tmp/huggingface.

WORKDIR /app/backend

# Default port 7860 matches Hugging Face Spaces; override with $PORT on any cloud host.
ENV PORT=7860
EXPOSE 7860

CMD ["sh", "-c", "alembic upgrade head && python /app/ml/pipelines/seed_database.py && uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
