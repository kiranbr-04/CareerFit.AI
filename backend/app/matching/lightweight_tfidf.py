"""Pure-NumPy TF-IDF cosine similarity helper for low-memory environments (avoids importing sklearn/scipy)."""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Dict, List, Sequence, Tuple

import numpy as np

from app.services.text_preprocessor import STOPWORDS

_WORD_RE = re.compile(r"(?u)\b\w\w+\b")


def _extract_ngrams(
    text: str,
    *,
    analyzer: str,
    ngram_range: Tuple[int, int],
    use_stopwords: bool,
) -> Counter[str]:
    lowered = (text or "").lower()
    min_n, max_n = ngram_range
    counts: Counter[str] = Counter()

    if analyzer == "char_wb":
        for word in re.findall(r"\S+", lowered):
            padded = f" {word} "
            length = len(padded)
            for n in range(min_n, max_n + 1):
                if length < n:
                    continue
                for i in range(length - n + 1):
                    counts[padded[i : i + n]] += 1
        return counts

    tokens = _WORD_RE.findall(lowered)
    if use_stopwords:
        tokens = [t for t in tokens if t not in STOPWORDS]
    n_tokens = len(tokens)
    for n in range(min_n, max_n + 1):
        if n_tokens < n:
            continue
        for i in range(n_tokens - n + 1):
            counts[" ".join(tokens[i : i + n])] += 1
    return counts


def compute_tfidf_cosine_matrix(
    queries: Sequence[str],
    candidates: Sequence[str],
    *,
    analyzer: str = "char_wb",
    ngram_range: Tuple[int, int] = (3, 5),
    sublinear_tf: bool = False,
    use_stopwords: bool = False,
) -> np.ndarray:
    """Compute smooth-IDF L2-normalized cosine similarity matrix of shape (len(queries), len(candidates))."""
    n_q = len(queries)
    n_c = len(candidates)
    if n_q == 0 or n_c == 0:
        return np.zeros((n_q, n_c), dtype=np.float32)

    all_docs = list(queries) + list(candidates)
    doc_counts: List[Counter[str]] = [
        _extract_ngrams(
            doc,
            analyzer=analyzer,
            ngram_range=ngram_range,
            use_stopwords=use_stopwords,
        )
        for doc in all_docs
    ]

    df: Counter[str] = Counter()
    for cnt in doc_counts:
        for term in cnt:
            df[term] += 1

    if not df:
        return np.zeros((n_q, n_c), dtype=np.float32)

    vocab: Dict[str, int] = {term: idx for idx, term in enumerate(df.keys())}
    n_docs = len(all_docs)
    idf = np.array(
        [math.log((1.0 + n_docs) / (1.0 + df[term])) + 1.0 for term in vocab],
        dtype=np.float32,
    )

    mat = np.zeros((n_docs, len(vocab)), dtype=np.float32)
    for row_idx, cnt in enumerate(doc_counts):
        if not cnt:
            continue
        for term, tf in cnt.items():
            col_idx = vocab[term]
            tf_val = (1.0 + math.log(tf)) if sublinear_tf else float(tf)
            mat[row_idx, col_idx] = tf_val * idf[col_idx]
        norm = float(np.linalg.norm(mat[row_idx]))
        if norm > 0.0:
            mat[row_idx] /= norm

    q_mat = mat[:n_q]
    c_mat = mat[n_q:]
    return np.clip(np.matmul(q_mat, c_mat.T), 0.0, 1.0)
