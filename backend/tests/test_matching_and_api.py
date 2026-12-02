"""Comprehensive unit and API integration tests for CareerFit AI."""

from __future__ import annotations

import io
from uuid import uuid4

import fitz
import pytest
from docx import Document
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, check_db_health, get_db
from app.llm.output_validator import LLMOutputValidationError, validate_and_ground_llm_output
from app.main import app
from app.matching.hybrid_matcher import run_hybrid_matching
from app.matching.scoring_engine import compute_hybrid_score
from app.ml.classifier import classify_requirement_features, get_evaluation_metrics
from app.ml.explainability import explain_requirement_prediction
from app.ml.training import train_and_evaluate_model
from app.nlp.context_analyzer import classify_sentence_context
from app.nlp.skill_normalizer import extract_taxonomy_matches, normalize_term, seed_taxonomy_to_db
from app.services.jd_parser import JobDescriptionValidationError, parse_job_description
from app.services.resume_parser import ResumeValidationError, parse_resume_file


def _make_docx_bytes(paragraphs: list[str]) -> bytes:
    doc = Document()
    for p in paragraphs:
        doc.add_paragraph(p)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _make_multicolumn_pdf_bytes() -> bytes:
    """Create a realistic two-column PDF resume in memory using PyMuPDF."""
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    # Header spanning top
    page.insert_text((45, 45), "Jordan Taylor", fontsize=16)
    page.insert_text((45, 65), "jordan.taylor@example.com | (555) 234-5678 | Austin, TX", fontsize=10)

    # Left column (x=45)
    left_lines = [
        "SKILLS",
        "Python, FastAPI, Postgre SQL, JS",
        "React.js, Docker, Git, Pytest",
        "Structured Query Language",
        "RESTful services",
        "EDUCATION",
        "B.S. in Computer Science, 2020",
    ]
    y = 110
    for line in left_lines:
        page.insert_text((45, y), line, fontsize=10)
        y += 18

    # Right column (x=320)
    right_lines = [
        "WORK EXPERIENCE",
        "Backend Engineer | Acme Tech | Jan 2021 - Present",
        "Built FastAPI microservices and RESTful services with PostgreSQL.",
        "Implemented automated unit tests with Pytest and Docker.",
        "INTERNSHIPS",
        "Software Intern | Beta Labs | Jun 2020 - Aug 2020",
        "Developed React UI components.",
        "PROJECTS",
        "Document Search Engine using scikit-learn and TF-IDF.",
    ]
    y = 110
    for line in right_lines:
        page.insert_text((320, y), line, fontsize=10)
        y += 18

    data = doc.tobytes()
    doc.close()
    return data


SAMPLE_RESUME_PARAGRAPHS = [
    "Jordan Taylor",
    "jordan.taylor@example.com | (555) 234-5678 | Austin, TX | https://github.com/jtaylor",
    "SUMMARY",
    "Software Engineer specializing in backend APIs and data systems.",
    "SKILLS",
    "Python, FastAPI, Postgres, JS, React.js, Git, Docker, Pytest, REST API, SQL",
    "Communication, Problem Solving",
    "WORK EXPERIENCE",
    "Backend Engineer | Acme Tech | Jan 2021 - Present",
    "Built FastAPI microservices with PostgreSQL and SQLAlchemy; implemented automated testing with Pytest.",
    "Software Intern | Beta Labs | Jun 2020 - Aug 2020",
    "Assisted with React UI components and unit tests.",
    "EDUCATION",
    "B.S. in Computer Science, University of Texas, 2020",
    "PROJECTS",
    "Document Search Engine using scikit-learn TF-IDF and cosine similarity.",
    "CERTIFICATIONS",
    "AWS Certified Cloud Practitioner",
]

SAMPLE_JD_1 = """
Senior Python & React Engineer

Responsibilities:
- Design RESTful APIs using Python and FastAPI.
- Maintain PostgreSQL schemas and write optimized SQL queries.

Required Qualifications:
- Bachelor's degree in Computer Science.
- 3+ years of software engineering experience.
- Strong proficiency in Python, FastAPI, PostgreSQL, JavaScript, React, Git, and Kubernetes.

Preferred Qualifications:
- Experience with spaCy or Sentence Transformers.
- Familiarity with Terraform and CI/CD.
"""

SAMPLE_JD_2 = """
Frontend React Developer

Required Qualifications:
- 2+ years of frontend development experience.
- Proficiency in JavaScript, TypeScript, React, HTML, CSS, and Jest.

Preferred Qualifications:
- Experience with Docker and REST APIs.
"""


def test_pymupdf_multicolumn_and_docx_parsing():
    pdf_bytes = _make_multicolumn_pdf_bytes()
    parsed_pdf = parse_resume_file("Jordan_MultiCol.pdf", pdf_bytes, 5 * 1024 * 1024)
    assert parsed_pdf["file_type"] == "pdf"
    assert parsed_pdf["candidate_name"] == "Jordan T."
    assert parsed_pdf["contact_email_masked"] is not None
    assert "jordan.taylor" not in parsed_pdf["contact_email_masked"]
    assert parsed_pdf["contact_phone_detected"] is True
    assert "234-5678" not in parsed_pdf["raw_text_redacted"]
    assert "Python" in parsed_pdf["structured_data"]["categorized_skills"]["programming_languages"]
    assert "PostgreSQL" in parsed_pdf["structured_data"]["categorized_skills"]["databases"]
    assert "FastAPI" in parsed_pdf["structured_data"]["categorized_skills"]["frameworks_and_libraries"]
    assert len(parsed_pdf["sentence_locations"]) >= 4

    docx_bytes = _make_docx_bytes(SAMPLE_RESUME_PARAGRAPHS)
    parsed_docx = parse_resume_file("Jordan_Resume.docx", docx_bytes, 5 * 1024 * 1024)
    assert parsed_docx["structured_data"]["total_experience_years"] >= 3.0
    assert len(parsed_docx["structured_data"]["internships"]) >= 1
    assert len(parsed_docx["structured_data"]["projects"]) >= 1
    assert len(parsed_docx["structured_data"]["certifications"]) >= 1


def test_resume_parser_rejects_invalid_and_empty_files():
    with pytest.raises(ResumeValidationError, match="Unsupported file format"):
        parse_resume_file("resume.txt", b"Python developer", 5 * 1024 * 1024)

    with pytest.raises(ResumeValidationError, match="empty"):
        parse_resume_file("empty.pdf", b"", 5 * 1024 * 1024)

    with pytest.raises(ResumeValidationError, match="maximum allowed size"):
        parse_resume_file("huge.docx", b"x" * 2048, 1024)


def test_skill_normalization_and_strict_non_merging():
    assert normalize_term("JS")[0] == "JavaScript"
    assert normalize_term("Postgre SQL")[0] == "PostgreSQL"
    assert normalize_term("Structured Query Language")[0] == "SQL"
    assert normalize_term("RESTful services", context_text="Built backend API endpoints")[0] == "REST API"

    # Never merge distinct technologies
    java_hits = extract_taxonomy_matches("Built backend services in Java and Spring Boot.")
    assert "java" in java_hits
    assert "javascript" not in java_hits

    flask_hits = extract_taxonomy_matches("Built microservices with Flask and MySQL.")
    assert "flask" in flask_hits
    assert "fastapi" not in flask_hits
    assert "mysql" in flask_hits
    assert "postgresql" not in flask_hits

    ml_hits = extract_taxonomy_matches("Applied Machine Learning classifiers on tabular data.")
    assert "machine learning" in ml_hits
    assert "deep learning" not in ml_hits


def test_context_analyzer_seven_classes():
    assert classify_sentence_context("Built FastAPI microservices in production.", "experience")["evidence_classification"] == "Demonstrated professional experience"
    assert classify_sentence_context("Developed React UI components during internship.", "internships")["evidence_classification"] == "Demonstrated internship experience"
    assert classify_sentence_context("Built a search engine using scikit-learn.", "projects")["evidence_classification"] == "Demonstrated project experience"
    assert classify_sentence_context("Python, FastAPI, PostgreSQL, Docker", "skills")["evidence_classification"] == "Skills-section mention"
    assert classify_sentence_context("Currently learning Kubernetes through online coursework.", "skills")["evidence_classification"] == "Learning or interest"
    assert classify_sentence_context("No experience with Kubernetes or Terraform.", "experience")["evidence_classification"] == "Negated mention"
    assert classify_sentence_context("Assisted with team tasks.", "other")["evidence_classification"] == "Unclear evidence"


def test_jd_parser_categorizes_mandatory_preferred_and_requirements():
    parsed_jd = parse_job_description(SAMPLE_JD_1)
    sd = parsed_jd["structured_data"]
    assert sd["job_title"] == "Senior Python & React Engineer"
    assert sd["has_mandatory_preferred_split"] is True
    assert sd["required_experience_years"] == 3.0
    assert "Python" in sd["required_technical_skills"]
    assert "Kubernetes" in sd["required_technical_skills"]
    assert "spaCy" in sd["preferred_skills"] or "Terraform" in sd["preferred_skills"]
    assert len(sd["requirement_items"]) >= 4

    with pytest.raises(JobDescriptionValidationError):
        parse_job_description("Too short")


def test_xgboost_grouped_training_evaluation_and_shap():
    trained = train_and_evaluate_model(save_artifacts=True)
    metrics = trained["metrics"]
    assert metrics["leakage_verified_disjoint_groups"] is True
    assert metrics["train_samples"] > 0
    assert metrics["validation_samples"] > 0
    assert metrics["test_samples"] > 0
    assert 0.0 <= metrics["macro_f1"] <= 1.0
    assert len(metrics["confusion_matrix"]) == 6
    assert len(metrics["per_class_metrics"]) == 6

    features = {
        "exact_keyword_match": 1.0,
        "alias_match": 0.0,
        "semantic_similarity": 0.88,
        "context_similarity": 0.84,
        "evidence_section_score": 1.0,
        "experience_context_score": 1.0,
        "skill_category_match": 1.0,
        "negation_indicator": 0.0,
        "learning_indicator": 0.0,
        "requirement_importance": 1.0,
    }
    pred = classify_requirement_features(features)
    assert pred["match_classification"] == "Exact match"
    assert pred["calibrated_confidence"] is not None

    shap_items = explain_requirement_prediction(
        pred["feature_vector"], features, pred["predicted_class_idx"]
    )
    assert len(shap_items) > 0
    assert "feature_label" in shap_items[0]


def test_llm_output_validator_and_grounding():
    raw_json = """
    {
      "overall_summary": "Candidate matches Python and FastAPI requirements.",
      "ambiguous_requirement_notes": [
        {
          "requirement_text": "Experience with Kubernetes",
          "interpretation": "Resume shows Docker and Kubernetes production usage.",
          "evidence_sufficiency": "sufficient",
          "grounded_evidence_quote": "Built Kubernetes clusters in 2024"
        }
      ],
      "insufficient_evidence_warnings": [],
      "grounded_in_source_text": true
    }
    """
    validated = validate_and_ground_llm_output(
        raw_json,
        allowed_resume_skills=["Python", "FastAPI", "Docker"],
        source_resume_text="Built FastAPI microservices with Docker.",
    )
    # Ungrounded quote must be cleared and unverified 'sufficient' downgraded
    note = validated.ambiguous_requirement_notes[0]
    assert note.grounded_evidence_quote is None
    assert note.evidence_sufficiency == "partial"

    with pytest.raises(LLMOutputValidationError):
        validate_and_ground_llm_output("not json", allowed_resume_skills=[], source_resume_text="")


def test_hybrid_matching_and_scoring_engine():
    docx_bytes = _make_docx_bytes(SAMPLE_RESUME_PARAGRAPHS)
    parsed_resume = parse_resume_file("Jordan_Resume.docx", docx_bytes, 5 * 1024 * 1024)
    parsed_jd = parse_job_description(SAMPLE_JD_1)

    hybrid_res = run_hybrid_matching(parsed_resume, parsed_jd)
    kw_res = hybrid_res["keyword_result"]
    matched_map = {m.keyword: m for m in kw_res["matched_keywords"]}
    missing_names = {m.keyword for m in kw_res["missing_keywords"]}

    assert "PostgreSQL" in matched_map
    assert "JavaScript" in matched_map
    assert matched_map["JavaScript"].match_type == "normalized"
    assert "Kubernetes" in missing_names
    assert len(hybrid_res["requirement_matches"]) > 0

    score_res = compute_hybrid_score(parsed_resume, parsed_jd, hybrid_res)
    assert 0.0 <= score_res["overall_score"] <= 100.0
    assert "not an official ATS score" in score_res["score_breakdown"].disclaimer
    assert score_res["experience_comparison"].status == "meets_or_exceeds"


def test_api_end_to_end_full_workflow():
    # Use live PostgreSQL if reachable, else isolated SQLite in-memory database so all ORM/API paths execute
    cleanup_override = False
    if not check_db_health():
        test_engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
        Base.metadata.create_all(bind=test_engine)
        with TestingSessionLocal() as seed_sess:
            seed_taxonomy_to_db(seed_sess)

        def override_get_db():
            db = TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        cleanup_override = True

    try:
        with TestClient(app) as client:
            health = client.get("/health")
            assert health.status_code == 200
            assert health.json()["ml_model_loaded"] is True

            eval_resp = client.get("/api/v1/ml/evaluation")
            assert eval_resp.status_code == 200
            assert eval_resp.json()["leakage_verified_disjoint_groups"] is True

            tax_resp = client.get("/api/v1/taxonomy")
            assert tax_resp.status_code == 200
            assert len(tax_resp.json()) >= 40

            docx_bytes = _make_docx_bytes(SAMPLE_RESUME_PARAGRAPHS)
            pdf_bytes = _make_multicolumn_pdf_bytes()

            # 1. Analyze uploaded DOCX + JD 1
            resp1 = client.post(
                "/api/v1/analyze",
                data={"job_description": SAMPLE_JD_1},
                files={
                    "resume_file": (
                        "Jordan_Resume.docx",
                        docx_bytes,
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    )
                },
            )
            assert resp1.status_code == 201, resp1.text
            data1 = resp1.json()
            analysis_id_1 = data1["id"]
            resume_id_1 = data1["resume"]["id"]
            assert data1["overall_score"] > 0
            assert "Kubernetes" in data1["missing_technical_skills"]
            assert "Python" in data1["matched_technical_skills"]
            assert len(data1["requirement_matches"]) > 0
            assert len(data1["skill_category_breakdown"]) >= 6

            # 2. Analyze multi-column PDF + JD 2 (version comparison)
            resp2 = client.post(
                "/api/v1/analyze",
                data={"job_description": SAMPLE_JD_2},
                files={"resume_file": ("Jordan_Resume.pdf", pdf_bytes, "application/pdf")},
            )
            assert resp2.status_code == 201, resp2.text
            data2 = resp2.json()
            analysis_id_2 = data2["id"]
            resume_id_2 = data2["resume"]["id"]

            # 3. Download PDF report
            pdf_dl = client.get(f"/api/v1/analyses/{analysis_id_1}/report.pdf")
            assert pdf_dl.status_code == 200
            assert pdf_dl.headers["content-type"] == "application/pdf"
            assert pdf_dl.content.startswith(b"%PDF")

            # 4. Compare analyses & version deltas
            cmp_resp = client.post(
                "/api/v1/analyses/compare",
                json={"analysis_ids": [analysis_id_1, analysis_id_2]},
            )
            assert cmp_resp.status_code == 200
            cmp_json = cmp_resp.json()
            assert len(cmp_json["analyses"]) == 2
            assert len(cmp_json["version_comparison_deltas"]) == 1
            assert "React" in cmp_json["shared_matched_keywords"]

            # 5. History & 404/400 error checks
            hist = client.get("/api/v1/analyses")
            assert hist.status_code == 200
            assert len(hist.json()) >= 2

            assert client.get(f"/api/v1/analyses/{uuid4()}").status_code == 404
            bad_file = client.post(
                "/api/v1/analyze",
                data={"job_description": SAMPLE_JD_1},
                files={"resume_file": ("notes.txt", b"hello", "text/plain")},
            )
            assert bad_file.status_code == 400

            # 6. Cleanup
            assert client.delete(f"/api/v1/analyses/{analysis_id_1}").status_code == 204
            assert client.delete(f"/api/v1/analyses/{analysis_id_2}").status_code == 204
            assert client.delete(f"/api/v1/resumes/{resume_id_1}").status_code == 204
            assert client.delete(f"/api/v1/resumes/{resume_id_2}").status_code == 204
    finally:
        if cleanup_override:
            app.dependency_overrides.clear()
