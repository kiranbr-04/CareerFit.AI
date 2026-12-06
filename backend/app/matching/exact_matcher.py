"""Component A: Phrase-aware exact and normalized keyword matching with context & evidence verification."""

from __future__ import annotations

from typing import Dict, List, Set

from app.config import get_settings
from app.matching.lightweight_tfidf import compute_tfidf_cosine_matrix
from app.schemas.schemas import MatchedKeywordItem, MissingKeywordItem, SkillCategoryComparison
from app.nlp.context_analyzer import classify_sentence_context
from app.nlp.skill_extractor import find_evidence_sentence
from app.nlp.skill_normalizer import compile_phrase_pattern, get_related_skills, normalize_term

SKILL_CATEGORY_GROUPS = [
    ("programming_language", "Programming Languages"),
    ("framework_library", "Frameworks & Libraries"),
    ("database", "Databases"),
    ("cloud_technology", "Cloud Technologies"),
    ("development_tool", "Development Tools"),
    ("ml_ai_concept", "ML & AI Concepts"),
    ("soft_skill", "Soft Skills"),
]


def compute_tfidf_similarity(resume_text: str, jd_text: str) -> float:
    """Compute TF-IDF n-gram cosine similarity (0..100) between resume and job description."""
    if not resume_text.strip() or not jd_text.strip():
        return 0.0
    if get_settings().low_memory_mode:
        sim = compute_tfidf_cosine_matrix(
            [resume_text],
            [jd_text],
            analyzer="word",
            ngram_range=(1, 2),
            sublinear_tf=True,
            use_stopwords=True,
        )
        return round(float(sim[0, 0]) * 100.0, 2)
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
            max_features=5000,
        )
        matrix = vectorizer.fit_transform([resume_text, jd_text])
        score = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
        return round(max(0.0, min(1.0, score)) * 100.0, 2)
    except ValueError:
        return 0.0


def _term_present_verbatim(text: str, term: str) -> bool:
    if not text or not term:
        return False
    return bool(compile_phrase_pattern(term, case_sensitive=False).search(text))


def _count_phrase_frequency(text: str, terms: List[str]) -> int:
    if not text or not terms:
        return 0
    spans: set[tuple[int, int]] = set()
    for t in terms:
        if not t:
            continue
        pat = compile_phrase_pattern(t, case_sensitive=False)
        for m in pat.finditer(text):
            spans.add((m.start(), m.end()))
    return len(spans)


def _find_evidence_with_section(parsed_resume: dict, terms: List[str]) -> tuple[str | None, str | None, str, bool]:
    """
    Locate the strongest sentence mentioning any of the terms along with its section,
    context classification, and whether ALL occurrences were negated.
    """
    sentence_locs = parsed_resume.get("sentence_locations", [])
    best_sentence = None
    best_section = None
    best_class = "Skills-section mention"
    best_rank = -1
    saw_non_negated = False
    saw_negated = False
    negated_sentence = None
    negated_section = None

    section_priority = {
        "experience": 6,
        "internships": 5,
        "projects": 4,
        "summary": 3,
        "certifications": 2,
        "education": 2,
        "skills": 1,
        "header": 0,
        "other": 0,
    }

    for loc in sentence_locs:
        sent = loc.get("text", "")
        sec = loc.get("section_type", "other")
        for term in terms:
            if compile_phrase_pattern(term, case_sensitive=False).search(sent):
                ctx = classify_sentence_context(sent, sec)
                if ctx["is_negated"]:
                    saw_negated = True
                    negated_sentence = sent[:220] + ("..." if len(sent) > 220 else "")
                    negated_section = sec
                    break

                saw_non_negated = True
                rank = section_priority.get(sec, 0)
                if ctx["evidence_classification"] == "Learning or interest":
                    rank = min(rank, 1)
                if rank >= best_rank:
                    best_rank = rank
                    best_sentence = sent[:220] + ("..." if len(sent) > 220 else "")
                    best_section = sec
                    best_class = str(ctx["evidence_classification"])
                break

    if saw_negated and not saw_non_negated:
        return negated_sentence, negated_section, "Negated mention", True

    if best_sentence is None:
        fallback = find_evidence_sentence(parsed_resume.get("raw_text", ""), terms)
        return fallback, None, "Unclear evidence", False
    return best_sentence, best_section, best_class, False


def _determine_keyword_match_classification(match_type: str, ev_class: str) -> str:
    if ev_class in {"Skills-section mention", "Learning or interest", "Unclear evidence", "Negated mention"}:
        return "Mentioned but insufficient evidence"
    if match_type == "exact":
        return "Exact match"
    return "Equivalent skill"


def run_exact_and_normalized_matching(parsed_resume: dict, parsed_jd: dict) -> dict:
    """
    Phrase-aware exact & normalized keyword matching with frequency tracking,
    negation filtering, evidence-strength classification, and categorized skill breakdown.
    """
    resume_text: str = parsed_resume["raw_text"]
    jd_text: str = parsed_jd["raw_text"]
    resume_hits: Dict[str, dict] = parsed_resume["taxonomy_hits"]
    jd_hits: Dict[str, dict] = parsed_jd["taxonomy_hits"]
    keyword_levels: Dict[str, str] = parsed_jd["keyword_levels"]

    matched_items: List[MatchedKeywordItem] = []
    missing_items: List[MissingKeywordItem] = []
    seen_canonical_keys: Set[str] = set()
    negated_keys: Set[str] = set()

    for key, jd_info in jd_hits.items():
        canonical = jd_info["canonical"]
        category = jd_info["category"]
        subcategory = jd_info.get("subcategory", "general")
        req_level = keyword_levels.get(key, "general")
        req_lvl = req_level if req_level in {"mandatory", "preferred", "general"} else "general"
        jd_freq = int(jd_info.get("frequency", 1))
        seen_canonical_keys.add(key)

        if key in resume_hits:
            res_info = resume_hits[key]
            jd_surfaces = {s.lower() for s in jd_info["matched_surface_forms"]}
            res_surfaces = {s.lower() for s in res_info["matched_surface_forms"]}
            is_exact = bool(jd_surfaces & res_surfaces) or _term_present_verbatim(resume_text, canonical)
            match_type = "exact" if is_exact else "normalized"
            res_freq = int(res_info.get("frequency", 1))
            evidence, source_sec, ev_class, all_negated = _find_evidence_with_section(
                parsed_resume, [canonical, *res_info["matched_surface_forms"]]
            )

            if all_negated:
                negated_keys.add(key)
                missing_items.append(
                    MissingKeywordItem(
                        keyword=canonical,
                        normalized_keyword=key,
                        category=category,
                        subcategory=subcategory,
                        requirement_level=req_lvl,
                        jd_frequency=jd_freq,
                        match_classification="Missing",
                        relation_note=f"Explicitly negated in resume ({source_sec or 'resume'}): {evidence or ''}",
                        negated_in_resume=True,
                    )
                )
                continue

            match_cls = _determine_keyword_match_classification(match_type, ev_class)
            matched_items.append(
                MatchedKeywordItem(
                    keyword=canonical,
                    normalized_keyword=key,
                    category=category,
                    subcategory=subcategory,
                    match_type=match_type,
                    match_classification=match_cls,
                    requirement_level=req_lvl,
                    resume_frequency=res_freq,
                    jd_frequency=jd_freq,
                    evidence_classification=ev_class,
                    resume_evidence=evidence,
                    source_section=source_sec,
                )
            )
        else:
            missing_items.append(
                MissingKeywordItem(
                    keyword=canonical,
                    normalized_keyword=key,
                    category=category,
                    subcategory=subcategory,
                    requirement_level=req_lvl,
                    jd_frequency=jd_freq,
                    match_classification="Missing",
                )
            )

    # Non-taxonomy domain keywords extracted via KeyBERT / spaCy
    for dom_kw in parsed_jd.get("domain_keywords", []):
        norm, cat, sub = normalize_term(dom_kw, context_text=jd_text[:600])
        key = norm.lower()
        if key in seen_canonical_keys or len(key) < 3:
            continue
        seen_canonical_keys.add(key)
        jd_freq = max(1, _count_phrase_frequency(jd_text, [dom_kw, norm]))

        if _term_present_verbatim(resume_text, dom_kw) or _term_present_verbatim(resume_text, norm):
            res_freq = max(1, _count_phrase_frequency(resume_text, [dom_kw, norm]))
            evidence, source_sec, ev_class, all_negated = _find_evidence_with_section(parsed_resume, [dom_kw, norm])
            if all_negated:
                missing_items.append(
                    MissingKeywordItem(
                        keyword=norm,
                        normalized_keyword=key,
                        category=cat,
                        subcategory=sub,
                        requirement_level="general",
                        jd_frequency=jd_freq,
                        match_classification="Missing",
                        relation_note="Explicitly negated in resume.",
                        negated_in_resume=True,
                    )
                )
                continue

            match_cls = _determine_keyword_match_classification("exact", ev_class)
            matched_items.append(
                MatchedKeywordItem(
                    keyword=norm,
                    normalized_keyword=key,
                    category=cat,
                    subcategory=sub,
                    match_type="exact",
                    match_classification=match_cls,
                    requirement_level="general",
                    resume_frequency=res_freq,
                    jd_frequency=jd_freq,
                    evidence_classification=ev_class,
                    resume_evidence=evidence,
                    source_section=source_sec,
                )
            )
        else:
            missing_items.append(
                MissingKeywordItem(
                    keyword=norm,
                    normalized_keyword=key,
                    category=cat,
                    subcategory=sub,
                    requirement_level="general",
                    jd_frequency=jd_freq,
                    match_classification="Missing",
                )
            )

    # Check domain-related skills (e.g. Flask vs FastAPI, MySQL vs PostgreSQL) for missing items
    valid_resume_canonicals = {
        info["canonical"]
        for k, info in resume_hits.items()
        if k not in negated_keys
    }
    enriched_missing: List[MissingKeywordItem] = []
    for item in missing_items:
        if item.negated_in_resume:
            enriched_missing.append(item)
            continue
        related_candidates = get_related_skills(item.keyword)
        matched_rel = next(
            ((rel_name, note) for rel_name, note in related_candidates if rel_name in valid_resume_canonicals),
            None,
        )
        if matched_rel:
            rel_name, note = matched_rel
            enriched_missing.append(
                item.model_copy(
                    update={
                        "closest_semantic_term": rel_name,
                        "semantic_similarity": 0.72,
                        "match_classification": "Related skill",
                        "relation_note": note,
                    }
                )
            )
        else:
            enriched_missing.append(item)
    missing_items = enriched_missing

    # Resume-only keywords
    resume_only: List[str] = []
    seen_res_only: Set[str] = set()
    for key, res_info in resume_hits.items():
        if key not in jd_hits and key not in seen_res_only and key not in negated_keys:
            seen_res_only.add(key)
            resume_only.append(res_info["canonical"])
    for dom_kw in parsed_resume.get("domain_keywords", []):
        norm, _, _ = normalize_term(dom_kw, context_text=resume_text[:600])
        key = norm.lower()
        if key not in seen_canonical_keys and key not in seen_res_only:
            seen_res_only.add(key)
            resume_only.append(norm)

    total_jd_keywords = len(matched_items) + len(missing_items)
    exact_matches = [m for m in matched_items if m.match_type == "exact"]

    exact_score = round((len(exact_matches) / total_jd_keywords) * 100.0, 2) if total_jd_keywords else 0.0
    normalized_score = round((len(matched_items) / total_jd_keywords) * 100.0, 2) if total_jd_keywords else 0.0
    tfidf_score = compute_tfidf_similarity(resume_text, jd_text)

    repeated_jd = [
        {"keyword": info["canonical"], "frequency": info["frequency"]}
        for info in jd_hits.values()
        if info.get("frequency", 1) >= 2
    ]
    repeated_jd.sort(key=lambda x: (-x["frequency"], x["keyword"]))

    repeated_resume = [
        {"keyword": info["canonical"], "frequency": info["frequency"]}
        for info in resume_hits.values()
        if info.get("frequency", 1) >= 2
    ]
    repeated_resume.sort(key=lambda x: (-x["frequency"], x["keyword"]))

    # Skill category breakdown separating demonstrated vs skills-only mentions
    matched_by_kw = {m.keyword: m for m in matched_items}
    category_breakdown: List[SkillCategoryComparison] = []

    for sub_key, label in SKILL_CATEGORY_GROUPS:
        jd_cat = sorted(info["canonical"] for info in jd_hits.values() if info.get("subcategory") == sub_key)
        res_cat = sorted(
            info["canonical"]
            for k, info in resume_hits.items()
            if info.get("subcategory") == sub_key and k not in negated_keys
        )
        matched_cat = sorted(set(jd_cat) & set(res_cat))
        missing_cat = sorted(set(jd_cat) - set(res_cat))
        demonstrated_cat = sorted(
            kw for kw in matched_cat
            if matched_by_kw.get(kw) and matched_by_kw[kw].evidence_classification in {
                "Demonstrated professional experience",
                "Demonstrated internship experience",
                "Demonstrated project experience",
            }
        )
        skills_only_cat = sorted(set(matched_cat) - set(demonstrated_cat))
        cov = round((len(matched_cat) / len(jd_cat)) * 100.0, 1) if jd_cat else (100.0 if res_cat else 0.0)
        category_breakdown.append(
            SkillCategoryComparison(
                category_key=sub_key,
                category_label=label,
                jd_skills=jd_cat,
                resume_skills=res_cat,
                matched_skills=matched_cat,
                demonstrated_skills=demonstrated_cat,
                skills_only_mentions=skills_only_cat,
                missing_skills=missing_cat,
                coverage_pct=cov,
            )
        )

    matched_tech_skills = sorted(
        m.keyword for m in matched_items if m.category in {"technical_skill", "tool_technology"}
    )
    missing_tech_skills = sorted(
        m.keyword for m in missing_items if m.category in {"technical_skill", "tool_technology"}
    )
    matched_qualifications = sorted(m.keyword for m in matched_items if m.category == "qualification")
    missing_qualifications = sorted(m.keyword for m in missing_items if m.category == "qualification")

    return {
        "matched_keywords": matched_items,
        "missing_keywords": missing_items,
        "resume_only_keywords": sorted(resume_only)[:35],
        "matched_technical_skills": matched_tech_skills,
        "missing_technical_skills": missing_tech_skills,
        "matched_qualifications": matched_qualifications,
        "missing_qualifications": missing_qualifications,
        "exact_keyword_score": exact_score,
        "normalized_keyword_score": normalized_score,
        "tfidf_similarity_score": tfidf_score,
        "repeated_jd_keywords": repeated_jd[:20],
        "repeated_resume_keywords": repeated_resume[:20],
        "skill_category_breakdown": category_breakdown,
        "negated_keys": negated_keys,
    }
