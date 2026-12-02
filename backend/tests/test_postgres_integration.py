"""PostgreSQL, Alembic migration, normalized schema, auth ownership, and failure-handling integration tests.

Uses a separate isolated PostgreSQL test schema ('careerfit_test') when PostgreSQL is reachable
(or isolated SQLite :memory: fallback) so production data in 'public' is never modified.
"""

from __future__ import annotations

import io
import os
import subprocess
import sys
from pathlib import Path
from uuid import UUID

from docx import Document
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import get_settings
from app.database import Base, get_db
from app.database.models import (
    AnalysisResult,
    AnalysisSkill,
    EducationComparisonRecord,
    EvidenceRecord,
    ExperienceComparisonRecord,
    RequirementMatch,
    User,
)
from app.main import app
from app.nlp.skill_normalizer import seed_taxonomy_to_db

TEST_SCHEMA = "careerfit_test"


def _make_docx(lines: list[str]) -> bytes:
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _prepare_isolated_pg_test_schema() -> str | None:
    """Create/reset an isolated PostgreSQL test schema 'careerfit_test' if local Postgres is reachable."""
    base_url = get_settings().database_url
    if not base_url.startswith("postgresql"):
        return None
    try:
        admin_engine = create_engine(base_url, isolation_level="AUTOCOMMIT", connect_args={"connect_timeout": 3})
        with admin_engine.connect() as conn:
            conn.execute(text(f"DROP SCHEMA IF EXISTS {TEST_SCHEMA} CASCADE"))
            conn.execute(text(f"CREATE SCHEMA {TEST_SCHEMA}"))
        admin_engine.dispose()
        return base_url
    except Exception:
        return None


def test_alembic_migrations_and_full_postgres_workflow():
    pg_url = _prepare_isolated_pg_test_schema()
    backend_dir = Path(__file__).resolve().parents[1]

    if pg_url:
        # Verify Alembic migrations 0001 -> 0002 from scratch on isolated PostgreSQL schema
        env = {
            **os.environ,
            "DATABASE_URL": pg_url,
            "ALEMBIC_TARGET_SCHEMA": TEST_SCHEMA,
            "ALLOW_MODEL_DOWNLOAD": "false",
        }
        res = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=str(backend_dir),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, f"Alembic upgrade head failed: {res.stderr}"

        test_engine = create_engine(
            pg_url,
            pool_pre_ping=True,
            connect_args={"options": f"-csearch_path={TEST_SCHEMA}"},
        )
        insp = inspect(test_engine)
        tables = set(insp.get_table_names(schema=TEST_SCHEMA))
        for expected in {
            "alembic_version",
            "users",
            "resumes",
            "resume_sections",
            "job_descriptions",
            "job_requirements",
            "extracted_skills",
            "skill_aliases",
            "analysis_results",
            "requirement_matches",
            "evidence_records",
            "analysis_skills",
            "education_comparisons",
            "experience_comparisons",
        }:
            assert expected in tables, f"Missing migrated table in {TEST_SCHEMA}: {expected}"
    else:
        test_engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=test_engine)

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    with TestingSessionLocal() as s:
        seed_taxonomy_to_db(s)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            # 1. Register User A & verify salted password hashing
            reg_a = client.post(
                "/api/v1/auth/register",
                json={"name": "Alice Tester", "email": "alice_test@example.com", "password": "StrongPassword123"},
            )
            assert reg_a.status_code == 201, reg_a.text
            token_a = reg_a.json()["access_token"]
            headers_a = {"Authorization": f"Bearer {token_a}"}

            # Register User B for ownership isolation tests
            reg_b = client.post(
                "/api/v1/auth/register",
                json={"name": "Bob Tester", "email": "bob_test@example.com", "password": "AnotherPassword123"},
            )
            assert reg_b.status_code == 201, reg_b.text
            token_b = reg_b.json()["access_token"]
            headers_b = {"Authorization": f"Bearer {token_b}"}

            with TestingSessionLocal() as db:
                alice_row = db.query(User).filter(User.email == "alice_test@example.com").one()
                assert alice_row.password_hash is not None
                assert "StrongPassword123" not in alice_row.password_hash
                assert alice_row.password_hash.startswith("pbkdf2_sha256$")

            # 2. Upload resume as User A
            resume_bytes = _make_docx([
                "Alice Tester",
                "SKILLS",
                "Python, FastAPI, PostgreSQL, Docker, Git",
                "WORK EXPERIENCE",
                "Backend Developer | DataCore | Jan 2021 - Present",
                "Built FastAPI services with PostgreSQL and Docker.",
                "EDUCATION",
                "BCA, Bangalore University, 2020",
            ])
            up_res = client.post(
                "/api/v1/resumes",
                headers=headers_a,
                files={"resume_file": ("alice_cv.docx", resume_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            )
            assert up_res.status_code == 201, up_res.text
            resume_id = up_res.json()["id"]

            # 3. Create JD as User A (with company_name)
            jd_resp = client.post(
                "/api/v1/job-descriptions",
                headers=headers_a,
                json={
                    "job_title": "Python Backend Developer",
                    "company_name": "Acme Cloud",
                    "raw_text": (
                        "Required Qualifications:\n"
                        "- Bachelor's degree in Computer Science.\n"
                        "- 2+ years of Python and FastAPI experience.\n"
                        "- Proficiency in PostgreSQL, Docker, and Git."
                    ),
                },
            )
            assert jd_resp.status_code == 201, jd_resp.text
            jd_id = jd_resp.json()["id"]
            assert jd_resp.json()["company_name"] == "Acme Cloud"

            # 4. Run analysis reusing saved resume_id and job_description_id
            an_resp = client.post(
                "/api/v1/analyze",
                headers=headers_a,
                data={"resume_id": resume_id, "job_description_id": jd_id},
            )
            assert an_resp.status_code == 201, an_resp.text
            analysis_id = an_resp.json()["id"]

            # 5. Verify complete normalized persistence in PostgreSQL
            with TestingSessionLocal() as db:
                aid = UUID(analysis_id)
                ar = db.get(AnalysisResult, aid)
                assert ar is not None
                assert ar.user_id == alice_row.id
                assert ar.analysis_status == "completed"
                assert db.query(AnalysisSkill).filter(AnalysisSkill.analysis_id == aid).count() >= 3
                edu_rec = db.query(EducationComparisonRecord).filter(EducationComparisonRecord.analysis_id == aid).one()
                assert edu_rec.resume_degree is not None
                exp_rec = db.query(ExperienceComparisonRecord).filter(ExperienceComparisonRecord.analysis_id == aid).one()
                assert exp_rec.detected_experience is not None
                assert db.query(RequirementMatch).filter(RequirementMatch.analysis_id == aid).count() >= 1
                assert db.query(EvidenceRecord).join(RequirementMatch).filter(RequirementMatch.analysis_id == aid).count() >= 1

            # 6. History retrieval for User A vs User B isolation
            hist_a = client.get("/api/v1/analyses", headers=headers_a)
            assert hist_a.status_code == 200
            assert any(item["id"] == analysis_id for item in hist_a.json())

            hist_b = client.get("/api/v1/analyses", headers=headers_b)
            assert hist_b.status_code == 200
            assert all(item["id"] != analysis_id for item in hist_b.json())

            # 7. Ownership enforcement: User B cannot read or delete User A's records
            assert client.get(f"/api/v1/analyses/{analysis_id}", headers=headers_b).status_code == 403
            assert client.delete(f"/api/v1/analyses/{analysis_id}", headers=headers_b).status_code == 403
            assert client.delete(f"/api/v1/resumes/{resume_id}", headers=headers_b).status_code == 403
            assert client.delete(f"/api/v1/job-descriptions/{jd_id}", headers=headers_b).status_code == 403

            # 8. User A deletes analysis, JD, and resume -> verify cascade cleanup
            assert client.delete(f"/api/v1/analyses/{analysis_id}", headers=headers_a).status_code == 204
            assert client.delete(f"/api/v1/job-descriptions/{jd_id}", headers=headers_a).status_code == 204
            assert client.delete(f"/api/v1/resumes/{resume_id}", headers=headers_a).status_code == 204

            with TestingSessionLocal() as db:
                aid = UUID(analysis_id)
                assert db.get(AnalysisResult, aid) is None
                assert db.query(AnalysisSkill).filter(AnalysisSkill.analysis_id == aid).count() == 0
                assert db.query(EducationComparisonRecord).filter(EducationComparisonRecord.analysis_id == aid).count() == 0
                assert db.query(ExperienceComparisonRecord).filter(ExperienceComparisonRecord.analysis_id == aid).count() == 0
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()
        if pg_url:
            cleanup_engine = create_engine(pg_url, isolation_level="AUTOCOMMIT")
            with cleanup_engine.connect() as conn:
                conn.execute(text(f"DROP SCHEMA IF EXISTS {TEST_SCHEMA} CASCADE"))
            cleanup_engine.dispose()


def test_database_failure_returns_clean_503_without_leaking_credentials():
    def failing_db():
        raise OperationalError("SELECT 1", {}, Exception("simulated connection failure postgresql://secret"))

    app.dependency_overrides[get_db] = failing_db
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            resp = client.get("/api/v1/analyses")
            assert resp.status_code == 503
            body = resp.json()
            assert "database error" in body["detail"].lower()
            assert "postgresql://" not in body["detail"]
            assert "secret" not in body["detail"]
    finally:
        app.dependency_overrides.clear()
