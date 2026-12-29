"""Engine 3 ORM models: uploaded docs, chunks, RAG chat sessions, quizzes, and attempts."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin


class UploadedDocument(Base, TimestampMixin):
    """Metadata for a user-uploaded PDF/PPTX/TXT study document (file lives on disk)."""

    __tablename__ = "uploaded_documents"
    __table_args__ = (
        CheckConstraint("file_type IN ('pdf', 'pptx', 'txt')", name="ck_doc_file_type"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_type: Mapped[str] = mapped_column(String(10), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ingestion_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    faiss_index_key: Mapped[str | None] = mapped_column(String(120), nullable=True)

    chunks: Mapped[list["DocumentChunk"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
    )


class DocumentChunk(Base, TimestampMixin):
    """Text chunk mapped to its source page/slide and FAISS vector ID."""

    __tablename__ = "document_chunks"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    document_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("uploaded_documents.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    page_or_slide_num: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    faiss_vector_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False)

    document: Mapped["UploadedDocument"] = relationship(back_populates="chunks")


class LearningSession(Base, TimestampMixin):
    """RAG conversational learning session with message history and citations."""

    __tablename__ = "learning_sessions"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    document_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("uploaded_documents.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(200), default="Study Session", nullable=False)
    messages_json: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)


class GeneratedQuiz(Base, TimestampMixin):
    """Document-grounded quiz generated for a student and optional skill."""

    __tablename__ = "generated_quizzes"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    document_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("uploaded_documents.id", ondelete="SET NULL"),
        nullable=True,
    )
    skill_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        ForeignKey("skills.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(200), default="Adaptive Quiz", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    question_count: Mapped[int] = mapped_column(Integer, nullable=False)
    generation_model: Mapped[str] = mapped_column(String(80), nullable=False)

    questions: Mapped[list["QuizQuestion"]] = relationship(
        back_populates="quiz",
        cascade="all, delete-orphan",
    )


class QuizQuestion(Base, TimestampMixin):
    """Multiple-choice question grounded in uploaded document chunks."""

    __tablename__ = "quiz_questions"
    __table_args__ = (
        CheckConstraint("correct_option_idx BETWEEN 0 AND 3", name="ck_quiz_q_correct_idx"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    quiz_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("generated_quizzes.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    options_json: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    correct_option_idx: Mapped[int] = mapped_column(Integer, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    topic_tag: Mapped[str] = mapped_column(String(120), default="General", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    source_page: Mapped[int | None] = mapped_column(Integer, nullable=True)

    quiz: Mapped["GeneratedQuiz"] = relationship(back_populates="questions")


class QuizAttempt(Base, TimestampMixin):
    """Evaluated quiz submission driving weak-topic detection & competency updates."""

    __tablename__ = "quiz_attempts"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    quiz_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("generated_quizzes.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    answers_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    accuracy_pct: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    topic_metrics: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    difficulty_metrics: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    weak_topics: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    skill_updates_json: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
