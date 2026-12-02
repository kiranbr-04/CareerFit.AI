# CareerFit AI – Advanced Resume & Job Description Matching Analyzer

An explainable NLP + Machine Learning application built exclusively for individual job seekers to compare their resumes (PDF / DOCX) against target job descriptions with evidence-grounded compatibility reports.

## Key Capabilities

- **Multi-Column PDF & DOCX Parsing (`PyMuPDF`, `python-docx`)**: Preserves original text, detects resume sections, handles multi-column PDF block layouts, tracks sentence/page evidence locations, and masks PII (`candidate_name`, `email`, `phone`).
- **Job Description Intelligence**: Classifies mandatory vs. preferred requirements, responsibilities, qualifications, years of experience, and categorized technical skills.
- **Hybrid Keyword & Taxonomy Normalization (`spaCy`, `KeyBERT`, PostgreSQL Taxonomy)**:
  - Normalizes aliases and acronyms (`JS -> JavaScript`, `Postgre SQL -> PostgreSQL`, `Structured Query Language -> SQL`, context-aware `RESTful services -> REST API`).
  - Strictly preserves distinct technologies (`Java != JavaScript`, `Flask != FastAPI`, `MySQL != PostgreSQL`, `Machine Learning != Deep Learning`).
- **4-Component Hybrid Matching Engine**:
  1. Phrase-aware exact & normalized keyword matching with frequency counts
  2. Sentence-level Sentence Transformer (`all-MiniLM-L6-v2`) semantic similarity
  3. 7-class context-based evidence analyzer (`Demonstrated professional experience`, `Demonstrated internship experience`, `Demonstrated project experience`, `Skills-section mention`, `Learning or interest`, `Negated mention`, `Unclear evidence`)
  4. Sentence-level requirement-to-evidence mapping
- **XGBoost Classifier & SHAP Explainability**:
  - Trained on grouped, leakage-free train/validation/test splits with sigmoid probability calibration and genuine test-set evaluation metrics (`/api/v1/ml/evaluation`).
  - Uses `shap.TreeExplainer` for per-requirement and global feature attributions.
- **Structured LLM Integration & Scoring**:
  - Optional Pydantic-validated JSON explanation service for ambiguous/uncertain matches with prompt-injection sanitization and deterministic fallback.
  - Configurable 6-category weighted scoring engine with transparent methodology (explicitly not an official ATS score).
- **Dashboard & Export (`React`, `Recharts`)**: Interactive category charts, SHAP feature contribution bars, expandable filtered evidence cards, resume version & multi-JD comparison, and downloadable PDF reports (`/api/v1/analyses/{id}/report.pdf`).

## Project Architecture

```text
CareerFit.AI/
├── backend/
│   ├── alembic/                  # Database migrations
│   ├── app/
│   │   ├── config.py
│   │   ├── main.py
│   │   ├── database/             # Engine, ORM models, Pydantic schemas, repositories
│   │   ├── routers/              # resume.py, job_description.py, analysis.py, history.py
│   │   ├── services/             # pdf_extractor, docx_extractor, text_preprocessor, parsers, analysis, history
│   │   ├── nlp/                  # skill_normalizer, keyword_extractor (KeyBERT+spaCy), skill_extractor, requirement_classifier, context_analyzer
│   │   ├── matching/             # exact_matcher, semantic_matcher, evidence_matcher, hybrid_matcher, scoring_engine
│   │   ├── ml/                   # classifier, training, evaluation, explainability (XGBoost + SHAP)
│   │   └── llm/                  # explanation_service, output_validator
│   ├── db/init.sql
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── hooks/
│   │   ├── context/
│   │   └── styles/
│   ├── nginx.conf
│   └── Dockerfile
└── docker-compose.yml
```

## Quick Start

### Option 1: Docker Compose (Full Stack)
```bash
docker compose up --build -d
```
- Frontend: `http://localhost:3000`
- Backend API & Swagger docs: `http://localhost:8000/docs`

### Option 2: Local Development
1. Start PostgreSQL (`docker compose up -d postgres` or local PostgreSQL).
2. Backend:
   ```bash
   cd backend
   .venv\Scripts\activate
   alembic upgrade head
   uvicorn app.main:app --reload --port 8000
   ```
3. Frontend:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
4. Run Tests:
   ```bash
   cd backend
   pytest -v
   ```
