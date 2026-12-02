"""Pydantic validation and grounding checks for structured LLM outputs."""

from __future__ import annotations

import json
import re
from typing import Iterable, Set

from pydantic import ValidationError

from app.database.schemas import LLMAnalysisExplanation
from app.nlp.skill_normalizer import extract_taxonomy_matches


class LLMOutputValidationError(ValueError):
    """Raised when an LLM response fails JSON parsing, Pydantic validation, or grounding checks."""


def validate_and_ground_llm_output(
    raw_json_text: str,
    *,
    allowed_resume_skills: Iterable[str],
    source_resume_text: str,
) -> LLMAnalysisExplanation:
    """
    Parse raw JSON from LLM, validate with Pydantic, and verify that:
    1. Quoted evidence strings appear in the actual resume text (when provided).
    2. No unverified new skills are hallucinated as 'sufficient' matches if absent from resume skills.
    """
    cleaned = (raw_json_text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE | re.DOTALL).strip()

    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise LLMOutputValidationError("LLM did not return valid JSON.") from exc

    try:
        validated = LLMAnalysisExplanation(**payload)
    except ValidationError as exc:
        raise LLMOutputValidationError(f"LLM JSON failed Pydantic schema validation: {exc}") from exc

    allowed_lower: Set[str] = {s.lower() for s in allowed_resume_skills}
    resume_lower = (source_resume_text or "").lower()

    sanitized_notes = []
    for note in validated.ambiguous_requirement_notes:
        quote = note.grounded_evidence_quote
        if quote and quote.strip():
            # Verify quote is grounded in actual resume text
            norm_quote = re.sub(r"\s+", " ", quote.strip().lower())
            norm_resume = re.sub(r"\s+", " ", resume_lower)
            if norm_quote[:40] not in norm_resume:
                quote = None

        # Prevent hallucinating 'sufficient' evidence if mentioned skills aren't in resume
        sufficiency = note.evidence_sufficiency
        if sufficiency == "sufficient":
            claimed_hits = extract_taxonomy_matches(note.interpretation)
            for key in claimed_hits:
                if key not in allowed_lower:
                    sufficiency = "partial"
                    break

        sanitized_notes.append(
            note.model_copy(
                update={
                    "grounded_evidence_quote": quote,
                    "evidence_sufficiency": sufficiency,
                }
            )
        )

    return validated.model_copy(
        update={
            "ambiguous_requirement_notes": sanitized_notes,
            "grounded_in_source_text": True,
        }
    )
