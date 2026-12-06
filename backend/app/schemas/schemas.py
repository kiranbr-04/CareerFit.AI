"""Pydantic schemas for CareerFit AI API requests, responses, ML outputs, and LLM validation."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field

EvidenceCategory = Literal[
    "Demonstrated professional experience",
    "Demonstrated internship experience",
    "Demonstrated project experience",
    "Skills-section mention",
    "Learning or interest",
    "Negated mention",
    "Unclear evidence",
]

MLMatchClassification = Literal[
    "Exact match",
    "Equivalent skill",
    "Related skill",
    "Mentioned but insufficient evidence",
    "Missing",
    "Uncertain",
]


class CategorizedSkills(BaseModel):
    programming_languages: list[str] = Field(default_factory=list)
    frameworks_and_libraries: list[str] = Field(default_factory=list)
    databases: list[str] = Field(default_factory=list)
    cloud_technologies: list[str] = Field(default_factory=list)
    development_tools: list[str] = Field(default_factory=list)
    ml_ai_concepts: list[str] = Field(default_factory=list)
    soft_skills: list[str] = Field(default_factory=list)


class ResumeSentenceLocation(BaseModel):
    section_type: str
    page_number: Optional[int] = None
    sentence_index: int
    text: str


class ResumeSectionDetail(BaseModel):
    section_type: str
    title: str
    content: str
    page_number: Optional[int] = None
    sentence_count: int = 0


class StructuredEducationQualification(BaseModel):
    canonical_id: str
    full_name: str
    abbreviation: str
    display_name: str
    qualification_level: str
    level_rank: int
    level_label: str
    academic_discipline: Optional[str] = None
    related_classifications: list[str] = Field(default_factory=list)
    is_generic: bool = False
    is_mandatory_specific: bool = False
    accepts_related_field: bool = False
    importance_level: str = "general"
    raw_text: str = ""


class ResumeStructuredData(BaseModel):
    technical_skills: list[str] = Field(default_factory=list)
    categorized_skills: CategorizedSkills = Field(default_factory=CategorizedSkills)
    soft_skills: list[str] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    education_degrees: list[str] = Field(default_factory=list)
    education_structured: list[StructuredEducationQualification] = Field(default_factory=list)
    work_experience: list[str] = Field(default_factory=list)
    internships: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    total_experience_years: Optional[float] = None
    full_time_experience_years: Optional[float] = None
    internship_experience_years: Optional[float] = None
    internship_months: Optional[int] = None
    project_experience_years: Optional[float] = None
    project_count: int = 0
    relevant_experience_years: Optional[float] = None
    experience_evidence_unavailable: bool = False
    extraction_warnings: list[str] = Field(default_factory=list)
    sections_detected: list[str] = Field(default_factory=list)
    layout_mode: str = "single_column"


class ResumeSummary(BaseModel):
    id: UUID
    file_name: str
    file_type: str
    file_size_bytes: int
    version_label: str = "v1"
    candidate_name_masked: Optional[str] = None
    contact_email_masked: Optional[str] = None
    contact_phone_detected: bool = False
    contact_location: Optional[str] = None
    contact_links: list[str] = Field(default_factory=list)
    structured_data: ResumeStructuredData
    created_at: datetime


class ResumeDetail(ResumeSummary):
    raw_text_preview: str
    sections: list[ResumeSectionDetail] = Field(default_factory=list)


class JobRequirementItem(BaseModel):
    requirement_text: str
    requirement_type: Literal["skill", "tool", "qualification", "experience", "responsibility", "general"] = "skill"
    importance_level: Literal["mandatory", "preferred", "general"] = "general"
    category: str = "general"
    extracted_skills: list[str] = Field(default_factory=list)


class JobDescriptionStructuredData(BaseModel):
    job_title: str
    required_technical_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    required_qualifications: list[str] = Field(default_factory=list)
    preferred_qualifications: list[str] = Field(default_factory=list)
    education_structured: list[StructuredEducationQualification] = Field(default_factory=list)
    required_experience_years: Optional[float] = None
    preferred_experience_years: Optional[float] = None
    responsibilities: list[str] = Field(default_factory=list)
    categorized_skills: CategorizedSkills = Field(default_factory=CategorizedSkills)
    tools_and_technologies: list[str] = Field(default_factory=list)
    soft_skills: list[str] = Field(default_factory=list)
    important_keywords: list[str] = Field(default_factory=list)
    mandatory_requirements: list[str] = Field(default_factory=list)
    preferred_requirements: list[str] = Field(default_factory=list)
    has_mandatory_preferred_split: bool = False
    requirement_items: list[JobRequirementItem] = Field(default_factory=list)


class JobDescriptionDetail(BaseModel):
    id: UUID
    title: str
    company_name: Optional[str] = None
    raw_text: str
    structured_data: JobDescriptionStructuredData
    created_at: datetime


class UserRegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)


class UserLoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class UserProfile(BaseModel):
    id: UUID
    name: str
    email: Optional[str] = None
    created_at: datetime


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserProfile


class ScoreComponentDetail(BaseModel):
    score: float
    weight: float
    weighted_contribution: float
    description: str


class ScoreBreakdown(BaseModel):
    components: dict[str, ScoreComponentDetail]
    formula_explanation: str
    methodology_notes: list[str] = Field(default_factory=list)
    score_label: str = "Estimated Resume-to-Job Compatibility Score"
    disclaimer: str = (
        "This is an estimated resume-to-job compatibility score calculated for personal review using "
        "transparent multi-signal weights. It is not an official ATS score or hiring prediction."
    )


class ExperienceComparison(BaseModel):
    required_years: Optional[float] = None
    preferred_years: Optional[float] = None
    candidate_years: Optional[float] = None
    full_time_years: Optional[float] = None
    internship_years: Optional[float] = None
    internship_months: Optional[int] = None
    project_years: Optional[float] = None
    project_count: int = 0
    relevant_years: Optional[float] = None
    unclear_experience_notes: list[str] = Field(default_factory=list)
    status: Literal[
        "meets_or_exceeds",
        "partial_match",
        "below_requirement",
        "not_specified_in_jd",
        "unavailable_in_resume",
    ]
    summary: str
    resume_experience_entries: list[str] = Field(default_factory=list)
    internship_entries: list[str] = Field(default_factory=list)
    project_entries: list[str] = Field(default_factory=list)


class EducationRequirementEvaluation(BaseModel):
    jd_requirement: str
    jd_level: str
    jd_discipline: str
    resume_qualification: str
    resume_level: Optional[str] = None
    resume_discipline: Optional[str] = None
    status: str
    level_compatibility: str
    specialization_compatibility: str
    credit: float
    importance_level: str = "mandatory"
    explanation: str


class EducationComparison(BaseModel):
    required_qualifications: list[str] = Field(default_factory=list)
    preferred_qualifications: list[str] = Field(default_factory=list)
    candidate_qualifications: list[str] = Field(default_factory=list)
    matched_qualifications: list[str] = Field(default_factory=list)
    missing_qualifications: list[str] = Field(default_factory=list)
    qualification_level_compatibility: str = "Not evaluated"
    specialization_compatibility: str = "Not evaluated"
    resume_qualifications_structured: list[StructuredEducationQualification] = Field(default_factory=list)
    jd_qualifications_structured: list[StructuredEducationQualification] = Field(default_factory=list)
    requirement_evaluations: list[EducationRequirementEvaluation] = Field(default_factory=list)
    status: Literal[
        "meets_requirement",
        "partial_match",
        "missing_requirement",
        "not_specified_in_jd",
        "unavailable_in_resume",
    ]
    summary: str


class MatchedKeywordItem(BaseModel):
    keyword: str
    normalized_keyword: str
    category: str
    subcategory: str = "general"
    match_type: Literal["exact", "normalized"]
    match_classification: MLMatchClassification = "Exact match"
    requirement_level: Literal["mandatory", "preferred", "general"]
    resume_frequency: int = 1
    jd_frequency: int = 1
    evidence_classification: EvidenceCategory = "Skills-section mention"
    resume_evidence: Optional[str] = None
    source_section: Optional[str] = None


class MissingKeywordItem(BaseModel):
    keyword: str
    normalized_keyword: str
    category: str
    subcategory: str = "general"
    requirement_level: Literal["mandatory", "preferred", "general"]
    jd_frequency: int = 1
    match_classification: MLMatchClassification = "Missing"
    closest_semantic_term: Optional[str] = None
    semantic_similarity: Optional[float] = None
    relation_note: Optional[str] = None
    negated_in_resume: bool = False


class SemanticMatchItem(BaseModel):
    jd_term: str
    resume_term: str
    similarity: float
    requirement_level: Literal["mandatory", "preferred", "general"] = "general"
    relation_type: str = "related_skill"
    disclaimer: str = (
        "Related skill / concept only — distinct technology, not equivalent and not proof "
        "that the candidate possesses the exact required skill."
    )


class ShapFeatureContribution(BaseModel):
    feature_key: str
    feature_label: str
    feature_value: float
    shap_value: float
    direction: Literal["positive", "negative", "neutral"]


class EvidenceItem(BaseModel):
    section_type: str
    sentence_text: str
    page_number: Optional[int] = None
    sentence_index: int = 0
    match_type: str
    evidence_classification: EvidenceCategory
    similarity_score: float = 0.0
    matched_terms: list[str] = Field(default_factory=list)


class RequirementMatchDetail(BaseModel):
    requirement_text: str
    importance_level: Literal["mandatory", "preferred", "general"]
    requirement_category: str
    match_classification: MLMatchClassification
    match_type: str
    evidence_classification: EvidenceCategory
    source_section: Optional[str] = None
    calibrated_confidence: Optional[float] = None
    confidence_note: str = ""
    exact_match_score: float
    semantic_similarity: float
    context_similarity: float
    explanation: str
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    related_skills: list[str] = Field(default_factory=list)
    evidence_records: list[EvidenceItem] = Field(default_factory=list)
    shap_contributions: list[ShapFeatureContribution] = Field(default_factory=list)
    shap_disclaimer: str = (
        "SHAP values show how input matching features influenced the classifier prediction; "
        "feature importance is not independent proof that a candidate possesses a skill."
    )


class SkillCategoryComparison(BaseModel):
    category_key: str
    category_label: str
    jd_skills: list[str] = Field(default_factory=list)
    resume_skills: list[str] = Field(default_factory=list)
    matched_skills: list[str] = Field(default_factory=list)
    demonstrated_skills: list[str] = Field(default_factory=list)
    skills_only_mentions: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    coverage_pct: float = 0.0


class KeywordAnalysisSummary(BaseModel):
    exact_matches: list[MatchedKeywordItem] = Field(default_factory=list)
    normalized_matches: list[MatchedKeywordItem] = Field(default_factory=list)
    missing_keywords: list[MissingKeywordItem] = Field(default_factory=list)
    repeated_jd_keywords: list[dict[str, Any]] = Field(default_factory=list)
    repeated_resume_keywords: list[dict[str, Any]] = Field(default_factory=list)
    uncertain_keywords: list[str] = Field(default_factory=list)
    related_keywords: list[SemanticMatchItem] = Field(default_factory=list)
    evidence_strength_summary: dict[str, int] = Field(default_factory=dict)
    mandatory_vs_preferred_summary: dict[str, dict[str, int]] = Field(default_factory=dict)
    requirement_status_summary: dict[str, int] = Field(default_factory=dict)
    skills_summary: dict[str, list[str]] = Field(default_factory=dict)


class UnmetRequirements(BaseModel):
    mandatory_unmet: list[str] = Field(default_factory=list)
    preferred_unmet: list[str] = Field(default_factory=list)
    general_unmet: list[str] = Field(default_factory=list)


class LLMRequirementExplanation(BaseModel):
    requirement_text: str
    interpretation: str
    evidence_sufficiency: Literal["sufficient", "partial", "insufficient", "missing"]
    grounded_evidence_quote: Optional[str] = None


class LLMAnalysisExplanation(BaseModel):
    overall_summary: str
    ambiguous_requirement_notes: list[LLMRequirementExplanation] = Field(default_factory=list)
    insufficient_evidence_warnings: list[str] = Field(default_factory=list)
    grounded_in_source_text: bool = True


class ScoringWeightsInput(BaseModel):
    technical_skills: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    tools_and_technologies: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    education: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    experience: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    other_requirements: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    # Legacy optional keys accepted gracefully
    required_qualifications: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    preferred_qualifications: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    responsibilities: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    keyword_coverage: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class AnalysisResultResponse(BaseModel):
    id: UUID
    created_at: datetime
    overall_score: float
    keyword_matching_percentage: float
    technical_skills_matching_percentage: float
    exact_keyword_score: float
    normalized_keyword_score: float
    tfidf_similarity_score: float
    semantic_similarity_score: float
    technical_skills_score: float
    tools_and_technologies_score: float = 0.0
    other_requirements_score: float = 0.0
    required_qualifications_score: float = 0.0
    preferred_qualifications_score: float = 0.0
    responsibilities_score: float = 0.0
    experience_score: float
    education_score: float
    mandatory_coverage_pct: float = 0.0
    preferred_coverage_pct: float = 0.0
    weights_used: dict[str, float]
    score_breakdown: ScoreBreakdown
    experience_comparison: ExperienceComparison
    education_comparison: EducationComparison
    skill_category_breakdown: list[SkillCategoryComparison] = Field(default_factory=list)
    keyword_analysis: KeywordAnalysisSummary = Field(default_factory=KeywordAnalysisSummary)
    matched_keywords: list[MatchedKeywordItem]
    missing_keywords: list[MissingKeywordItem]
    resume_only_keywords: list[str]
    matched_technical_skills: list[str]
    missing_technical_skills: list[str]
    semantic_matches: list[SemanticMatchItem]
    requirement_matches: list[RequirementMatchDetail] = Field(default_factory=list)
    unmet_requirements: UnmetRequirements
    ml_summary: dict[str, Any] = Field(default_factory=dict)
    shap_summary: dict[str, Any] = Field(default_factory=dict)
    llm_structured_output: Optional[LLMAnalysisExplanation] = None
    explanation_summary: str
    explanation_source: str
    resume: ResumeDetail
    job_description: JobDescriptionDetail


class AnalysisHistoryItem(BaseModel):
    id: UUID
    created_at: datetime
    resume_id: UUID
    resume_file_name: str
    resume_version_label: str = "v1"
    job_description_id: UUID
    job_title: str
    overall_score: float
    keyword_matching_percentage: float
    technical_skills_matching_percentage: float
    mandatory_coverage_pct: float = 0.0
    matched_count: int
    missing_count: int
    experience_status: str
    education_status: str


class AnalysisCompareRequest(BaseModel):
    analysis_ids: list[UUID] = Field(..., min_length=2, max_length=5)


class AnalysisCompareResponse(BaseModel):
    analyses: list[AnalysisResultResponse]
    shared_matched_keywords: list[str]
    common_missing_keywords: list[str]
    score_summary: list[dict[str, Any]]
    version_comparison_deltas: list[dict[str, Any]] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: str
    database_connected: bool
    spacy_model_loaded: bool
    embedding_model_loaded: bool
    ml_model_loaded: bool
    llm_configured: bool
