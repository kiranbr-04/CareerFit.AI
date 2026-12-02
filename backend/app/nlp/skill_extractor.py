"""Categorized skill, tool, soft-skill, qualification, and hybrid keyword extraction."""

from __future__ import annotations

from typing import Dict, List

from app.nlp.keyword_extractor import extract_hybrid_keywords
from app.nlp.skill_normalizer import (
    compile_phrase_pattern,
    extract_taxonomy_matches,
)
from app.services.text_preprocessor import split_into_sentences


def extract_skills_and_keywords(text: str) -> Dict[str, object]:
    """
    Extract categorized technical skills, tools, soft skills, qualifications,
    and hybrid domain keywords from text.
    """
    taxonomy_hits = extract_taxonomy_matches(text)
    existing_keys = set(taxonomy_hits.keys())
    kw_bundle = extract_hybrid_keywords(text, existing_keys)

    programming_languages: List[str] = []
    frameworks_and_libraries: List[str] = []
    databases: List[str] = []
    cloud_technologies: List[str] = []
    development_tools: List[str] = []
    ml_ai_concepts: List[str] = []
    soft_skills: List[str] = []
    qualifications: List[str] = []
    technical_skills: List[str] = []
    tools_and_technologies: List[str] = []

    for info in taxonomy_hits.values():
        canonical = info["canonical"]
        cat = info["category"]
        sub = info["subcategory"]

        if sub == "programming_language":
            programming_languages.append(canonical)
        elif sub == "framework_library":
            frameworks_and_libraries.append(canonical)
        elif sub == "database":
            databases.append(canonical)
        elif sub == "cloud_technology":
            cloud_technologies.append(canonical)
        elif sub == "development_tool":
            development_tools.append(canonical)
        elif sub == "ml_ai_concept":
            ml_ai_concepts.append(canonical)

        if cat == "technical_skill":
            technical_skills.append(canonical)
        elif cat == "tool_technology":
            tools_and_technologies.append(canonical)
        elif cat == "soft_skill":
            soft_skills.append(canonical)
        elif cat == "qualification":
            qualifications.append(canonical)

    categorized = {
        "programming_languages": sorted(programming_languages),
        "frameworks_and_libraries": sorted(frameworks_and_libraries),
        "databases": sorted(databases),
        "cloud_technologies": sorted(cloud_technologies),
        "development_tools": sorted(development_tools),
        "ml_ai_concepts": sorted(ml_ai_concepts),
        "soft_skills": sorted(soft_skills),
    }

    return {
        "taxonomy_hits": taxonomy_hits,
        "categorized_skills": categorized,
        "technical_skills": sorted(technical_skills),
        "tools_and_technologies": sorted(tools_and_technologies),
        "soft_skills": sorted(soft_skills),
        "qualifications": sorted(qualifications),
        "domain_keywords": kw_bundle["domain_keywords"],
        "keybert_phrases": kw_bundle["keybert_phrases"],
        "keybert_used": kw_bundle["keybert_used"],
        "spacy_entities": kw_bundle["spacy_entities"],
        "spacy_full_model_used": kw_bundle["spacy_full_model_used"],
    }


def find_evidence_sentence(text: str, terms: List[str], max_len: int = 240) -> str | None:
    """Locate the first sentence in text containing any of the phrase-aware terms."""
    if not text or not terms:
        return None
    sentences = split_into_sentences(text)
    for term in terms:
        pat = compile_phrase_pattern(term, case_sensitive=False)
        for sentence in sentences:
            if pat.search(sentence):
                return sentence[:max_len] + ("..." if len(sentence) > max_len else "")
    return None
