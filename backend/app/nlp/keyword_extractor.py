"""Hybrid keyword extraction using KeyBERT, spaCy noun phrases/entities, and custom dictionary."""

from __future__ import annotations

import logging
import re
from functools import lru_cache
from typing import Dict, List

from app.config import get_settings
from app.nlp.skill_normalizer import normalize_term
from app.services.text_preprocessor import (
    STOPWORDS,
    extract_spacy_noun_phrases_and_entities,
    tokenize_meaningful,
)

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _get_keybert_model(embedding_model_name: str, allow_download: bool):
    """Initialize KeyBERT backed by the local SentenceTransformer model when available."""
    if get_settings().low_memory_mode:
        return None, False
    try:
        from keybert import KeyBERT
        from sentence_transformers import SentenceTransformer

        try:
            st_model = SentenceTransformer(embedding_model_name, local_files_only=True)
        except Exception:
            if not allow_download:
                return None, False
            st_model = SentenceTransformer(embedding_model_name, local_files_only=False)

        kw_model = KeyBERT(model=st_model)
        logger.info("Initialized KeyBERT with '%s'.", embedding_model_name)
        return kw_model, True
    except Exception as exc:
        logger.warning("KeyBERT unavailable (%s); falling back to spaCy/TF-IDF phrases.", type(exc).__name__)
        return None, False


def extract_hybrid_keywords(text: str, existing_canonical_keys: set[str], max_keywords: int = 25) -> dict:
    """
    Extract domain keywords and keyphrases combining:
    1. KeyBERT semantic keyphrase extraction
    2. spaCy noun phrases and named entities
    3. Token frequency fallback
    """
    settings = get_settings()
    spacy_data = extract_spacy_noun_phrases_and_entities(text, settings.spacy_model)

    candidates: List[str] = []
    seen_lower: set[str] = set(existing_canonical_keys)

    # 1. KeyBERT extraction (1-3 word phrases)
    kw_model, keybert_used = _get_keybert_model(settings.embedding_model, settings.allow_model_download)
    keybert_phrases: List[str] = []
    if kw_model is not None and len(text.split()) >= 8:
        try:
            raw_kws = kw_model.extract_keywords(
                text[:15000],
                keyphrase_ngram_range=(1, 3),
                stop_words="english",
                use_mmr=True,
                diversity=0.5,
                top_n=20,
            )
            keybert_phrases = [kw for kw, score in raw_kws if score >= 0.22]
        except Exception as exc:
            logger.warning("KeyBERT extraction failed (%s).", type(exc).__name__)

    for raw_phrase in [*keybert_phrases, *spacy_data.get("noun_phrases", [])]:
        norm, cat, _sub = normalize_term(raw_phrase, context_text=text[:600])
        nl = norm.lower()
        if not nl or nl in seen_lower:
            continue
        words = norm.split()
        if not (1 <= len(words) <= 3 and len(norm) >= 3 and re.search(r"[A-Za-z]", norm)):
            continue
        if nl in STOPWORDS or nl in {
            "the role", "our team", "your resume", "the company", "this position",
            "job description", "work experience", "required qualifications", "preferred qualifications",
        }:
            continue
        seen_lower.add(nl)
        candidates.append(norm)
        if len(candidates) >= max_keywords:
            break

    # Token frequency fallback if sparse
    if len(candidates) < 5:
        freq: Dict[str, int] = {}
        for tok in tokenize_meaningful(text):
            norm, _, _ = normalize_term(tok)
            nl = norm.lower()
            if nl in seen_lower or len(nl) < 3:
                continue
            freq[norm] = freq.get(norm, 0) + 1
        ranked = sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))
        for term, _count in ranked:
            if term.lower() not in seen_lower:
                seen_lower.add(term.lower())
                candidates.append(term)
            if len(candidates) >= max_keywords:
                break

    return {
        "domain_keywords": candidates,
        "keybert_phrases": keybert_phrases,
        "keybert_used": keybert_used,
        "spacy_entities": spacy_data.get("entities", []),
        "spacy_full_model_used": spacy_data.get("has_full_model", False),
    }
