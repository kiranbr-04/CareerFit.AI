-- CareerFit AI Normalized PostgreSQL Schema
-- Aligned with SQLAlchemy ORM models in backend/app/database/models.py and Alembic migrations 0001 & 0002

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    display_name VARCHAR(120) NOT NULL DEFAULT 'Personal Workspace',
    email VARCHAR(255) UNIQUE,
    email_masked VARCHAR(255),
    password_hash VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);

CREATE TABLE IF NOT EXISTS resumes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    file_name VARCHAR(255) NOT NULL,
    file_type VARCHAR(16) NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    content_hash VARCHAR(64) NOT NULL,
    version_label VARCHAR(64) NOT NULL DEFAULT 'v1',
    candidate_name VARCHAR(255),
    contact_email_masked VARCHAR(255),
    contact_phone_detected BOOLEAN NOT NULL DEFAULT FALSE,
    contact_location VARCHAR(255),
    contact_links JSONB NOT NULL DEFAULT '[]'::jsonb,
    raw_text TEXT NOT NULL,
    raw_text_redacted TEXT NOT NULL,
    structured_data JSONB NOT NULL DEFAULT '{}'::jsonb,
    extraction_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_resumes_user_id ON resumes(user_id);
CREATE INDEX IF NOT EXISTS idx_resumes_content_hash ON resumes(content_hash);
CREATE INDEX IF NOT EXISTS idx_resumes_created_at ON resumes(created_at DESC);

CREATE TABLE IF NOT EXISTS resume_sections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    resume_id UUID NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,
    section_type VARCHAR(50) NOT NULL,
    title VARCHAR(120) NOT NULL,
    content TEXT NOT NULL,
    sentences_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    page_number INTEGER,
    order_index INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_resume_sections_resume_id ON resume_sections(resume_id);

CREATE TABLE IF NOT EXISTS job_descriptions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    title VARCHAR(255) NOT NULL,
    company_name VARCHAR(255),
    raw_text TEXT NOT NULL,
    structured_data JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_job_descriptions_user_id ON job_descriptions(user_id);
CREATE INDEX IF NOT EXISTS idx_job_descriptions_created_at ON job_descriptions(created_at DESC);

CREATE TABLE IF NOT EXISTS job_requirements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_description_id UUID NOT NULL REFERENCES job_descriptions(id) ON DELETE CASCADE,
    requirement_text TEXT NOT NULL,
    requirement_type VARCHAR(40) NOT NULL DEFAULT 'skill',
    importance_level VARCHAR(20) NOT NULL DEFAULT 'general',
    category VARCHAR(50) NOT NULL DEFAULT 'general',
    extracted_skills JSONB NOT NULL DEFAULT '[]'::jsonb,
    order_index INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_job_requirements_jd_id ON job_requirements(job_description_id);

CREATE TABLE IF NOT EXISTS extracted_skills (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    canonical_name VARCHAR(120) NOT NULL UNIQUE,
    category VARCHAR(50) NOT NULL,
    subcategory VARCHAR(50) NOT NULL,
    description VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS skill_aliases (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    skill_id UUID NOT NULL REFERENCES extracted_skills(id) ON DELETE CASCADE,
    alias VARCHAR(120) NOT NULL,
    case_sensitive BOOLEAN NOT NULL DEFAULT FALSE,
    context_hint VARCHAR(120),
    CONSTRAINT uq_skill_alias_variant UNIQUE (skill_id, alias, case_sensitive)
);

CREATE INDEX IF NOT EXISTS idx_skill_aliases_alias ON skill_aliases(alias);

CREATE TABLE IF NOT EXISTS analysis_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    resume_id UUID NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,
    job_description_id UUID NOT NULL REFERENCES job_descriptions(id) ON DELETE CASCADE,
    analysis_status VARCHAR(32) NOT NULL DEFAULT 'completed',
    overall_score NUMERIC(5, 2) NOT NULL,
    exact_keyword_score NUMERIC(5, 2) NOT NULL,
    normalized_keyword_score NUMERIC(5, 2) NOT NULL,
    tfidf_similarity_score NUMERIC(5, 2) NOT NULL,
    semantic_similarity_score NUMERIC(5, 2) NOT NULL,
    technical_skills_score NUMERIC(5, 2) NOT NULL,
    required_qualifications_score NUMERIC(5, 2) NOT NULL DEFAULT 0.0,
    preferred_qualifications_score NUMERIC(5, 2) NOT NULL DEFAULT 0.0,
    responsibilities_score NUMERIC(5, 2) NOT NULL DEFAULT 0.0,
    experience_score NUMERIC(5, 2) NOT NULL,
    education_score NUMERIC(5, 2) NOT NULL,
    mandatory_coverage_pct NUMERIC(5, 2) NOT NULL DEFAULT 0.0,
    preferred_coverage_pct NUMERIC(5, 2) NOT NULL DEFAULT 0.0,
    weights_used JSONB NOT NULL DEFAULT '{}'::jsonb,
    score_breakdown JSONB NOT NULL DEFAULT '{}'::jsonb,
    experience_comparison JSONB NOT NULL DEFAULT '{}'::jsonb,
    education_comparison JSONB NOT NULL DEFAULT '{}'::jsonb,
    skill_category_breakdown JSONB NOT NULL DEFAULT '[]'::jsonb,
    keyword_analysis JSONB NOT NULL DEFAULT '{}'::jsonb,
    semantic_matches JSONB NOT NULL DEFAULT '[]'::jsonb,
    unmet_requirements JSONB NOT NULL DEFAULT '{}'::jsonb,
    resume_only_keywords JSONB NOT NULL DEFAULT '[]'::jsonb,
    ml_summary JSONB NOT NULL DEFAULT '{}'::jsonb,
    shap_summary JSONB NOT NULL DEFAULT '{}'::jsonb,
    llm_structured_output JSONB NOT NULL DEFAULT '{}'::jsonb,
    explanation_summary TEXT NOT NULL DEFAULT '',
    explanation_source VARCHAR(32) NOT NULL DEFAULT 'deterministic',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_analysis_results_user_id ON analysis_results(user_id);
CREATE INDEX IF NOT EXISTS idx_analysis_results_created_at ON analysis_results(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_analysis_results_resume_id ON analysis_results(resume_id);
CREATE INDEX IF NOT EXISTS idx_analysis_results_jd_id ON analysis_results(job_description_id);

CREATE TABLE IF NOT EXISTS requirement_matches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    analysis_id UUID NOT NULL REFERENCES analysis_results(id) ON DELETE CASCADE,
    job_requirement_id UUID REFERENCES job_requirements(id) ON DELETE SET NULL,
    requirement_text TEXT NOT NULL,
    importance_level VARCHAR(20) NOT NULL DEFAULT 'general',
    requirement_category VARCHAR(50) NOT NULL DEFAULT 'general',
    match_classification VARCHAR(64) NOT NULL,
    match_type VARCHAR(40) NOT NULL,
    evidence_classification VARCHAR(64) NOT NULL,
    calibrated_confidence DOUBLE PRECISION,
    exact_match_score DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    semantic_similarity DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    context_similarity DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    explanation TEXT NOT NULL DEFAULT '',
    shap_contributions JSONB NOT NULL DEFAULT '[]'::jsonb,
    matched_skills JSONB NOT NULL DEFAULT '[]'::jsonb,
    missing_skills JSONB NOT NULL DEFAULT '[]'::jsonb,
    order_index INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_requirement_matches_analysis_id ON requirement_matches(analysis_id);

CREATE TABLE IF NOT EXISTS evidence_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    requirement_match_id UUID NOT NULL REFERENCES requirement_matches(id) ON DELETE CASCADE,
    resume_section_id UUID REFERENCES resume_sections(id) ON DELETE SET NULL,
    section_type VARCHAR(50) NOT NULL,
    sentence_text TEXT NOT NULL,
    page_number INTEGER,
    sentence_index INTEGER NOT NULL DEFAULT 0,
    match_type VARCHAR(40) NOT NULL,
    evidence_classification VARCHAR(64) NOT NULL,
    similarity_score DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    matched_terms JSONB NOT NULL DEFAULT '[]'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_evidence_records_req_match_id ON evidence_records(requirement_match_id);

CREATE TABLE IF NOT EXISTS analysis_skills (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    analysis_id UUID NOT NULL REFERENCES analysis_results(id) ON DELETE CASCADE,
    skill_name VARCHAR(160) NOT NULL,
    normalized_skill_name VARCHAR(160) NOT NULL,
    category VARCHAR(50) NOT NULL DEFAULT 'technical_skill',
    requirement_level VARCHAR(20) NOT NULL DEFAULT 'general',
    match_status VARCHAR(64) NOT NULL,
    evidence_source VARCHAR(64),
    resume_evidence TEXT
);

CREATE INDEX IF NOT EXISTS idx_analysis_skills_analysis_id ON analysis_skills(analysis_id);
CREATE INDEX IF NOT EXISTS idx_analysis_skills_norm_name ON analysis_skills(normalized_skill_name);
CREATE INDEX IF NOT EXISTS idx_analysis_skills_match_status ON analysis_skills(match_status);

CREATE TABLE IF NOT EXISTS education_comparisons (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    analysis_id UUID NOT NULL UNIQUE REFERENCES analysis_results(id) ON DELETE CASCADE,
    resume_degree VARCHAR(255),
    required_degree VARCHAR(255),
    resume_level VARCHAR(80),
    required_level VARCHAR(80),
    discipline VARCHAR(160),
    compatibility_status VARCHAR(64) NOT NULL,
    score DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    explanation TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_education_comparisons_analysis_id ON education_comparisons(analysis_id);

CREATE TABLE IF NOT EXISTS experience_comparisons (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    analysis_id UUID NOT NULL UNIQUE REFERENCES analysis_results(id) ON DELETE CASCADE,
    required_experience DOUBLE PRECISION,
    detected_experience DOUBLE PRECISION,
    internship_experience DOUBLE PRECISION,
    project_experience TEXT,
    compatibility_status VARCHAR(64) NOT NULL,
    score DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    summary TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_experience_comparisons_analysis_id ON experience_comparisons(analysis_id);
