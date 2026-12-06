"""Component B: Sentence-level Sentence Transformer semantic similarity engine with strict non-equivalence guards."""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import List, Tuple

import numpy as np

from app.config import get_settings
from app.matching.lightweight_tfidf import compute_tfidf_cosine_matrix
from app.schemas.schemas import MissingKeywordItem, SemanticMatchItem
from app.nlp.skill_normalizer import are_non_equivalent_distinct, are_strictly_distinct_unrelated

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _load_sentence_transformer(model_name: str, allow_download: bool):
    """Load SentenceTransformer from local HuggingFace cache first, then download if allowed."""
    if get_settings().low_memory_mode:
        return None, False
    try:
        from sentence_transformers import SentenceTransformer

        try:
            model = SentenceTransformer(model_name, local_files_only=True)
            logger.info("Loaded SentenceTransformer '%s' from local cache.", model_name)
            return model, True
        except Exception:
            if not allow_download:
                return None, False
            model = SentenceTransformer(model_name, local_files_only=False)
            logger.info("Downloaded and loaded SentenceTransformer '%s'.", model_name)
            return model, True
    except Exception as exc:
        logger.warning("SentenceTransformer '%s' unavailable (%s); using char-ngram fallback.", model_name, type(exc).__name__)
        return None, False


def is_embedding_model_ready() -> bool:
    settings = get_settings()
    model, loaded = _load_sentence_transformer(settings.embedding_model, False)
    return loaded and model is not None


def encode_texts(texts: List[str]) -> tuple[np.ndarray, bool]:
    """Encode a list of texts into L2-normalized embeddings, or empty array when unavailable."""
    if not texts:
        return np.zeros((0, 1), dtype=np.float32), False
    settings = get_settings()
    model, loaded = _load_sentence_transformer(settings.embedding_model, settings.allow_model_download)
    if loaded and model is not None:
        embs = model.encode(texts, normalize_embeddings=True)
        return np.asarray(embs, dtype=np.float32), True
    return np.zeros((0, 1), dtype=np.float32), False


def compute_sentence_similarity_matrix(jd_sentences: List[str], resume_sentences: List[str]) -> tuple[np.ndarray, bool]:
    """Compute cosine similarity matrix (len(jd_sentences) x len(resume_sentences))."""
    if not jd_sentences or not resume_sentences:
        return np.zeros((len(jd_sentences), len(resume_sentences)), dtype=np.float32), False

    settings = get_settings()
    model, loaded = _load_sentence_transformer(settings.embedding_model, settings.allow_model_download)
    if loaded and model is not None:
        jd_embs = np.asarray(model.encode(jd_sentences, normalize_embeddings=True), dtype=np.float32)
        res_embs = np.asarray(model.encode(resume_sentences, normalize_embeddings=True), dtype=np.float32)
        mat = np.matmul(jd_embs, res_embs.T)
        return np.clip(mat, 0.0, 1.0), True

    if settings.low_memory_mode:
        sim = compute_tfidf_cosine_matrix(jd_sentences, resume_sentences, analyzer="char_wb", ngram_range=(3, 5))
        return np.clip(sim, 0.0, 1.0), False

    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
    all_texts = jd_sentences + resume_sentences
    mat = vectorizer.fit_transform(all_texts)
    sim = cosine_similarity(mat[: len(jd_sentences)], mat[len(jd_sentences) :])
    return np.clip(sim, 0.0, 1.0), False


def _chunk_text(text: str, words_per_chunk: int = 180) -> List[str]:
    words = text.split()
    if not words:
        return []
    return [" ".join(words[i : i + words_per_chunk]) for i in range(0, len(words), words_per_chunk)][:12]


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    return 0.0 if denom == 0.0 else float(np.dot(a, b) / denom)


def _fallback_similarity_matrix(queries: List[str], candidates: List[str]) -> np.ndarray:
    if get_settings().low_memory_mode:
        return compute_tfidf_cosine_matrix(queries, candidates, analyzer="char_wb", ngram_range=(3, 5))
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
    mat = vectorizer.fit_transform(queries + candidates)
    return cosine_similarity(mat[: len(queries)], mat[len(queries) :])


def compute_semantic_matching(
    resume_text: str,
    jd_text: str,
    resume_terms: List[str],
    missing_items: List[MissingKeywordItem],
    similarity_threshold: float = 0.58,
) -> Tuple[float, List[SemanticMatchItem], List[MissingKeywordItem]]:
    """
    Compute semantic similarity (0..100) and find related resume terms for missing JD keywords
    WITHOUT treating related/similar terms as equivalent or conflating look-alike technologies (Java vs JavaScript).
    """
    settings = get_settings()
    model, loaded = _load_sentence_transformer(settings.embedding_model, settings.allow_model_download)

    resume_chunks = _chunk_text(resume_text)
    jd_chunks = _chunk_text(jd_text)

    semantic_score = 0.0
    if resume_chunks and jd_chunks:
        if loaded and model is not None:
            res_embs = model.encode(resume_chunks, normalize_embeddings=True)
            jd_embs = model.encode(jd_chunks, normalize_embeddings=True)
            sim_matrix = np.matmul(jd_embs, res_embs.T)
            best_per_jd = np.max(sim_matrix, axis=1)
            pooled_sim = _cosine(np.mean(res_embs, axis=0), np.mean(jd_embs, axis=0))
            combined = 0.65 * float(np.mean(best_per_jd)) + 0.35 * pooled_sim
            semantic_score = round(max(0.0, min(1.0, combined)) * 100.0, 2)
        else:
            if settings.low_memory_mode:
                sim = float(
                    compute_tfidf_cosine_matrix(
                        [resume_text[:12000]],
                        [jd_text[:12000]],
                        analyzer="char_wb",
                        ngram_range=(3, 5),
                    )[0, 0]
                )
            else:
                from sklearn.feature_extraction.text import TfidfVectorizer
                from sklearn.metrics.pairwise import cosine_similarity

                vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
                mat = vec.fit_transform([resume_text[:12000], jd_text[:12000]])
                sim = float(cosine_similarity(mat[0:1], mat[1:2])[0][0])
            semantic_score = round(max(0.0, min(1.0, sim)) * 100.0, 2)

    semantic_matches: List[SemanticMatchItem] = []
    updated_missing: List[MissingKeywordItem] = []

    if missing_items and resume_terms:
        missing_terms = [m.keyword for m in missing_items]
        if loaded and model is not None:
            q_embs = model.encode(missing_terms, normalize_embeddings=True)
            c_embs = model.encode(resume_terms, normalize_embeddings=True)
            pair_sims = np.matmul(q_embs, c_embs.T)
        else:
            pair_sims = _fallback_similarity_matrix(missing_terms, resume_terms)

        for idx, item in enumerate(missing_items):
            # Preserve pre-identified domain-related skills (e.g., Flask <-> FastAPI, HTML <-> React)
            if item.closest_semantic_term and item.relation_note:
                semantic_matches.append(
                    SemanticMatchItem(
                        jd_term=item.keyword,
                        resume_term=item.closest_semantic_term,
                        similarity=round((item.semantic_similarity or 0.72) * 100.0, 1),
                        requirement_level=item.requirement_level,
                        relation_type="related_skill",
                        disclaimer=item.relation_note,
                    )
                )
                updated_missing.append(item)
                continue

            if item.negated_in_resume:
                updated_missing.append(item)
                continue

            row = pair_sims[idx]
            sorted_indices = np.argsort(-row)
            chosen_term = None
            chosen_sim = 0.0
            for c_idx in sorted_indices:
                cand_term = resume_terms[int(c_idx)]
                cand_sim = float(row[int(c_idx)])
                if cand_term.lower() == item.keyword.lower():
                    continue
                if are_strictly_distinct_unrelated(item.keyword, cand_term):
                    continue
                chosen_term = cand_term
                chosen_sim = round(cand_sim, 4)
                break

            if chosen_term and chosen_sim >= similarity_threshold:
                disclaimer = (
                    f"{item.keyword} and {chosen_term} are distinct technologies — related only, never equivalent."
                    if are_non_equivalent_distinct(item.keyword, chosen_term)
                    else "Semantically related term only — not proof that the candidate possesses the exact required skill."
                )
                semantic_matches.append(
                    SemanticMatchItem(
                        jd_term=item.keyword,
                        resume_term=chosen_term,
                        similarity=round(chosen_sim * 100.0, 1),
                        requirement_level=item.requirement_level,
                        relation_type="related_skill",
                        disclaimer=disclaimer,
                    )
                )
                updated_missing.append(
                    item.model_copy(
                        update={
                            "closest_semantic_term": chosen_term,
                            "semantic_similarity": chosen_sim,
                            "match_classification": "Related skill",
                            "relation_note": disclaimer,
                        }
                    )
                )
            else:
                updated_missing.append(item)
    else:
        updated_missing = list(missing_items)

    return semantic_score, semantic_matches, updated_missing
