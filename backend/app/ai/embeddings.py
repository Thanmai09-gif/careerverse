"""Shared SentenceTransformer embedding singleton (`all-MiniLM-L6-v2`).

All vectors are L2-normalized so inner product equals exact cosine similarity:
    cos(u, v) = (u · v) / (||u|| ||v||) = u_norm · v_norm
"""

from __future__ import annotations

import logging
from threading import Lock

import numpy as np

logger = logging.getLogger(__name__)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIM = 384

_model = None
_model_lock = Lock()


def get_embedding_model():
    """Lazy-load SentenceTransformer once per process."""
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                from sentence_transformers import SentenceTransformer

                logger.info("Loading embedding model %s on CPU…", MODEL_NAME)
                _model = SentenceTransformer(MODEL_NAME)
    return _model


def embed_texts(texts: list[str]) -> np.ndarray:
    """Return float32 L2-normalized embedding matrix of shape (N, 384)."""
    if not texts:
        return np.zeros((0, EMBEDDING_DIM), dtype=np.float32)
    model = get_embedding_model()
    vecs = model.encode(
        texts,
        batch_size=32,
        normalize_embeddings=True,
        show_progress_bar=False,
        convert_to_numpy=True,
    )
    return np.asarray(vecs, dtype=np.float32)


def embed_query(text: str) -> np.ndarray:
    """Return single L2-normalized 1D float32 embedding vector of length 384."""
    return embed_texts([text])[0]


def cosine_similarity(vec_a: list[float] | np.ndarray, vec_b: list[float] | np.ndarray) -> float:
    """Compute cosine similarity between two embedding vectors clamped to [0, 1]."""
    a = np.asarray(vec_a, dtype=np.float32)
    b = np.asarray(vec_b, dtype=np.float32)
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0:
        return 0.0
    return float(np.clip(np.dot(a, b) / denom, 0.0, 1.0))
