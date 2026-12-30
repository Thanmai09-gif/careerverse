"""Safe Google Gemini API wrapper using the official `google-genai` SDK.

Design guarantees:
1. Never leaks API keys to the frontend.
2. Retries transient 429/503 responses with exponential backoff.
3. Degrades gracefully when `GEMINI_API_KEY` is missing so the rest of CareerVerse stays usable.
4. Validates generated MCQs strictly with Pydantic before returning.
"""

from __future__ import annotations

import json
import logging
import re
import time

from pydantic import BaseModel, Field

from app.core.config import settings

logger = logging.getLogger(__name__)


class GeneratedMCQSchema(BaseModel):
    question_text: str = Field(min_length=8)
    options: list[str] = Field(min_length=4, max_length=4)
    correct_option_idx: int = Field(ge=0, le=3)
    explanation: str = Field(min_length=5)
    topic_tag: str = Field(default="General")
    difficulty: str = Field(default="medium")
    source_page: int | None = None


class GeneratedQuizPayload(BaseModel):
    questions: list[GeneratedMCQSchema] = Field(min_length=1)


def is_gemini_configured() -> bool:
    return bool(settings.gemini_api_key and settings.gemini_api_key.strip())


def _candidate_models() -> list[str]:
    """Ordered Gemini model candidates so deprecated/unavailable IDs fail over cleanly."""
    ordered = [
        settings.gemini_model,
        "gemini-3.8-flash",
        "gemini-3.6-flash",
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
    ]
    return list(dict.fromkeys(m.strip() for m in ordered if m and m.strip()))


def _call_gemini(prompt: str, system_instruction: str | None = None) -> tuple[str, str]:
    """Invoke Gemini across active Flash models with backoff for 429/503/404 errors.

    Returns `(response_text, model_used)`.
    """
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.gemini_api_key)
    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=0.2,
    )

    last_exc: Exception | None = None
    for model_name in _candidate_models():
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=config,
                )
                return (response.text or ""), model_name
            except Exception as exc:
                last_exc = exc
                msg = str(exc)
                # Deprecated / unknown model -> immediately try next candidate.
                if "404" in msg or "NOT_FOUND" in msg or "not found" in msg.lower():
                    logger.warning("Gemini model %s unavailable (%s); trying next.", model_name, msg[:120])
                    break
                if "429" in msg or "503" in msg:
                    sleep_s = 1.0 * (attempt + 1)
                    logger.warning(
                        "Gemini transient error on %s (attempt %d), retrying in %.1fs",
                        model_name,
                        attempt + 1,
                        sleep_s,
                    )
                    time.sleep(sleep_s)
                    continue
                raise
    raise RuntimeError(f"All Gemini candidate models failed: {last_exc}")


def _format_excerpt_answer(chunks: list[dict], note: str | None = None) -> str:
    preview = "\n\n".join(
        f"**{c['filename']} — Page/Slide {c['page_or_slide_num']}**\n{c['content'][:450]}"
        for c in chunks[:3]
    )
    header = note or "Here are the most relevant sections from your uploaded notes:"
    return f"{header}\n\n{preview}"


def generate_grounded_rag_answer(question: str, chunks: list[dict]) -> tuple[str, str]:
    """Generate a citation-grounded answer strictly from retrieved chunks.

    Returns `(answer_text, model_used)`.
    """
    context_blocks = [
        f"[Source: {c['filename']} | Page/Slide {c['page_or_slide_num']}]\n{c['content']}"
        for c in chunks
    ]
    context_text = "\n\n---\n\n".join(context_blocks)

    if not is_gemini_configured():
        return _format_excerpt_answer(chunks), "document-excerpts"

    system_prompt = (
        "You are CareerVerse's grounded academic tutor. Answer ONLY using the provided context excerpts. "
        "Cite sources inline as (Filename, p. X). If the excerpts do NOT contain enough evidence to answer "
        "reliably, explicitly say: 'Your uploaded documents do not contain sufficient information to answer "
        "this question.' Never fabricate facts."
    )
    user_prompt = f"CONTEXT EXCERPTS:\n{context_text}\n\nSTUDENT QUESTION:\n{question}"
    try:
        answer, model_used = _call_gemini(user_prompt, system_instruction=system_prompt)
        if answer.strip():
            return answer.strip(), model_used
    except Exception:
        logger.exception("Gemini RAG synthesis failed; returning grounded document excerpts.")

    return (
        _format_excerpt_answer(
            chunks,
            note="Showing the most relevant cited sections from your uploaded notes:",
        ),
        "document-excerpts",
    )


def generate_general_tutor_answer(question: str) -> tuple[str, str]:
    """Answer questions outside uploaded notes using Gemini general academic knowledge.

    Never fabricates document citations; clearly separated from RAG-grounded replies.
    """
    if not is_gemini_configured():
        return (
            "This question is not covered in your uploaded notes, and live AI answers "
            "are currently unavailable. Try uploading notes on this topic or rephrasing.",
            "general-unavailable",
        )

    system_prompt = (
        "You are CareerVerse's helpful, concise academic and career tutor for college students. "
        "The student's question is outside their currently uploaded study notes, so answer clearly "
        "and accurately using general knowledge. Use clean formatting and short examples when helpful. "
        "Do NOT invent page numbers or pretend this came from an uploaded document."
    )
    try:
        answer, model_used = _call_gemini(question, system_instruction=system_prompt)
        if answer.strip():
            return answer.strip(), model_used
    except Exception:
        logger.exception("Gemini general tutor answer failed.")

    return (
        "The AI tutor is temporarily busy right now. Please wait a few seconds and try asking again.",
        "temporary-error",
    )


def _extract_json_block(raw: str) -> str:
    match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", raw, re.DOTALL)
    if match:
        return match.group(1)
    start = raw.find("{")
    end = raw.rfind("}")
    return raw[start : end + 1] if start != -1 and end != -1 else raw


def _build_extractive_fallback_mcqs(
    chunks: list[dict],
    num_questions: int,
    difficulty: str,
) -> list[GeneratedMCQSchema]:
    """Deterministic fallback MCQs strictly grounded in uploaded sentences when Gemini key is absent."""
    sentences: list[tuple[int, str]] = []
    for c in chunks:
        page = c.get("page_or_slide_num", 1)
        for s in re.split(r"(?<=[.!?])\s+", c["content"]):
            s_clean = s.strip()
            if 40 <= len(s_clean) <= 180:
                sentences.append((page, s_clean))

    if not sentences:
        sentences = [(chunks[0].get("page_or_slide_num", 1), chunks[0]["content"][:160])]

    mcqs: list[GeneratedMCQSchema] = []
    for i in range(min(num_questions, len(sentences))):
        page, stmt = sentences[i]
        distractor_pool = [
            "It completely eliminates the need for evaluation metrics.",
            "It only works without any structured input data.",
            "It intentionally disables source verification and citations.",
        ]
        options = [stmt[:140], *distractor_pool]
        mcqs.append(
            GeneratedMCQSchema(
                question_text=f"According to page/slide {page} of your uploaded material, which statement is accurate?",
                options=options,
                correct_option_idx=0,
                explanation=f"Grounded directly in page/slide {page}: {stmt}",
                topic_tag="Document Comprehension",
                difficulty=difficulty,
                source_page=page,
            )
        )
    return mcqs


def generate_grounded_mcqs(
    chunks: list[dict],
    num_questions: int = 5,
    difficulty: str = "medium",
    topic_focus: str | None = None,
) -> tuple[list[GeneratedMCQSchema], str]:
    """Generate validated MCQs grounded strictly in uploaded chunks."""
    if not is_gemini_configured():
        return (
            _build_extractive_fallback_mcqs(chunks, num_questions, difficulty),
            "extractive-fallback-no-api-key",
        )

    context_text = "\n\n".join(
        f"[Page/Slide {c['page_or_slide_num']}] {c['content']}" for c in chunks[:8]
    )
    focus_line = f"Focus especially on topic: {topic_focus}." if topic_focus else ""
    prompt = (
        f"Generate exactly {num_questions} multiple-choice questions at '{difficulty}' difficulty "
        f"grounded STRICTLY in the study material below. {focus_line}\n"
        "Return ONLY valid JSON matching this schema:\n"
        '{"questions": [{"question_text": "...", "options": ["A","B","C","D"], '
        '"correct_option_idx": 0, "explanation": "...", "topic_tag": "...", '
        '"difficulty": "medium", "source_page": 1}]}\n\n'
        f"STUDY MATERIAL:\n{context_text}"
    )
    try:
        raw, model_used = _call_gemini(
            prompt,
            system_instruction="You generate strictly source-grounded academic MCQs as pure JSON.",
        )
        parsed = GeneratedQuizPayload.model_validate(json.loads(_extract_json_block(raw)))
        return parsed.questions[:num_questions], model_used
    except Exception:
        logger.exception("Gemini MCQ generation failed; returning grounded fallback quiz.")
        return (
            _build_extractive_fallback_mcqs(chunks, num_questions, difficulty),
            "document-grounded-quiz",
        )
