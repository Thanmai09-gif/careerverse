"""Engine 3 REST router: document upload, RAG chat, MCQ quizzes & adaptive progress."""

from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload

from app.ai.gemini_client import is_gemini_configured
from app.core.database import get_db
from app.core.security import require_roles
from app.models.learning import GeneratedQuiz, LearningSession, UploadedDocument
from app.models.user import User
from app.services.learning_service import (
    delete_user_document,
    evaluate_quiz_attempt,
    generate_quiz_from_document,
    get_learning_progress,
    ingest_uploaded_document,
    rag_chat_query,
)

router = APIRouter()


class RagChatRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    document_id: UUID | None = None
    session_id: UUID | None = None
    top_k: int = Field(default=5, ge=1, le=10)


class QuizGenerateRequest(BaseModel):
    document_id: UUID
    num_questions: int = Field(default=5, ge=1, le=10)
    difficulty: str = Field(default="medium", pattern="^(easy|medium|hard)$")
    skill_id: UUID | None = None
    topic_focus: str | None = None


class QuizSubmitRequest(BaseModel):
    answers: dict[str, int] = Field(min_length=1)


@router.get("/status")
def learning_engine_status(_user: User = Depends(require_roles("student", "admin"))):
    return {
        "gemini_configured": is_gemini_configured(),
        "mode": "ai-tutor" if is_gemini_configured() else "study-excerpts",
    }


@router.post("/documents/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    doc = await ingest_uploaded_document(db, current_user, file)
    return {
        "id": str(doc.id),
        "original_filename": doc.original_filename,
        "file_type": doc.file_type,
        "file_size_bytes": doc.file_size_bytes,
        "page_count": doc.page_count,
        "ingestion_status": doc.ingestion_status,
        "created_at": doc.created_at.isoformat(),
    }


@router.get("/documents")
def list_documents(
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    docs = db.scalars(
        select(UploadedDocument)
        .where(UploadedDocument.user_id == current_user.id)
        .order_by(desc(UploadedDocument.created_at))
    ).all()
    return [
        {
            "id": str(d.id),
            "original_filename": d.original_filename,
            "file_type": d.file_type,
            "file_size_bytes": d.file_size_bytes,
            "page_count": d.page_count,
            "ingestion_status": d.ingestion_status,
            "created_at": d.created_at.isoformat(),
        }
        for d in docs
    ]


@router.delete("/documents/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    doc_id: UUID,
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    delete_user_document(db, current_user, doc_id)
    return None


@router.post("/chat")
def chat_with_documents(
    payload: RagChatRequest,
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    return rag_chat_query(
        db=db,
        user=current_user,
        question=payload.question,
        document_id=payload.document_id,
        session_id=payload.session_id,
        top_k=payload.top_k,
    )


@router.get("/sessions")
def list_chat_sessions(
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(LearningSession)
        .where(LearningSession.user_id == current_user.id)
        .order_by(desc(LearningSession.updated_at))
        .limit(15)
    ).all()
    return [
        {
            "id": str(s.id),
            "title": s.title,
            "document_id": str(s.document_id) if s.document_id else None,
            "message_count": len(s.messages_json or []),
            "messages": s.messages_json,
            "updated_at": s.updated_at.isoformat(),
        }
        for s in rows
    ]


@router.post("/quizzes/generate", status_code=status.HTTP_201_CREATED)
def generate_quiz(
    payload: QuizGenerateRequest,
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    quiz = generate_quiz_from_document(
        db=db,
        user=current_user,
        document_id=payload.document_id,
        num_questions=payload.num_questions,
        difficulty=payload.difficulty,
        skill_id=payload.skill_id,
        topic_focus=payload.topic_focus,
    )
    return {
        "id": str(quiz.id),
        "title": quiz.title,
        "difficulty": quiz.difficulty,
        "question_count": quiz.question_count,
        "generation_model": quiz.generation_model,
        "skill_id": str(quiz.skill_id) if quiz.skill_id else None,
    }


@router.get("/quizzes")
def list_quizzes(
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(GeneratedQuiz)
        .where(GeneratedQuiz.user_id == current_user.id)
        .order_by(desc(GeneratedQuiz.created_at))
    ).all()
    return [
        {
            "id": str(q.id),
            "title": q.title,
            "difficulty": q.difficulty,
            "question_count": q.question_count,
            "generation_model": q.generation_model,
            "skill_id": str(q.skill_id) if q.skill_id else None,
            "created_at": q.created_at.isoformat(),
        }
        for q in rows
    ]


@router.get("/quizzes/{quiz_id}")
def get_quiz_questions(
    quiz_id: UUID,
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    """Fetch quiz questions WITHOUT answer keys prior to submission."""
    quiz = (
        db.scalars(
            select(GeneratedQuiz)
            .options(joinedload(GeneratedQuiz.questions))
            .where(GeneratedQuiz.id == quiz_id, GeneratedQuiz.user_id == current_user.id)
        )
        .unique()
        .first()
    )
    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    return {
        "id": str(quiz.id),
        "title": quiz.title,
        "difficulty": quiz.difficulty,
        "generation_model": quiz.generation_model,
        "questions": [
            {
                "id": str(q.id),
                "question_text": q.question_text,
                "options": q.options_json,
                "topic_tag": q.topic_tag,
                "difficulty": q.difficulty,
                "source_page": q.source_page,
            }
            for q in quiz.questions
        ],
    }


@router.post("/quizzes/{quiz_id}/submit")
def submit_quiz(
    quiz_id: UUID,
    payload: QuizSubmitRequest,
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    return evaluate_quiz_attempt(db, current_user, quiz_id, payload.answers)


@router.get("/progress")
def get_my_learning_progress(
    current_user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    return get_learning_progress(db, current_user)
