"""Domain-specific skill taxonomy, alias mapping, acronym expansion, and spelling normalization."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session


@dataclass(frozen=True)
class CanonicalEntry:
    canonical: str
    category: str  # technical_skill | tool_technology | soft_skill | qualification
    subcategory: str  # programming_language | framework_library | database | cloud_technology | development_tool | ml_ai_concept | soft_skill | qualification
    aliases: Tuple[str, ...]
    case_sensitive_aliases: Tuple[str, ...] = ()
    context_required_aliases: Tuple[str, ...] = ()
    context_cues: Tuple[str, ...] = ()


# Comprehensive, strictly non-conflicting technical skill dictionary & taxonomy
TAXONOMY_ENTRIES: Tuple[CanonicalEntry, ...] = (
    # Programming Languages
    CanonicalEntry("Python", "technical_skill", "programming_language", ("python", "python3", "python 3", "py")),
    CanonicalEntry("JavaScript", "technical_skill", "programming_language", ("javascript", "java script", "ecmascript", "es6", "es2015"), ("JS",)),
    CanonicalEntry("TypeScript", "technical_skill", "programming_language", ("typescript", "type script"), ("TS",)),
    CanonicalEntry("Java", "technical_skill", "programming_language", ("java", "java se", "java ee", "jdk", "core java")),
    CanonicalEntry("C++", "technical_skill", "programming_language", ("c++", "cpp", "c plus plus")),
    CanonicalEntry("C#", "technical_skill", "programming_language", ("c#", "csharp", "c sharp")),
    CanonicalEntry("C", "technical_skill", "programming_language", (), ("C",)),
    CanonicalEntry("Go", "technical_skill", "programming_language", ("golang", "go lang"), ("Go",)),
    CanonicalEntry("Rust", "technical_skill", "programming_language", ("rust", "rustlang")),
    CanonicalEntry("Ruby", "technical_skill", "programming_language", ("ruby",)),
    CanonicalEntry("PHP", "technical_skill", "programming_language", ("php",)),
    CanonicalEntry("Swift", "technical_skill", "programming_language", ("swift",)),
    CanonicalEntry("Kotlin", "technical_skill", "programming_language", ("kotlin",)),
    CanonicalEntry("Scala", "technical_skill", "programming_language", ("scala",)),
    CanonicalEntry("R", "technical_skill", "programming_language", ("r programming", "r language"), ("R",)),
    CanonicalEntry("SQL", "technical_skill", "programming_language", ("sql", "structured query language", "t-sql", "pl/sql", "plsql")),
    CanonicalEntry("HTML", "technical_skill", "programming_language", ("html", "html5", "hypertext markup language")),
    CanonicalEntry("CSS", "technical_skill", "programming_language", ("css", "css3", "scss", "sass", "cascading style sheets")),
    CanonicalEntry("Bash", "technical_skill", "programming_language", ("bash", "shell scripting", "shell script")),
    CanonicalEntry("PowerShell", "technical_skill", "programming_language", ("powershell",)),

    # Frameworks and Libraries
    CanonicalEntry("React", "technical_skill", "framework_library", ("react", "react.js", "reactjs", "react js")),
    CanonicalEntry("Next.js", "technical_skill", "framework_library", ("next.js", "nextjs", "next js")),
    CanonicalEntry("Angular", "technical_skill", "framework_library", ("angular", "angularjs", "angular.js")),
    CanonicalEntry("Vue.js", "technical_skill", "framework_library", ("vue", "vue.js", "vuejs")),
    CanonicalEntry("Redux", "technical_skill", "framework_library", ("redux", "redux toolkit")),
    CanonicalEntry("Tailwind CSS", "technical_skill", "framework_library", ("tailwind", "tailwind css", "tailwindcss")),
    CanonicalEntry("Bootstrap", "technical_skill", "framework_library", ("bootstrap",)),
    CanonicalEntry("Chart.js", "technical_skill", "framework_library", ("chart.js", "chartjs")),
    CanonicalEntry("Recharts", "technical_skill", "framework_library", ("recharts",)),
    CanonicalEntry("FastAPI", "technical_skill", "framework_library", ("fastapi", "fast api")),
    CanonicalEntry("Django", "technical_skill", "framework_library", ("django", "django rest framework", "drf")),
    CanonicalEntry("Flask", "technical_skill", "framework_library", ("flask",)),
    CanonicalEntry("Node.js", "technical_skill", "framework_library", ("node.js", "nodejs", "node js")),
    CanonicalEntry("Express.js", "technical_skill", "framework_library", ("express", "express.js", "expressjs")),
    CanonicalEntry("Spring Boot", "technical_skill", "framework_library", ("spring boot", "spring", "spring mvc")),
    CanonicalEntry(".NET", "technical_skill", "framework_library", (".net", "dotnet", "asp.net", "asp.net core")),
    CanonicalEntry("Ruby on Rails", "technical_skill", "framework_library", ("ruby on rails", "rails")),
    CanonicalEntry("GraphQL", "technical_skill", "framework_library", ("graphql",)),
    CanonicalEntry(
        "REST API",
        "technical_skill",
        "framework_library",
        ("rest api", "rest apis", "restful api", "restful apis", "restful web services"),
        context_required_aliases=("restful services", "restful"),
        context_cues=("api", "service", "services", "backend", "http", "endpoint", "endpoints", "web"),
    ),
    CanonicalEntry("gRPC", "technical_skill", "framework_library", ("grpc",)),
    CanonicalEntry("Microservices", "technical_skill", "framework_library", ("microservices", "microservice architecture")),
    CanonicalEntry("SQLAlchemy", "technical_skill", "framework_library", ("sqlalchemy",)),
    CanonicalEntry("Alembic", "tool_technology", "development_tool", ("alembic",)),
    CanonicalEntry("Prisma", "technical_skill", "framework_library", ("prisma",)),
    CanonicalEntry("Pydantic", "technical_skill", "framework_library", ("pydantic",)),

    # Databases
    CanonicalEntry("PostgreSQL", "technical_skill", "database", ("postgresql", "postgre sql", "postgres", "psql")),
    CanonicalEntry("MySQL", "technical_skill", "database", ("mysql", "my sql")),
    CanonicalEntry("SQLite", "technical_skill", "database", ("sqlite", "sqlite3")),
    CanonicalEntry("MongoDB", "technical_skill", "database", ("mongodb", "mongo db", "mongo")),
    CanonicalEntry("Redis", "technical_skill", "database", ("redis",)),
    CanonicalEntry("Elasticsearch", "technical_skill", "database", ("elasticsearch", "elastic search")),
    CanonicalEntry("Oracle Database", "technical_skill", "database", ("oracle db", "oracle database")),
    CanonicalEntry("Microsoft SQL Server", "technical_skill", "database", ("sql server", "mssql", "microsoft sql server")),
    CanonicalEntry("DynamoDB", "technical_skill", "database", ("dynamodb", "dynamo db")),

    # ML, AI & Data Science (also surfaced in frameworks/concepts)
    CanonicalEntry("Machine Learning", "technical_skill", "ml_ai_concept", ("machine learning",), ("ML",)),
    CanonicalEntry("Deep Learning", "technical_skill", "ml_ai_concept", ("deep learning",), ("DL",)),
    CanonicalEntry("Natural Language Processing", "technical_skill", "ml_ai_concept", ("natural language processing",), ("NLP",)),
    CanonicalEntry("Large Language Models", "technical_skill", "ml_ai_concept", ("large language models", "large language model", "llm", "llms")),
    CanonicalEntry("Computer Vision", "technical_skill", "ml_ai_concept", ("computer vision",)),
    CanonicalEntry("scikit-learn", "technical_skill", "framework_library", ("scikit-learn", "scikit learn", "sklearn")),
    CanonicalEntry("spaCy", "technical_skill", "framework_library", ("spacy",)),
    CanonicalEntry("KeyBERT", "technical_skill", "framework_library", ("keybert",)),
    CanonicalEntry("Sentence Transformers", "technical_skill", "framework_library", ("sentence transformers", "sentence-transformers", "sbert")),
    CanonicalEntry("XGBoost", "technical_skill", "framework_library", ("xgboost", "xg boost")),
    CanonicalEntry("SHAP", "technical_skill", "framework_library", ("shap", "shapley additive explanations")),
    CanonicalEntry("PyTorch", "technical_skill", "framework_library", ("pytorch", "py-torch")),
    CanonicalEntry("TensorFlow", "technical_skill", "framework_library", ("tensorflow", "tensor flow")),
    CanonicalEntry("Keras", "technical_skill", "framework_library", ("keras",)),
    CanonicalEntry("Hugging Face", "technical_skill", "framework_library", ("hugging face", "huggingface", "transformers")),
    CanonicalEntry("Pandas", "technical_skill", "framework_library", ("pandas",)),
    CanonicalEntry("NumPy", "technical_skill", "framework_library", ("numpy",)),
    CanonicalEntry("SciPy", "technical_skill", "framework_library", ("scipy",)),
    CanonicalEntry("NLTK", "technical_skill", "framework_library", ("nltk",)),
    CanonicalEntry("TF-IDF", "technical_skill", "ml_ai_concept", ("tf-idf", "tfidf", "tf idf")),
    CanonicalEntry("Cosine Similarity", "technical_skill", "ml_ai_concept", ("cosine similarity",)),
    CanonicalEntry("Data Analysis", "technical_skill", "ml_ai_concept", ("data analysis", "data analytics")),
    CanonicalEntry("Data Visualization", "technical_skill", "ml_ai_concept", ("data visualization", "data visualisation")),
    CanonicalEntry("Apache Spark", "technical_skill", "framework_library", ("apache spark", "pyspark", "spark")),
    CanonicalEntry("Apache Kafka", "technical_skill", "framework_library", ("apache kafka", "kafka")),
    CanonicalEntry("Airflow", "tool_technology", "development_tool", ("airflow", "apache airflow")),
    CanonicalEntry("Tableau", "tool_technology", "development_tool", ("tableau",)),
    CanonicalEntry("Power BI", "tool_technology", "development_tool", ("power bi", "powerbi")),

    # Cloud Technologies
    CanonicalEntry("AWS", "technical_skill", "cloud_technology", ("aws", "amazon web services", "ec2", "s3", "aws lambda")),
    CanonicalEntry("Google Cloud Platform", "technical_skill", "cloud_technology", ("gcp", "google cloud", "google cloud platform")),
    CanonicalEntry("Microsoft Azure", "technical_skill", "cloud_technology", ("azure", "microsoft azure")),
    CanonicalEntry("Kubernetes", "technical_skill", "cloud_technology", ("kubernetes", "k8s")),
    CanonicalEntry("Terraform", "technical_skill", "cloud_technology", ("terraform",)),
    CanonicalEntry("Serverless", "technical_skill", "cloud_technology", ("serverless",)),

    # Development Tools & DevOps
    CanonicalEntry("Docker", "tool_technology", "development_tool", ("docker", "dockerfile", "docker compose", "docker-compose")),
    CanonicalEntry("Ansible", "tool_technology", "development_tool", ("ansible",)),
    CanonicalEntry("CI/CD", "tool_technology", "development_tool", ("ci/cd", "cicd", "ci cd", "continuous integration", "continuous deployment", "continuous delivery")),
    CanonicalEntry("GitHub Actions", "tool_technology", "development_tool", ("github actions",)),
    CanonicalEntry("Jenkins", "tool_technology", "development_tool", ("jenkins",)),
    CanonicalEntry("Git", "tool_technology", "development_tool", ("git", "github", "gitlab", "bitbucket")),
    CanonicalEntry("Linux", "tool_technology", "development_tool", ("linux", "ubuntu", "unix")),
    CanonicalEntry("Nginx", "tool_technology", "development_tool", ("nginx",)),
    CanonicalEntry("Vite", "tool_technology", "development_tool", ("vite", "vitejs")),
    CanonicalEntry("Webpack", "tool_technology", "development_tool", ("webpack",)),
    CanonicalEntry("PyMuPDF", "tool_technology", "development_tool", ("pymupdf", "fitz")),
    CanonicalEntry("Pytest", "tool_technology", "development_tool", ("pytest",)),
    CanonicalEntry("Jest", "tool_technology", "development_tool", ("jest",)),
    CanonicalEntry("Playwright", "tool_technology", "development_tool", ("playwright",)),
    CanonicalEntry("Selenium", "tool_technology", "development_tool", ("selenium",)),
    CanonicalEntry("Unit Testing", "tool_technology", "development_tool", ("unit testing", "unit tests")),
    CanonicalEntry("Integration Testing", "tool_technology", "development_tool", ("integration testing", "integration tests")),
    CanonicalEntry("Automated Testing", "tool_technology", "development_tool", ("automated testing", "test automation")),
    CanonicalEntry("Agile", "tool_technology", "development_tool", ("agile", "scrum", "kanban")),
    CanonicalEntry("OAuth 2.0", "tool_technology", "development_tool", ("oauth", "oauth2", "oauth 2.0")),
    CanonicalEntry("JWT", "tool_technology", "development_tool", ("jwt", "json web token", "json web tokens")),
    CanonicalEntry("OpenAPI", "tool_technology", "development_tool", ("openapi", "swagger")),
    CanonicalEntry("Postman", "tool_technology", "development_tool", ("postman",)),
    CanonicalEntry("Jira", "tool_technology", "development_tool", ("jira",)),

    # Soft Skills
    CanonicalEntry("Communication", "soft_skill", "soft_skill", ("communication", "written communication", "verbal communication", "interpersonal skills")),
    CanonicalEntry("Problem Solving", "soft_skill", "soft_skill", ("problem solving", "problem-solving", "analytical thinking", "critical thinking")),
    CanonicalEntry("Teamwork", "soft_skill", "soft_skill", ("teamwork", "collaboration", "collaborative", "cross-functional collaboration")),
    CanonicalEntry("Leadership", "soft_skill", "soft_skill", ("leadership", "mentoring", "mentorship", "team leadership")),
    CanonicalEntry("Time Management", "soft_skill", "soft_skill", ("time management", "prioritization", "organizational skills")),
    CanonicalEntry("Adaptability", "soft_skill", "soft_skill", ("adaptability", "fast learner", "continuous learning")),
    CanonicalEntry("Attention to Detail", "soft_skill", "soft_skill", ("attention to detail", "detail-oriented", "detail oriented")),
    CanonicalEntry("Ownership", "soft_skill", "soft_skill", ("ownership", "self-motivated", "initiative", "accountability")),
    CanonicalEntry("Project Management", "soft_skill", "soft_skill", ("project management", "stakeholder management")),

    # Educational Qualifications (kept in taxonomy for DB seeding & broad display; structured matching uses education_matcher)
    CanonicalEntry(
        "Bachelor of Computer Applications (BCA)",
        "qualification",
        "qualification",
        ("bachelor of computer applications", "bachelor in computer applications", "b.c.a.", "b.c.a", "bca"),
    ),
    CanonicalEntry(
        "Master of Computer Applications (MCA)",
        "qualification",
        "qualification",
        ("master of computer applications", "master in computer applications", "m.c.a.", "m.c.a", "mca"),
    ),
    CanonicalEntry(
        "Bachelor's Degree",
        "qualification",
        "qualification",
        ("bachelor's degree", "bachelors degree", "bachelor of science", "bachelor of technology", "bachelor of engineering", "bachelor of arts", "undergraduate degree", "b.sc", "b.tech", "b.e.", "bs degree", "ba degree"),
        ("B.S.", "B.A.", "BS", "BA", "BSc", "BTech", "BE"),
    ),
    CanonicalEntry(
        "Master's Degree",
        "qualification",
        "qualification",
        ("master's degree", "masters degree", "master of science", "master of technology", "master of engineering", "graduate degree", "m.sc", "m.tech", "mba", "ms degree"),
        ("M.S.", "MS", "MSc", "MTech", "MBA", "ME"),
    ),
    CanonicalEntry(
        "Doctoral Degree (PhD)",
        "qualification",
        "qualification",
        ("ph.d", "phd", "doctorate", "doctoral degree", "doctor of philosophy"),
    ),
    CanonicalEntry(
        "Diploma",
        "qualification",
        "qualification",
        ("diploma", "polytechnic diploma", "pg diploma", "post graduate diploma"),
    ),
    CanonicalEntry("Computer Science", "qualification", "qualification", ("computer science", "cs degree", "computing")),
    CanonicalEntry("Software Engineering", "qualification", "qualification", ("software engineering",)),
    CanonicalEntry("Data Science", "qualification", "qualification", ("data science",)),
    CanonicalEntry("Information Technology", "qualification", "qualification", ("information technology", "information systems")),
    CanonicalEntry("Mathematics / Statistics", "qualification", "qualification", ("mathematics", "statistics", "applied mathematics")),
)

# Strictly distinct technology pairs that must NEVER be conflated as equivalent
NON_EQUIVALENT_PAIRS: Tuple[frozenset[str], ...] = (
    frozenset({"java", "javascript"}),
    frozenset({"mysql", "postgresql"}),
    frozenset({"flask", "fastapi"}),
    frozenset({"flask", "django"}),
    frozenset({"fastapi", "django"}),
    frozenset({"machine learning", "deep learning"}),
    frozenset({"html", "react"}),
    frozenset({"html", "css"}),
    frozenset({"react", "angular"}),
    frozenset({"react", "vue.js"}),
    frozenset({"aws", "google cloud platform"}),
    frozenset({"aws", "microsoft azure"}),
    frozenset({"docker", "kubernetes"}),
    frozenset({"c", "c++"}),
    frozenset({"c", "c#"}),
    frozenset({"c++", "c#"}),
    frozenset({"python", "r"}),
)

# Controlled domain-related technologies (related ONLY, never exact or equivalent)
RELATED_SKILLS_MAP: Dict[str, List[Tuple[str, str]]] = {
    "Flask": [
        ("FastAPI", "Both are Python web frameworks, but FastAPI uses async/ASGI & Pydantic while Flask uses WSGI."),
        ("Django", "Both are Python web frameworks, though Django is full-stack batteries-included."),
    ],
    "FastAPI": [
        ("Flask", "Both are lightweight Python API/web frameworks, but distinct in async design and validation."),
        ("Django", "Both are Python backend frameworks, but distinct in architecture and ORM conventions."),
    ],
    "Django": [
        ("FastAPI", "Related Python backend framework, distinct from Django's full-stack architecture."),
        ("Flask", "Related Python web framework, distinct from Django."),
    ],
    "MySQL": [
        ("PostgreSQL", "Both are relational SQL databases, but differ in dialect, extensions, and MVCC behavior."),
        ("SQLite", "Both are relational SQL databases, though SQLite is embedded."),
        ("SQL", "MySQL implements the SQL relational query language."),
    ],
    "PostgreSQL": [
        ("MySQL", "Both are relational SQL databases, but differ in SQL dialect, JSONB, and indexing features."),
        ("SQLite", "Both are relational SQL databases."),
        ("SQL", "PostgreSQL implements the SQL relational query language."),
    ],
    "Machine Learning": [
        ("Deep Learning", "Deep Learning is a neural-network subfield of Machine Learning, not equivalent to general ML."),
        ("scikit-learn", "scikit-learn is a classical Machine Learning library."),
        ("Data Analysis", "Related analytical skillset."),
    ],
    "Deep Learning": [
        ("Machine Learning", "Machine Learning is the broader field; general ML does not prove neural/Deep Learning expertise."),
        ("PyTorch", "PyTorch is a Deep Learning framework."),
        ("TensorFlow", "TensorFlow is a Deep Learning framework."),
    ],
    "HTML": [
        ("React", "React renders UI components into HTML/DOM, but HTML markup alone is not React component engineering."),
        ("CSS", "Complementary frontend web markup/styling technology."),
    ],
    "React": [
        ("Next.js", "Next.js is a React framework, distinct from standalone React."),
        ("Vue.js", "Both are component-based frontend frameworks, but distinct ecosystems."),
        ("Angular", "Both are frontend web frameworks, but distinct ecosystems."),
        ("HTML", "React uses JSX/HTML concepts, but React is a full UI library."),
    ],
    "JavaScript": [
        ("TypeScript", "TypeScript is a statically typed superset of JavaScript."),
        ("Node.js", "Node.js is a server-side JavaScript runtime."),
        ("React", "React is a JavaScript UI library."),
    ],
    "TypeScript": [
        ("JavaScript", "JavaScript is the underlying language, without TypeScript's static type system."),
    ],
    "Java": [
        ("Kotlin", "Both target the JVM, though Kotlin has distinct syntax and null-safety."),
        ("Spring Boot", "Spring Boot is a Java application framework."),
    ],
    "Docker": [
        ("Kubernetes", "Docker builds/runs containers while Kubernetes orchestrates multi-node container clusters."),
    ],
    "Kubernetes": [
        ("Docker", "Docker handles container packaging while Kubernetes handles orchestration."),
    ],
    "AWS": [
        ("Google Cloud Platform", "Both are public cloud platforms, though services and IAM differ."),
        ("Microsoft Azure", "Both are public cloud platforms, though services and tooling differ."),
    ],
    "Google Cloud Platform": [
        ("AWS", "Both are public cloud platforms, though services differ."),
        ("Microsoft Azure", "Both are public cloud platforms, though services differ."),
    ],
    "Microsoft Azure": [
        ("AWS", "Both are public cloud platforms, though services differ."),
        ("Google Cloud Platform", "Both are public cloud platforms, though services differ."),
    ],
    "PyTorch": [
        ("TensorFlow", "Both are deep learning frameworks, but APIs and execution models differ."),
        ("Deep Learning", "PyTorch is used to build Deep Learning models."),
    ],
    "TensorFlow": [
        ("PyTorch", "Both are deep learning frameworks, but APIs and execution models differ."),
        ("Keras", "Keras is a high-level API running on TensorFlow."),
    ],
}


def are_strictly_distinct_unrelated(term_a: str, term_b: str) -> bool:
    """Return True if two terms are look-alike/confusable technologies that must not even be linked as semantic substitutes (e.g. Java vs JavaScript)."""
    pair = frozenset({(term_a or "").strip().lower(), (term_b or "").strip().lower()})
    # Java vs JavaScript must NEVER be suggested as related or equivalent!
    if pair == frozenset({"java", "javascript"}):
        return True
    if pair == frozenset({"c", "c++"}) or pair == frozenset({"c", "c#"}):
        return True
    return False


def are_non_equivalent_distinct(term_a: str, term_b: str) -> bool:
    """Return True if two terms are distinct technologies that must never be marked as Exact or Equivalent."""
    a = (term_a or "").strip().lower()
    b = (term_b or "").strip().lower()
    if a == b:
        return False
    return frozenset({a, b}) in NON_EQUIVALENT_PAIRS


def get_related_skills(canonical_skill: str) -> List[Tuple[str, str]]:
    """Return known domain-related (but non-equivalent) skills and explanation notes."""
    return list(RELATED_SKILLS_MAP.get(canonical_skill, []))


ALIAS_TO_ENTRY: Dict[str, CanonicalEntry] = {}
CASE_SENSITIVE_TO_ENTRY: Dict[str, CanonicalEntry] = {}
CANONICAL_ENTRY_MAP: Dict[str, CanonicalEntry] = {}

for _entry in TAXONOMY_ENTRIES:
    CANONICAL_ENTRY_MAP[_entry.canonical.lower()] = _entry
    ALIAS_TO_ENTRY[_entry.canonical.lower()] = _entry
    for _alias in _entry.aliases:
        ALIAS_TO_ENTRY[_alias.lower()] = _entry
    for _cs in _entry.case_sensitive_aliases:
        CASE_SENSITIVE_TO_ENTRY[_cs] = _entry


def compile_phrase_pattern(term: str, case_sensitive: bool = False) -> re.Pattern[str]:
    """Compile a phrase-aware boundary-safe regex pattern (prevents Java matching JavaScript)."""
    escaped = re.escape(term)
    pattern = rf"(?<![A-Za-z0-9_]){escaped}(?![A-Za-z0-9_])"
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(pattern, flags)


COMPILED_PATTERNS: List[Tuple[CanonicalEntry, str, bool, re.Pattern[str]]] = []
for _entry in TAXONOMY_ENTRIES:
    seen: set[Tuple[str, bool]] = set()
    for _alias in (_entry.canonical, *_entry.aliases):
        key = (_alias.lower(), False)
        if key not in seen:
            seen.add(key)
            COMPILED_PATTERNS.append((_entry, _alias, False, compile_phrase_pattern(_alias, False)))
    for _cs in _entry.case_sensitive_aliases:
        key = (_cs, True)
        if key not in seen:
            seen.add(key)
            COMPILED_PATTERNS.append((_entry, _cs, False, compile_phrase_pattern(_cs, True)))
    for _ctx_alias in _entry.context_required_aliases:
        key = (_ctx_alias.lower(), True)
        if key not in seen:
            seen.add(key)
            COMPILED_PATTERNS.append((_entry, _ctx_alias, True, compile_phrase_pattern(_ctx_alias, False)))


def normalize_term(term: str, context_text: str = "") -> Tuple[str, str, str]:
    """
    Normalize a raw term into (canonical_name, category, subcategory).
    Applies spelling cleanup and context-aware alias normalization without conflating distinct skills.
    """
    cleaned = re.sub(r"\s+", " ", (term or "").strip())
    if not cleaned:
        return "", "domain_keyword", "general"

    if cleaned in CASE_SENSITIVE_TO_ENTRY:
        e = CASE_SENSITIVE_TO_ENTRY[cleaned]
        return e.canonical, e.category, e.subcategory

    lowered = cleaned.lower()
    if lowered in ALIAS_TO_ENTRY:
        e = ALIAS_TO_ENTRY[lowered]
        return e.canonical, e.category, e.subcategory

    # Context-dependent alias normalization (e.g., "RESTful services" -> "REST API" when context supports it)
    combined_ctx = f"{lowered} {context_text.lower()}"
    for entry in TAXONOMY_ENTRIES:
        if lowered in entry.context_required_aliases:
            if any(re.search(rf"\b{re.escape(cue)}\b", combined_ctx) for cue in entry.context_cues):
                return entry.canonical, entry.category, entry.subcategory

    return cleaned, "domain_keyword", "general"


def extract_taxonomy_matches(text: str) -> Dict[str, dict]:
    """
    Extract unique canonical matches from text using phrase-aware boundary matching.
    Tracks frequency counts and surface forms without merging distinct technologies.
    """
    if not text:
        return {}

    found: Dict[str, dict] = {}
    text_lower = text.lower()

    for entry, _alias, requires_ctx, pattern in COMPILED_PATTERNS:
        matches = list(pattern.finditer(text))
        if not matches:
            continue

        if requires_ctx and entry.context_cues:
            # Verify context cue appears in the surrounding window of at least one match
            valid_matches = []
            for m in matches:
                window = text_lower[max(0, m.start() - 80) : min(len(text_lower), m.end() + 80)]
                if any(re.search(rf"\b{re.escape(cue)}\b", window) for cue in entry.context_cues):
                    valid_matches.append(m)
            if not valid_matches:
                continue
            matches = valid_matches

        key = entry.canonical.lower()
        if key not in found:
            found[key] = {
                "canonical": entry.canonical,
                "category": entry.category,
                "subcategory": entry.subcategory,
                "matched_surface_forms": set(),
                "spans": set(),
            }
        for m in matches:
            found[key]["matched_surface_forms"].add(m.group(0))
            found[key]["spans"].add((m.start(), m.end()))

    for item in found.values():
        item["frequency"] = max(1, len(item["spans"]))
        item["matched_surface_forms"] = sorted(item["matched_surface_forms"])
        del item["spans"]
    return found


def seed_taxonomy_to_db(db: Session) -> None:
    """Seed canonical skills and aliases into PostgreSQL if not already present."""
    from sqlalchemy.orm import selectinload
    from app.models.models import ExtractedSkill, SkillAlias

    existing = {
        row.canonical_name: row
        for row in db.query(ExtractedSkill).options(selectinload(ExtractedSkill.aliases)).all()
    }
    created_any = False
    for entry in TAXONOMY_ENTRIES:
        skill = existing.get(entry.canonical)
        if skill is None:
            skill = ExtractedSkill(
                canonical_name=entry.canonical,
                category=entry.category,
                subcategory=entry.subcategory,
                description=f"{entry.subcategory.replace('_', ' ').title()} in CareerFit taxonomy",
            )
            db.add(skill)
            db.flush()
            existing[entry.canonical] = skill
            created_any = True

        existing_aliases = {(a.alias, a.case_sensitive) for a in skill.aliases}
        for alias in entry.aliases:
            if (alias, False) not in existing_aliases:
                db.add(SkillAlias(skill_id=skill.id, alias=alias, case_sensitive=False))
                created_any = True
        for cs_alias in entry.case_sensitive_aliases:
            if (cs_alias, True) not in existing_aliases:
                db.add(SkillAlias(skill_id=skill.id, alias=cs_alias, case_sensitive=True))
                created_any = True
        for ctx_alias in entry.context_required_aliases:
            if (ctx_alias, False) not in existing_aliases:
                db.add(
                    SkillAlias(
                        skill_id=skill.id,
                        alias=ctx_alias,
                        case_sensitive=False,
                        context_hint=",".join(entry.context_cues[:4]),
                    )
                )
                created_any = True

    if created_any:
        db.commit()
