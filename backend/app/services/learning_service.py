"""Engine 3 Service: Validated upload, RAG ingestion/retrieval, chat, MCQs & adaptive updates."""

from __future__ import annotations

import hashlib
import logging
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.ai.gemini_client import (
    generate_grounded_mcqs,
    generate_grounded_rag_answer,
)
from app.ai.rag_pipeline import (
    DEFAULT_REFUSAL_THRESHOLD,
    add_chunks_to_user_index,
    chunk_pages,
    extract_pages,
    remove_vectors_from_user_index,
    search_user_index,
)
from app.core.config import settings
from app.models.learning import (
    DocumentChunk,
    GeneratedQuiz,
    LearningSession,
    QuizAttempt,
    QuizQuestion,
    UploadedDocument,
)
from app.models.user import User
from app.services.competency_service import apply_adaptive_skill_update

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".pdf": "pdf", ".pptx": "pptx", ".txt": "txt"}


def _upload_root() -> Path:
    root = Path(__file__).resolve().parents[2] / settings.upload_dir
    root.mkdir(parents=True, exist_ok=True)
    return root


async def ingest_uploaded_document(db: Session, user: User, upload: UploadFile) -> UploadedDocument:
    """Validate file type/size, store safely with UUID name, chunk, embed, and FAISS index."""
    orig_name = Path(upload.filename or "document.txt").name
    ext = Path(orig_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Allowed formats: PDF, PPTX, TXT.",
        )

    raw_bytes = await upload.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB.",
        )

    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    file_type = ALLOWED_EXTENSIONS[ext]
    stored_name = f"{user.id}_{uuid4().hex}{ext}"
    stored_path = _upload_root() / stored_name
    stored_path.write_bytes(raw_bytes)

    doc = UploadedDocument(
        user_id=user.id,
        original_filename=orig_name,
        storage_path=str(stored_path),
        file_type=file_type,
        file_size_bytes=len(raw_bytes),
        sha256_hash=sha256,
        ingestion_status="processing",
    )
    db.add(doc)
    db.flush()

    try:
        pages = extract_pages(stored_path, file_type)
        chunks = chunk_pages(pages)
        if not chunks:
            doc.ingestion_status = "empty_text"
            doc.page_count = len(pages)
            db.commit()
            db.refresh(doc)
            return doc

        # Allocate monotonic integer IDs per user for FAISS IndexIDMap2.
        max_vid = db.scalar(select(func.coalesce(func.max(DocumentChunk.faiss_vector_id), 0))) or 0
        vector_ids = [int(max_vid) + i + 1 for i in range(len(chunks))]

        index_key = add_chunks_to_user_index(
            user_id=user.id,
            chunk_texts=[c.content for c in chunks],
            vector_ids=vector_ids,
        )

        for chunk, vid in zip(chunks, vector_ids, strict=True):
            db.add(
                DocumentChunk(
                    document_id=doc.id,
                    chunk_index=chunk.chunk_index,
                    page_or_slide_num=chunk.page_or_slide_num,
                    content=chunk.content,
                    token_count=chunk.token_count,
                    faiss_vector_id=vid,
                )
            )

        doc.page_count = len(pages)
        doc.faiss_index_key = index_key
        doc.ingestion_status = "indexed"
        db.commit()
        db.refresh(doc)
        return doc
    except Exception as exc:
        logger.exception("Document ingestion failed for %s", orig_name)
        doc.ingestion_status = "failed"
        db.commit()
        raise HTTPException(status_code=500, detail=f"Failed to process document: {exc}") from exc


def delete_user_document(db: Session, user: User, doc_id: UUID) -> None:
    """Delete document, its chunks, FAISS vectors, and stored file safely."""
    doc = (
        db.scalars(
            select(UploadedDocument)
            .options(joinedload(UploadedDocument.chunks))
            .where(UploadedDocument.id == doc_id, UploadedDocument.user_id == user.id)
        )
        .unique()
        .first()
    )
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found.")

    vector_ids = [c.faiss_vector_id for c in doc.chunks]
    remove_vectors_from_user_index(user.id, vector_ids)

    path = Path(doc.storage_path)
    if path.exists():
        path.unlink(missing_ok=True)

    db.delete(doc)
    db.commit()


def _reindex_missing_chunks_from_db(
    db: Session,
    user: User,
    document_id: UUID | None = None,
) -> bool:
    """Rebuild on-disk vectors from PostgreSQL `document_chunks` after an ephemeral restart."""
    stmt = (
        select(DocumentChunk)
        .join(UploadedDocument, UploadedDocument.id == DocumentChunk.document_id)
        .where(UploadedDocument.user_id == user.id)
        .order_by(DocumentChunk.chunk_index)
    )
    if document_id is not None:
        stmt = stmt.where(DocumentChunk.document_id == document_id)
    db_chunks = list(db.scalars(stmt).all())
    if not db_chunks:
        return False

    try:
        add_chunks_to_user_index(
            user_id=user.id,
            chunk_texts=[c.content for c in db_chunks],
            vector_ids=[int(c.faiss_vector_id) for c in db_chunks],
        )
        return True
    except Exception:
        logger.exception("Failed to rebuild vector index from DB chunks for user %s", user.id)
        return False


def rag_chat_query(
    db: Session,
    user: User,
    question: str,
    document_id: UUID | None = None,
    session_id: UUID | None = None,
    top_k: int = 5,
    threshold: float = DEFAULT_REFUSAL_THRESHOLD,
) -> dict:
    """Retrieve relevant chunks, enforce refusal gate, call Gemini, persist session history."""
    hits = search_user_index(user.id, question, top_k=max(top_k * 2, 8))
    if not hits:
        # Container restart recovery: rebuild vectors from Neon Postgres chunks automatically.
        if _reindex_missing_chunks_from_db(db, user, document_id=document_id):
            hits = search_user_index(user.id, question, top_k=max(top_k * 2, 8))

    if not hits:
        answer = (
            "Your uploaded documents do not contain sufficient information to answer this question. "
            "Please upload a relevant PDF, PPTX, or TXT study file first."
        )
        return {
            "session_id": str(session_id) if session_id else None,
            "answer": answer,
            "grounded": False,
            "refused": True,
            "model_used": "refusal-gate",
            "citations": [],
            "max_similarity": 0.0,
        }

    hit_scores = {vid: score for vid, score in hits}
    stmt = (
        select(DocumentChunk)
        .options(joinedload(DocumentChunk.document))
        .join(UploadedDocument, UploadedDocument.id == DocumentChunk.document_id)
        .where(
            UploadedDocument.user_id == user.id,
            DocumentChunk.faiss_vector_id.in_(list(hit_scores.keys())),
        )
    )
    if document_id is not None:
        stmt = stmt.where(DocumentChunk.document_id == document_id)

    chunks = list(db.scalars(stmt).all())

    # If the user selected an older document whose vectors were lost on container restart,
    # rebuild just that document's vectors from PostgreSQL and search again.
    if not chunks and document_id is not None:
        if _reindex_missing_chunks_from_db(db, user, document_id=document_id):
            hits = search_user_index(user.id, question, top_k=max(top_k * 2, 12))
            hit_scores = {vid: score for vid, score in hits}
            stmt = (
                select(DocumentChunk)
                .options(joinedload(DocumentChunk.document))
                .join(UploadedDocument, UploadedDocument.id == DocumentChunk.document_id)
                .where(
                    UploadedDocument.user_id == user.id,
                    DocumentChunk.document_id == document_id,
                    DocumentChunk.faiss_vector_id.in_(list(hit_scores.keys())),
                )
            )
            chunks = list(db.scalars(stmt).all())
    ranked_chunks = sorted(
        (
            {
                "chunk_id": str(c.id),
                "document_id": str(c.document_id),
                "filename": c.document.original_filename,
                "page_or_slide_num": c.page_or_slide_num,
                "content": c.content,
                "similarity": round(hit_scores[c.faiss_vector_id], 4),
            }
            for c in chunks
        ),
        key=lambda x: x["similarity"],
        reverse=True,
    )[:top_k]

    max_sim = ranked_chunks[0]["similarity"] if ranked_chunks else 0.0
    if not ranked_chunks or max_sim < threshold:
        refused = True
        grounded = False
        model_used = "refusal-gate"
        answer = (
            "Your uploaded documents do not contain sufficient information to answer this question "
            f"(highest retrieval similarity {max_sim:.2f} < threshold {threshold:.2f}). "
            "Try rephrasing or uploading more relevant material."
        )
        citations = []
    else:
        refused = False
        grounded = True
        answer, model_used = generate_grounded_rag_answer(question, ranked_chunks)
        citations = [
            {
                "filename": c["filename"],
                "page_or_slide_num": c["page_or_slide_num"],
                "similarity": c["similarity"],
                "excerpt": c["content"][:220],
            }
            for c in ranked_chunks[:3]
        ]

    # Persist learning session transcript.
    session = None
    if session_id is not None:
        session = db.scalar(
            select(LearningSession).where(
                LearningSession.id == session_id, LearningSession.user_id == user.id
            )
        )
    if session is None:
        session = LearningSession(
            user_id=user.id,
            document_id=document_id,
            title=question[:80],
            messages_json=[],
        )
        db.add(session)
        db.flush()

    msgs = list(session.messages_json or [])
    now_iso = datetime.now(UTC).isoformat()
    msgs.append({"role": "user", "content": question, "timestamp": now_iso})
    msgs.append(
        {
            "role": "assistant",
            "content": answer,
            "citations": citations,
            "model_used": model_used,
            "refused": refused,
            "timestamp": now_iso,
        }
    )
    session.messages_json = msgs
    db.commit()
    db.refresh(session)

    return {
        "session_id": str(session.id),
        "answer": answer,
        "grounded": grounded,
        "refused": refused,
        "model_used": model_used,
        "citations": citations,
        "max_similarity": max_sim,
    }


def generate_quiz_from_document(
    db: Session,
    user: User,
    document_id: UUID,
    num_questions: int = 5,
    difficulty: str = "medium",
    skill_id: UUID | None = None,
    topic_focus: str | None = None,
) -> GeneratedQuiz:
    """Create a grounded quiz persisted in PostgreSQL from a user's uploaded document."""
    doc = (
        db.scalars(
            select(UploadedDocument)
            .options(joinedload(UploadedDocument.chunks))
            .where(UploadedDocument.id == document_id, UploadedDocument.user_id == user.id)
        )
        .unique()
        .first()
    )
    if doc is None:
        raise HTTPException(status_code=404, detail="Uploaded document not found.")
    if not doc.chunks:
        raise HTTPException(status_code=400, detail="Document has no extracted text chunks yet.")

    ordered_chunks = sorted(doc.chunks, key=lambda c: c.chunk_index)
    chunk_dicts = [
        {
            "page_or_slide_num": c.page_or_slide_num,
            "content": c.content,
            "filename": doc.original_filename,
        }
        for c in ordered_chunks[:10]
    ]

    mcqs, model_used = generate_grounded_mcqs(
        chunk_dicts,
        num_questions=num_questions,
        difficulty=difficulty,
        topic_focus=topic_focus,
    )

    quiz = GeneratedQuiz(
        user_id=user.id,
        document_id=doc.id,
        skill_id=skill_id,
        title=f"Quiz: {doc.original_filename[:100]}",
        difficulty=difficulty,
        question_count=len(mcqs),
        generation_model=model_used,
    )
    db.add(quiz)
    db.flush()

    for q in mcqs:
        db.add(
            QuizQuestion(
                quiz_id=quiz.id,
                question_text=q.question_text,
                options_json=q.options,
                correct_option_idx=q.correct_option_idx,
                explanation=q.explanation,
                topic_tag=q.topic_tag,
                difficulty=q.difficulty,
                source_page=q.source_page,
            )
        )
    db.commit()
    db.refresh(quiz)
    return quiz


def evaluate_quiz_attempt(
    db: Session,
    user: User,
    quiz_id: UUID,
    answers: dict[str, int],
) -> dict:
    """Deterministically grade a quiz attempt, flag weak topics, and update Engine 2 skill."""
    quiz = (
        db.scalars(
            select(GeneratedQuiz)
            .options(joinedload(GeneratedQuiz.questions))
            .where(GeneratedQuiz.id == quiz_id, GeneratedQuiz.user_id == user.id)
        )
        .unique()
        .first()
    )
    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz not found.")

    correct = 0
    total = len(quiz.questions)
    topic_stats: dict[str, dict[str, int]] = {}
    diff_stats: dict[str, dict[str, int]] = {}
    feedback_items = []

    for q in quiz.questions:
        qid = str(q.id)
        chosen = answers.get(qid)
        is_ok = chosen is not None and int(chosen) == int(q.correct_option_idx)
        if is_ok:
            correct += 1

        topic_stats.setdefault(q.topic_tag, {"correct": 0, "total": 0})
        topic_stats[q.topic_tag]["total"] += 1
        diff_stats.setdefault(q.difficulty, {"correct": 0, "total": 0})
        diff_stats[q.difficulty]["total"] += 1
        if is_ok:
            topic_stats[q.topic_tag]["correct"] += 1
            diff_stats[q.difficulty]["correct"] += 1

        feedback_items.append(
            {
                "question_id": qid,
                "question_text": q.question_text,
                "selected_option_idx": chosen,
                "correct_option_idx": q.correct_option_idx,
                "is_correct": is_ok,
                "explanation": q.explanation,
                "topic_tag": q.topic_tag,
                "source_page": q.source_page,
            }
        )

    accuracy_pct = round((correct / total) * 100.0, 1) if total else 0.0
    topic_metrics = {
        t: round((v["correct"] / v["total"]) * 100.0, 1) for t, v in topic_stats.items()
    }
    difficulty_metrics = {
        d: round((v["correct"] / v["total"]) * 100.0, 1) for d, v in diff_stats.items()
    }
    weak_topics = [t for t, acc in topic_metrics.items() if acc < 60.0]

    skill_updates = []
    if quiz.skill_id is not None and total > 0:
        upd = apply_adaptive_skill_update(
            db=db,
            user=user,
            skill_id=quiz.skill_id,
            accuracy_ratio=correct / total,
            difficulty=quiz.difficulty,
            source="adaptive_quiz",
            eta=0.35,
        )
        skill_updates.append(upd)

    attempt = QuizAttempt(
        user_id=user.id,
        quiz_id=quiz.id,
        answers_json=answers,
        correct_count=correct,
        total_count=total,
        accuracy_pct=accuracy_pct,
        topic_metrics=topic_metrics,
        difficulty_metrics=difficulty_metrics,
        weak_topics=weak_topics,
        skill_updates_json=skill_updates,
        completed_at=datetime.now(UTC),
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    adaptive_recommendations = []
    if weak_topics:
        adaptive_recommendations.append(
            f"Weak topics detected ({', '.join(weak_topics)}). Review the cited pages in RAG Tutor and re-take a focused quiz."
        )
    else:
        adaptive_recommendations.append(
            "Strong performance! Increase quiz difficulty to 'hard' or verify the next target skill gap."
        )

    return {
        "attempt_id": str(attempt.id),
        "quiz_id": str(quiz.id),
        "correct_count": correct,
        "total_count": total,
        "accuracy_pct": accuracy_pct,
        "topic_metrics": topic_metrics,
        "difficulty_metrics": difficulty_metrics,
        "weak_topics": weak_topics,
        "skill_updates": skill_updates,
        "adaptive_recommendations": adaptive_recommendations,
        "feedback": feedback_items,
    }


def get_learning_progress(db: Session, user: User) -> dict:
    attempts = db.scalars(
        select(QuizAttempt)
        .where(QuizAttempt.user_id == user.id)
        .order_by(desc(QuizAttempt.created_at))
        .limit(20)
    ).all()
    docs_count = (
        db.scalar(
            select(func.count(UploadedDocument.id)).where(UploadedDocument.user_id == user.id)
        )
        or 0
    )
    avg_acc = (
        round(sum(float(a.accuracy_pct) for a in attempts) / len(attempts), 1) if attempts else 0.0
    )
    weak_freq: dict[str, int] = {}
    for a in attempts:
        for t in a.weak_topics or []:
            weak_freq[t] = weak_freq.get(t, 0) + 1
    top_weak = [t for t, _ in sorted(weak_freq.items(), key=lambda x: x[1], reverse=True)[:5]]

    return {
        "documents_uploaded": docs_count,
        "quizzes_completed": len(attempts),
        "average_accuracy_pct": avg_acc,
        "recurring_weak_topics": top_weak,
        "recent_attempts": [
            {
                "id": str(a.id),
                "quiz_id": str(a.quiz_id),
                "accuracy_pct": float(a.accuracy_pct),
                "correct_count": a.correct_count,
                "total_count": a.total_count,
                "weak_topics": a.weak_topics,
                "skill_updates": a.skill_updates_json,
                "completed_at": a.completed_at.isoformat() if a.completed_at else None,
            }
            for a in attempts
        ],
    }
