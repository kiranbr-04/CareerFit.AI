"""Regression tests and labelled benchmark dataset measuring precision, recall, F1, and false-positive rate."""

from __future__ import annotations

import io
from typing import List, Tuple

import pytest
from docx import Document

from app.matching.hybrid_matcher import run_hybrid_matching
from app.matching.scoring_engine import compute_hybrid_score
from app.nlp.education_matcher import compare_single_qualification, parse_education_qualifications
from app.services.jd_parser import parse_job_description
from app.services.resume_parser import parse_resume_file


def _docx_from_lines(lines: List[str]) -> bytes:
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _parse_resume_lines(lines: List[str], name: str = "candidate.docx") -> dict:
    return parse_resume_file(name, _docx_from_lines(lines), 5 * 1024 * 1024)


# ---------------------------------------------------------------------------
# 1. Education Matching Regression Tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    ("resume_edu", "jd_edu", "expected_status"),
    [
        ("BCA, Bangalore University, 2023", "Bachelor's degree", "Equivalent"),
        ("BCA, Bangalore University, 2023", "Bachelor of Computer Applications", "Exact match"),
        ("BCA, Bangalore University, 2023", "Bachelor's in Computer Science", "Related; evaluate discipline"),
        ("BCA, Bangalore University, 2023", "Mandatory BTech in Computer Science", "Not automatically equivalent"),
        ("MCA, VTU, 2024", "Master's degree", "Equivalent"),
        ("Polytechnic Diploma in Computer Engineering, 2022", "Bachelor's degree", "Not equivalent"),
    ],
)
def test_structured_education_matching_cases(resume_edu: str, jd_edu: str, expected_status: str):
    cand_quals = parse_education_qualifications([resume_edu], is_jd=False)
    jd_quals = parse_education_qualifications([jd_edu], is_jd=True)
    assert len(cand_quals) >= 1, f"Failed to parse resume qualification: {resume_edu}"
    assert len(jd_quals) >= 1, f"Failed to parse JD qualification: {jd_edu}"
    result = compare_single_qualification(cand_quals[0], jd_quals[0])
    assert result["status"] == expected_status


# ---------------------------------------------------------------------------
# 2. Distinct Technology Non-Equivalence & Evidence Strength Regression Tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    ("resume_skill", "jd_skill", "allow_related"),
    [
        ("Java", "JavaScript", False),
        ("MySQL", "PostgreSQL", True),
        ("Flask", "FastAPI", True),
        ("Machine Learning", "Deep Learning", True),
        ("HTML", "React", True),
    ],
)
def test_distinct_technologies_never_marked_exact_or_equivalent(
    resume_skill: str, jd_skill: str, allow_related: bool
):
    resume = _parse_resume_lines([
        "Alex Rivera",
        "SUMMARY",
        f"Backend developer experienced with {resume_skill}.",
        "WORK EXPERIENCE",
        "Software Engineer | Alpha Corp | Jan 2022 - Present",
        f"Built production backend services using {resume_skill}.",
    ])
    jd = parse_job_description(
        f"""
        Software Engineer
        Required Qualifications:
        - Strong hands-on experience with {jd_skill}.
        """
    )
    hybrid = run_hybrid_matching(resume, jd)
    matched_names = {m.keyword for m in hybrid["keyword_result"]["matched_keywords"]}
    assert jd_skill not in matched_names, f"{jd_skill} falsely matched from {resume_skill}"

    req_match = hybrid["requirement_matches"][0]
    assert req_match.match_classification not in {"Exact match", "Equivalent skill"}
    if allow_related:
        assert req_match.match_classification == "Related skill"
    else:
        assert req_match.match_classification == "Missing"


def test_skills_list_only_receives_lower_evidence_and_insufficient_flag():
    resume_skills_only = _parse_resume_lines([
        "Sam Patel",
        "SKILLS",
        "Python, FastAPI, Docker, PostgreSQL",
        "EDUCATION",
        "BCA, 2023",
    ])
    resume_work_evidenced = _parse_resume_lines([
        "Sam Patel",
        "SKILLS",
        "Python, FastAPI, Docker, PostgreSQL",
        "WORK EXPERIENCE",
        "Backend Engineer | CloudSys | Jan 2022 - Present",
        "Designed and deployed FastAPI microservices in Python with PostgreSQL and Docker.",
        "EDUCATION",
        "BCA, 2023",
    ])
    jd = parse_job_description(
        """
        Backend Python Engineer
        Required Qualifications:
        - Bachelor's degree.
        - Proficiency in Python, FastAPI, PostgreSQL, and Docker.
        """
    )

    h_skills_only = run_hybrid_matching(resume_skills_only, jd)
    s_skills_only = compute_hybrid_score(resume_skills_only, jd, h_skills_only)

    h_work = run_hybrid_matching(resume_work_evidenced, jd)
    s_work = compute_hybrid_score(resume_work_evidenced, jd, h_work)

    # Skills-only candidate must be flagged as insufficient evidence, not Exact match
    skill_reqs = [
        rm for rm in h_skills_only["requirement_matches"]
        if rm.matched_skills and rm.requirement_category != "qualification"
    ]
    assert skill_reqs, "Expected requirement matches with skills detected"
    assert all(rm.match_classification == "Mentioned but insufficient evidence" for rm in skill_reqs)

    # Skills-only technical score must be substantially lower than work-demonstrated score
    assert s_skills_only["technical_skills_score"] < s_work["technical_skills_score"]
    assert s_skills_only["overall_score"] < s_work["overall_score"]


def test_experience_separates_internships_and_never_counts_projects_as_work():
    resume = _parse_resume_lines([
        "Priya Nair",
        "SKILLS",
        "Python, Flask, MySQL",
        "INTERNSHIPS",
        "Software Engineering Intern | DevLabs | Jun 2023 - Aug 2023",
        "Built internal Flask endpoints and MySQL queries.",
        "PROJECTS",
        "E-Commerce Store | Jan 2021 - Dec 2023",
        "Developed full-stack app using Python, Flask, and MySQL.",
        "EDUCATION",
        "BCA, 2023",
    ])
    jd = parse_job_description(
        """
        Backend Engineer
        Required Qualifications:
        - Bachelor's degree.
        - 3+ years of professional software engineering experience.
        - Proficiency in Python and Flask.
        """
    )

    hybrid = run_hybrid_matching(resume, jd)
    scores = compute_hybrid_score(resume, jd, hybrid)
    exp = scores["experience_comparison"]

    # Projects spanning 2021-2023 MUST NOT be counted as 3 years of full-time work experience
    assert (exp.full_time_years or 0.0) == 0.0
    assert exp.internship_years is not None and exp.internship_years > 0.0
    assert exp.project_count >= 1
    assert exp.status in {"below_requirement", "partial_match"}
    assert scores["experience_score"] < 50.0


def test_negated_skill_never_counted_as_matched():
    resume = _parse_resume_lines([
        "Dana Kim",
        "WORK EXPERIENCE",
        "Software Developer | WebCo | Jan 2022 - Present",
        "Built Python services with PostgreSQL; no experience with Kubernetes or Terraform.",
    ])
    jd = parse_job_description(
        """
        Platform Engineer
        Required Qualifications:
        - Experience with Python, PostgreSQL, Kubernetes, and Terraform.
        """
    )
    hybrid = run_hybrid_matching(resume, jd)
    matched = {m.keyword for m in hybrid["keyword_result"]["matched_keywords"]}
    missing = {m.keyword for m in hybrid["keyword_result"]["missing_keywords"]}

    assert "Python" in matched
    assert "PostgreSQL" in matched
    assert "Kubernetes" not in matched
    assert "Terraform" not in matched
    assert "Kubernetes" in missing
    assert "Terraform" in missing


def test_project_section_variants_and_evidence_priority_over_summary():
    resume = _parse_resume_lines([
        "Kiran Dev",
        "SUMMARY",
        "MCA graduate with experience in projects using Python,Java, Flask, JavaScript, React, HTML, CSS, and MySQL.",
        "EXPERIENCE",
        "AI-Based Job Portal System with Smart Recruitment | Python ,React.js, Node.js, Express.js, MongoDB, Flask, Scikit-learn, OpenCV",
        "Built intelligent matching pipelines and backend REST endpoints.",
        "Course Enrollment Web Application | Python, Flask, MySQL, HTML, CSS, JavaScript",
        "Implemented CRUD operations and authentication.",
        "EDUCATION",
        "Master of Computer Applications (MCA), 2024",
    ])
    jd = parse_job_description(
        """
        Full-Stack Developer
        Required Qualifications:
        - Bachelor's degree in Computer Science.
        - Proficiency in Python, React, and JavaScript.
        """
    )
    hybrid = run_hybrid_matching(resume, jd)
    scores = compute_hybrid_score(resume, jd, hybrid)
    exp = scores["experience_comparison"]

    assert exp.project_count >= 2
    assert (exp.full_time_years or 0.0) == 0.0
    skill_req = next(rm for rm in hybrid["requirement_matches"] if "Python" in rm.requirement_text)
    assert skill_req.source_section == "projects"
    assert skill_req.evidence_classification == "Demonstrated project experience"
    assert skill_req.match_classification == "Exact match"


# ---------------------------------------------------------------------------
# 3. Labelled Resume-JD Dataset: Precision, Recall, F1, False-Positive Rate
# ---------------------------------------------------------------------------

# Each entry: (name, resume_lines, jd_text, expected_positives, expected_negatives)
# expected_positives = skills/requirements that MUST be detected as present/matched in resume
# expected_negatives = skills/requirements that MUST NOT be falsely matched (missing or distinct non-equivalent)
LABELLED_DATASET: List[Tuple[str, List[str], str, set[str], set[str]]] = [
    (
        "bca_python_flask_mysql",
        [
            "Rohan Verma",
            "SKILLS",
            "Python, Flask, MySQL, HTML, CSS, Git",
            "WORK EXPERIENCE",
            "Junior Developer | InfoTech | Jan 2023 - Jan 2024",
            "Developed REST APIs with Flask and MySQL; managed code with Git.",
            "EDUCATION",
            "BCA, Delhi University, 2022",
        ],
        """
        Backend Developer
        Required Qualifications:
        - Bachelor's degree.
        - Proficiency in Python, FastAPI, PostgreSQL, JavaScript, React, Git.
        """,
        {"Python", "Git"},
        {"FastAPI", "PostgreSQL", "JavaScript", "React"},
    ),
    (
        "java_spring_no_js",
        [
            "Anita Rao",
            "WORK EXPERIENCE",
            "Backend Engineer | FinBank | Jan 2021 - Present",
            "Engineered microservices using Java, Spring Boot, PostgreSQL, and Docker.",
            "EDUCATION",
            "B.Tech in Computer Science, 2020",
        ],
        """
        Full-Stack Engineer
        Required Qualifications:
        - BTech in Computer Science.
        - Experience in Java, JavaScript, React, PostgreSQL, Docker, Kubernetes.
        """,
        {"Java", "PostgreSQL", "Docker"},
        {"JavaScript", "React", "Kubernetes"},
    ),
    (
        "ml_not_dl_skills_only_k8s",
        [
            "Liam Chen",
            "SKILLS",
            "Python, scikit-learn, Pandas, Kubernetes",
            "WORK EXPERIENCE",
            "Data Analyst | MetricCo | Mar 2022 - Present",
            "Built Machine Learning classification models in Python using scikit-learn and Pandas.",
            "EDUCATION",
            "MCA, Anna University, 2021",
        ],
        """
        Applied ML Engineer
        Required Qualifications:
        - Master's degree.
        - Hands-on experience in Python, Machine Learning, Deep Learning, PyTorch, Docker.
        """,
        {"Python", "Machine Learning"},
        {"Deep Learning", "PyTorch", "Docker"},
    ),
    (
        "html_css_not_react_diploma_not_bachelor",
        [
            "Maya Singh",
            "PROJECTS",
            "Portfolio Website built with HTML and CSS.",
            "INTERNSHIPS",
            "Web Intern | Pixel Studio | Jun 2023 - Aug 2023",
            "Created static landing pages in HTML and CSS.",
            "EDUCATION",
            "Diploma in Web Design, 2023",
        ],
        """
        Frontend React Developer
        Required Qualifications:
        - Bachelor's degree.
        - 2+ years of frontend development experience.
        - Proficiency in React, TypeScript, HTML, CSS, Jest.
        """,
        {"HTML", "CSS"},
        {"React", "TypeScript", "Jest"},
    ),
    (
        "aliases_js_postgres_sklearn",
        [
            "Noah Brooks",
            "WORK EXPERIENCE",
            "Software Engineer | DataWave | Jan 2021 - Present",
            "Built web apps with JS, React.js, Postgres, and sklearn.",
            "EDUCATION",
            "B.Sc. in Computer Science, 2020",
        ],
        """
        Full-Stack Data Engineer
        Required Qualifications:
        - Bachelor's in Computer Science.
        - Proficiency in JavaScript, React, PostgreSQL, scikit-learn, GraphQL.
        """,
        {"JavaScript", "React", "PostgreSQL", "scikit-learn"},
        {"GraphQL"},
    ),
]


def test_labelled_dataset_precision_recall_f1_and_low_fpr():
    tp = 0
    fp = 0
    fn = 0
    tn = 0

    for case_name, resume_lines, jd_text, exp_pos, exp_neg in LABELLED_DATASET:
        resume = _parse_resume_lines(resume_lines, name=f"{case_name}.docx")
        jd = parse_job_description(jd_text)
        hybrid = run_hybrid_matching(resume, jd)

        predicted_matched = {
            m.keyword
            for m in hybrid["keyword_result"]["matched_keywords"]
            if m.match_classification in {"Exact match", "Equivalent skill", "Mentioned but insufficient evidence"}
        }

        for skill in exp_pos:
            if skill in predicted_matched:
                tp += 1
            else:
                fn += 1

        for skill in exp_neg:
            if skill in predicted_matched:
                fp += 1
            else:
                tn += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0

    assert precision >= 0.95, f"Precision too low: {precision:.3f} (tp={tp}, fp={fp})"
    assert recall >= 0.90, f"Recall too low: {recall:.3f} (tp={tp}, fn={fn})"
    assert f1 >= 0.92, f"F1 too low: {f1:.3f}"
    assert fpr <= 0.05, f"False-positive rate too high: {fpr:.3f} (fp={fp}, tn={tn})"
