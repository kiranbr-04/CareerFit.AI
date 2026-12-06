"""Text preprocessing, sentence segmentation with source offsets, spaCy pipeline, and PII/prompt safety."""

from __future__ import annotations

import logging
import re
from functools import lru_cache
from typing import List, Optional

logger = logging.getLogger(__name__)

EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_REGEX = re.compile(r"(?:(?:\+?\d{1,3}[\s\-.]?)?(?:\(?\d{3}\)?[\s\-.]?)\d{3}[\s\-.]?\d{4})")
URL_REGEX = re.compile(r"https?://[^\s,;|]+", re.IGNORECASE)

STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "then", "else", "when", "where", "while",
    "of", "in", "on", "at", "to", "for", "from", "by", "with", "about", "as", "into",
    "like", "through", "after", "over", "between", "out", "against", "during", "without",
    "before", "under", "around", "among", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "having", "do", "does", "did", "doing", "will", "would", "shall",
    "should", "can", "could", "may", "might", "must", "this", "that", "these", "those",
    "i", "me", "my", "we", "our", "you", "your", "he", "she", "it", "they", "them", "their",
    "what", "which", "who", "whom", "whose", "all", "any", "both", "each", "few", "more",
    "most", "other", "some", "such", "no", "nor", "not", "only", "own", "same", "so",
    "than", "too", "very", "just", "also", "well", "etc", "including", "using", "use",
    "used", "work", "working", "experience", "experiences", "years", "year", "role", "job",
    "team", "teams", "ability", "strong", "skills", "skill", "knowledge", "understanding",
    "requirements", "requirement", "responsibilities", "responsibility", "preferred",
    "required", "plus", "bonus", "candidate", "candidates", "looking", "seeking", "join",
    "company", "position", "opportunity", "build", "building", "develop", "developing",
    "design", "designing", "maintain", "maintaining", "ensure", "ensuring", "support",
    "supporting", "related", "equivalent", "field", "degree", "excellent", "good", "great",
    "high", "new", "across", "within", "based", "help", "make", "need", "needs", "want",
}

INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"system\s*prompt", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(?:a|an)\s+", re.IGNORECASE),
    re.compile(r"override\s+(?:scoring|score|instructions)", re.IGNORECASE),
)


@lru_cache(maxsize=1)
def get_spacy_nlp(model_name: str = "en_core_web_sm"):
    """Load spaCy NLP pipeline, falling back to blank English pipeline if model is unavailable."""
    from app.config import get_settings

    if get_settings().low_memory_mode:
        return None, False
    try:
        import spacy

        try:
            nlp = spacy.load(model_name)
            logger.info("Loaded spaCy model '%s'.", model_name)
            return nlp, True
        except OSError:
            logger.warning("spaCy model '%s' not installed; using spacy.blank('en').", model_name)
            nlp = spacy.blank("en")
            if "sentencizer" not in nlp.pipe_names:
                nlp.add_pipe("sentencizer")
            return nlp, False
    except Exception as exc:
        logger.warning("Failed to initialize spaCy (%s); using regex fallback.", type(exc).__name__)
        return None, False


def clean_text(text: str) -> str:
    """Normalize whitespace and control characters while keeping line breaks for section detection."""
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    cleaned_lines: List[str] = []
    blank_count = 0
    for line in lines:
        if not line:
            blank_count += 1
            if blank_count <= 1:
                cleaned_lines.append("")
        else:
            blank_count = 0
            cleaned_lines.append(line)
    return "\n".join(cleaned_lines).strip()


def split_into_sentences(text: str) -> List[str]:
    """Split text into clean, evidence-ready sentences while preserving bullets and decimals."""
    if not text or not text.strip():
        return []
    sentences: List[str] = []
    for raw_line in text.splitlines():
        line = re.sub(r"^[•\-\*\u2022\u25cf]+\s*", "", raw_line).strip()
        if not line:
            continue
        # Split on sentence punctuation followed by whitespace + uppercase/digit, avoiding abbreviations like B.S. / Node.js
        parts = re.split(r"(?<=[!?;])\s+|(?<=\.)\s+(?=[A-Z0-9])", line)
        for part in parts:
            s = part.strip()
            if len(s) >= 4:
                sentences.append(s)
    return sentences


def tokenize_meaningful(text: str) -> List[str]:
    """Extract normalized non-stopword alphanumeric tokens preserving tech symbols like c++, c#, .net."""
    if not text:
        return []
    raw_tokens = re.findall(r"[A-Za-z0-9][A-Za-z0-9.+#/-]*", text.lower())
    result: List[str] = []
    for tok in raw_tokens:
        tok = tok.strip(".,;:/()-")
        if len(tok) < 2 and tok not in {"c", "r"}:
            continue
        if tok in STOPWORDS or tok.isdigit():
            continue
        result.append(tok)
    return result


def extract_spacy_noun_phrases_and_entities(text: str, model_name: str = "en_core_web_sm") -> dict:
    """Extract named entities and noun chunks using spaCy when available."""
    nlp, has_full_model = get_spacy_nlp(model_name)
    if nlp is None:
        return {"entities": [], "noun_phrases": [], "has_full_model": False}

    doc = nlp(text[:50000])
    entities = []
    if has_full_model:
        for ent in doc.ents:
            entities.append({"text": ent.text.strip(), "label": ent.label_})

    noun_phrases = []
    if has_full_model and doc.has_annotation("DEP"):
        for chunk in doc.noun_chunks:
            phrase = re.sub(r"\s+", " ", chunk.text.strip())
            if 2 <= len(phrase) <= 50 and phrase.lower() not in STOPWORDS:
                noun_phrases.append(phrase)

    return {
        "entities": entities,
        "noun_phrases": list(dict.fromkeys(noun_phrases)),
        "has_full_model": has_full_model,
    }


def extract_years_of_experience_mentions(text: str) -> Optional[float]:
    """Extract explicit years-of-experience requirement from text (e.g. '3+ years', '2-4 years')."""
    if not text:
        return None
    patterns = [
        r"(\d+(?:\.\d+)?)\s*\+\s*(?:years?|yrs?)(?:\s+of)?(?:\s+[A-Za-z0-9+/&-]+){0,4}\s+experience",
        r"(?:minimum|at\s+least|min\.?)\s+(\d+(?:\.\d+)?)\s*(?:\+)?\s*(?:years?|yrs?)",
        r"(\d+(?:\.\d+)?)\s*[-–to]+\s*(\d+(?:\.\d+)?)\s*(?:years?|yrs?)(?:\s+of)?(?:\s+[A-Za-z0-9+/&-]+){0,4}\s+experience",
        r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)(?:\s+of)?(?:\s+[A-Za-z0-9+/&-]+){0,4}\s+experience",
        r"experience\s*[:\-]\s*(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)",
    ]
    found_values: List[float] = []
    for pat in patterns:
        for match in re.finditer(pat, text, flags=re.IGNORECASE):
            try:
                val = float(match.group(1))
                if 0 < val <= 35:
                    found_values.append(val)
            except (ValueError, IndexError):
                continue
    return min(found_values) if found_values else None


def sanitize_filename(filename: str) -> str:
    base = filename.replace("\\", "/").split("/")[-1].strip()
    cleaned = re.sub(r"[^A-Za-z0-9._\- ]+", "_", base)
    return cleaned[:180] or "resume"


def mask_email(email: str) -> str:
    local, _, domain = email.partition("@")
    if not domain:
        return "[REDACTED_EMAIL]"
    visible_local = local[0] if local else "*"
    domain_parts = domain.split(".")
    domain_head = domain_parts[0]
    masked_head = (domain_head[0] if domain_head else "*") + "***"
    suffix = ".".join(domain_parts[1:])
    return f"{visible_local}***@{masked_head}.{suffix}" if suffix else f"{visible_local}***@{masked_head}"


def mask_candidate_name(name: Optional[str]) -> Optional[str]:
    if not name or not name.strip():
        return None
    parts = [p for p in re.split(r"\s+", name.strip()) if p]
    if len(parts) == 1:
        return parts[0][0] + "***"
    return f"{parts[0]} {parts[-1][0]}."


def redact_pii_from_text(text: str) -> str:
    redacted = EMAIL_REGEX.sub(lambda m: mask_email(m.group(0)), text)
    redacted = PHONE_REGEX.sub("[REDACTED_PHONE]", redacted)
    return redacted


def extract_masked_contact_info(text: str) -> dict:
    email_match = EMAIL_REGEX.search(text)
    phone_match = PHONE_REGEX.search(text)
    links = [m.group(0) for m in URL_REGEX.finditer(text)]
    return {
        "email_masked": mask_email(email_match.group(0)) if email_match else None,
        "phone_detected": bool(phone_match),
        "links": list(dict.fromkeys(links[:5])),
    }


def sanitize_untrusted_for_llm(text: str, max_chars: int = 3500) -> str:
    """Neutralize prompt-injection phrasing before wrapping untrusted document text for LLM."""
    truncated = (text or "")[:max_chars]
    for pat in INJECTION_PATTERNS:
        truncated = pat.sub("[FILTERED_DIRECTIVE]", truncated)
    return truncated
