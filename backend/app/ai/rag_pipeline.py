"""RAG document ingestion, chunking, per-user FAISS IndexIDMap2 storage, and retrieval.

Stages implemented cleanly for Engine 3:
1. Text extraction with page/slide references (PyMuPDF for PDF, python-pptx for PPTX, UTF-8 TXT).
2. Whitespace cleaning & normalization.
3. Recursive chunking with overlap (`langchain-text-splitters`).
4. Dense L2-normalized embedding generation (`all-MiniLM-L6-v2`).
5. Per-user persistent FAISS `IndexIDMap2(IndexFlatIP)` supporting exact cosine search & deletion.
"""

from __future__ import annotations

import logging
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np  # noqa: E402
import pymupdf  # noqa: E402
from langchain_text_splitters import RecursiveCharacterTextSplitter  # noqa: E402
from pptx import Presentation  # noqa: E402

# macOS arm64 note: Homebrew `libomp` (used by xgboost/scikit-learn) conflicts
# with the bundled `libomp` inside `faiss-cpu` (OMP Error #15). On Linux/Docker
# with `faiss-cpu` installed, we use FAISS `IndexIDMap2(IndexFlatIP)`; on macOS
# or lean cloud deployments (`VECTOR_BACKEND=numpy`), we persist an exact NumPy
# float32 cosine matrix (mathematically identical to IndexFlatIP).
_vec_pref = os.getenv("VECTOR_BACKEND", "auto").lower()
if _vec_pref == "numpy" or sys.platform == "darwin":
    USE_FAISS = False
else:
    try:
        import faiss  # noqa: E402

        faiss.omp_set_num_threads(1)
        USE_FAISS = True
    except ImportError:
        USE_FAISS = False

from app.ai.embeddings import EMBEDDING_DIM, embed_query, embed_texts  # noqa: E402
from app.core.config import settings  # noqa: E402

logger = logging.getLogger(__name__)

# Calibrated cosine similarity threshold: below this, RAG refuses to hallucinate.
DEFAULT_REFUSAL_THRESHOLD = 0.28


@dataclass(frozen=True)
class PageChunk:
    chunk_index: int
    page_or_slide_num: int
    content: str
    token_count: int


def _clean_text(raw: str) -> str:
    text = raw.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pages(file_path: Path, file_type: str) -> list[tuple[int, str]]:
    """Extract (page_or_slide_number, cleaned_text) pairs from PDF, PPTX, or TXT."""
    pages: list[tuple[int, str]] = []

    if file_type == "pdf":
        with pymupdf.open(file_path) as doc:
            for idx, page in enumerate(doc, start=1):
                cleaned = _clean_text(page.get_text("text"))
                if cleaned:
                    pages.append((idx, cleaned))
    elif file_type == "pptx":
        prs = Presentation(str(file_path))
        for idx, slide in enumerate(prs.slides, start=1):
            parts = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    parts.append(shape.text_frame.text)
            cleaned = _clean_text("\n".join(parts))
            if cleaned:
                pages.append((idx, cleaned))
    elif file_type == "txt":
        raw = file_path.read_text(encoding="utf-8", errors="ignore")
        cleaned = _clean_text(raw)
        if cleaned:
            pages.append((1, cleaned))
    else:
        raise ValueError(f"Unsupported file type: {file_type}")

    return pages


def chunk_pages(
    pages: list[tuple[int, str]],
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
) -> list[PageChunk]:
    """Split extracted pages into overlapping chunks while preserving source page/slide numbers."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    results: list[PageChunk] = []
    running_idx = 0
    for page_num, text in pages:
        for piece in splitter.split_text(text):
            cleaned = piece.strip()
            if len(cleaned) < 20:
                continue
            results.append(
                PageChunk(
                    chunk_index=running_idx,
                    page_or_slide_num=page_num,
                    content=cleaned,
                    token_count=len(cleaned.split()),
                )
            )
            running_idx += 1
    return results


def _user_index_path(user_id: UUID) -> Path:
    base = Path(__file__).resolve().parents[2] / settings.faiss_index_dir
    base.mkdir(parents=True, exist_ok=True)
    ext = ".faiss" if USE_FAISS else ".npz"
    return base / f"user_{user_id}{ext}"


def _load_or_create_index(path: Path):
    if path.exists():
        return faiss.read_index(str(path))
    return faiss.IndexIDMap2(faiss.IndexFlatIP(EMBEDDING_DIM))


def _load_npz_store(path: Path) -> tuple[np.ndarray, np.ndarray]:
    if path.exists():
        data = np.load(path)
        return data["ids"].astype(np.int64), data["vectors"].astype(np.float32)
    return np.zeros((0,), dtype=np.int64), np.zeros((0, EMBEDDING_DIM), dtype=np.float32)


def add_chunks_to_user_index(
    user_id: UUID,
    chunk_texts: list[str],
    vector_ids: list[int],
) -> str:
    """Embed chunk texts and append to the user's persistent vector index."""
    index_path = _user_index_path(user_id)
    vectors = embed_texts(chunk_texts)
    ids = np.asarray(vector_ids, dtype=np.int64)

    if USE_FAISS:
        index = _load_or_create_index(index_path)
        index.add_with_ids(vectors, ids)
        faiss.write_index(index, str(index_path))
    else:
        old_ids, old_vecs = _load_npz_store(index_path)
        new_id_set = set(int(i) for i in ids)
        keep_mask = np.asarray([int(vid) not in new_id_set for vid in old_ids], dtype=bool)
        merged_ids = np.concatenate([old_ids[keep_mask], ids], axis=0)
        merged_vecs = np.concatenate([old_vecs[keep_mask], vectors], axis=0)
        np.savez(index_path, ids=merged_ids, vectors=merged_vecs)

    logger.info("Indexed %d chunks into %s", len(chunk_texts), index_path.name)
    return index_path.name


def remove_vectors_from_user_index(user_id: UUID, vector_ids: list[int]) -> None:
    """Remove deleted document vectors so stale content never leaks into retrieval."""
    if not vector_ids:
        return
    index_path = _user_index_path(user_id)
    if not index_path.exists():
        return
    if USE_FAISS:
        index = faiss.read_index(str(index_path))
        index.remove_ids(np.asarray(vector_ids, dtype=np.int64))
        faiss.write_index(index, str(index_path))
    else:
        old_ids, old_vecs = _load_npz_store(index_path)
        drop_set = set(vector_ids)
        keep_mask = np.asarray([int(vid) not in drop_set for vid in old_ids], dtype=bool)
        np.savez(index_path, ids=old_ids[keep_mask], vectors=old_vecs[keep_mask])


def search_user_index(
    user_id: UUID,
    query: str,
    top_k: int = 5,
) -> list[tuple[int, float]]:
    """Search user's vector index and return [(vector_id, cosine_similarity), ...]."""
    index_path = _user_index_path(user_id)
    if not index_path.exists():
        return []

    q_vec = embed_query(query)
    if USE_FAISS:
        index = faiss.read_index(str(index_path))
        if index.ntotal == 0:
            return []
        k = min(top_k, index.ntotal)
        scores, ids = index.search(q_vec.reshape(1, -1), k)
        return [
            (int(vid), float(score))
            for vid, score in zip(ids[0], scores[0], strict=True)
            if int(vid) != -1
        ]

    stored_ids, stored_vecs = _load_npz_store(index_path)
    if len(stored_ids) == 0:
        return []
    sims = stored_vecs @ q_vec  # Vectors are L2-normalized -> exact cosine similarity.
    k = min(top_k, len(stored_ids))
    top_idx = np.argsort(sims)[::-1][:k]
    return [(int(stored_ids[i]), float(sims[i])) for i in top_idx]
