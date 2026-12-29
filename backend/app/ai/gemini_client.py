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


def _call_gemini(prompt: str, system_instruction: str | None = None) -> str:
    """Invoke Gemini with simple exponential backoff for transient quota/rate limits."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.gemini_api_key)
    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=0.2,
    )

    last_exc: Exception | None = None
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=settings.gemini_model,
                contents=prompt,
                config=config,
            )
            return response.text or ""
        except Exception as exc:
            last_exc = exc
            if "429" in str(exc) or "503" in str(exc):
                sleep_s = 1.5 * (2**attempt)
                logger.warning(
                    "Gemini transient error (attempt %d), retrying in %.1fs", attempt + 1, sleep_s
                )
                time.sleep(sleep_s)
                continue
            raise
    raise RuntimeError(f"Gemini call failed after retries: {last_exc}")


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
        preview = "\n\n".join(
            f"**{c['filename']} — Page {c['page_or_slide_num']}**\n{c['content'][:420]}"
            for c in chunks[:3]
        )
        answer = f"Here are the most relevant sections from your uploaded notes:\n\n{preview}"
        return answer, "document-excerpts"

    system_prompt = (
        "You are CareerVerse's grounded academic tutor. Answer ONLY using the provided context excerpts. "
        "Cite sources inline as (Filename, p. X). If the excerpts do NOT contain enough evidence to answer "
        "reliably, explicitly say: 'Your uploaded documents do not contain sufficient information to answer "
        "this question.' Never fabricate facts."
    )
    user_prompt = f"CONTEXT EXCERPTS:\n{context_text}\n\nSTUDENT QUESTION:\n{question}"
    answer = _call_gemini(user_prompt, system_instruction=system_prompt)
    return answer.strip(), settings.gemini_model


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
    raw = _call_gemini(
        prompt,
        system_instruction="You generate strictly source-grounded academic MCQs as pure JSON.",
    )
    parsed = GeneratedQuizPayload.model_validate(json.loads(_extract_json_block(raw)))
    return parsed.questions[:num_questions], settings.gemini_model
