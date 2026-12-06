# CareerFit – Resume & Job Description Matching Platform

CareerFit is a full-stack career readiness and explainable resume-to-job-description matching application built with **React**, **FastAPI**, **SQLAlchemy**, **Alembic**, and **PostgreSQL** (compatible with local PostgreSQL and **Neon PostgreSQL**).

---

## Project Structure

```text
CareerFit.AI/
├── frontend/
│   ├── public/
│   │   └── favicon.svg
│   ├── src/
│   │   ├── components/           # 3D career canvas, charts, forms, navigation, footer
│   │   ├── context/              # AuthContext and AnalysisContext providers
│   │   ├── hooks/                # Custom React hooks
│   │   ├── layouts/              # Public, Auth, and Dashboard page layouts
│   │   ├── pages/                # Landing, Auth, Dashboard, Analyze, Results, History
│   │   ├── services/             # Backend REST API client (api.js)
│   │   └── styles/               # Global CSS and Tailwind layers
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
│
├── backend/
│   ├── alembic/                  # SQLAlchemy Alembic database migrations
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py             # Environment settings, DATABASE_URL (Neon SSL), SECRET_KEY, CORS
│   │   ├── main.py               # FastAPI initialization, CORS, health & root routes
│   │   ├── database/
│   │   │   ├── __init__.py
│   │   │   └── connection.py     # SQLAlchemy engine, pool config, session dependency, health checks
│   │   ├── models/               # SQLAlchemy ORM models
│   │   ├── schemas/              # Pydantic request & response schemas
│   │   ├── routes/               # API route modules (auth, analysis, resumes, job_descriptions, history)
│   │   ├── services/             # Business logic, PyMuPDF/DOCX parsing, matching orchestration
│   │   ├── utils/                # Argon2id/JWT security utilities and rate limiting
│   │   ├── nlp/                  # Skill normalization, context classification, education matching
│   │   ├── matching/             # Exact, semantic, evidence, hybrid matching & scoring
│   │   ├── ml/                   # XGBoost classifier, SHAP attribution & artifacts
│   │   └── llm/                  # Optional structured LLM explanation & grounding validator
│   ├── db/init.sql
│   ├── tests/
│   ├── .env.example
│   ├── .gitignore
│   └── requirements.txt
│
├── .gitignore
└── README.md
```

---

## Local Development & Testing

### 1. Backend Setup
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # Update DATABASE_URL and SECRET_KEY
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
- API Root: `http://127.0.0.1:8000/`
- Health Check: `http://127.0.0.1:8000/health`
- Swagger Docs: `http://127.0.0.1:8000/docs`

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
- Local UI: `http://localhost:5173` (proxies `/api` and `/health` to `http://127.0.0.1:8000` via `vite.config.js`).

### 3. Run Tests
```bash
cd backend
pytest -v
```

---

## Render & Neon PostgreSQL Deployment

### Database (Neon PostgreSQL)
1. Create a Neon PostgreSQL database and copy its pooled/direct connection string:
   `postgresql://USER:PASSWORD@YOUR-ENDPOINT.neon.tech/neondb?sslmode=require`
2. Run Alembic migrations once against Neon:
   ```bash
   cd backend
   set DATABASE_URL=postgresql+psycopg://USER:PASSWORD@YOUR-ENDPOINT.neon.tech/neondb?sslmode=require
   alembic upgrade head
   ```
   *(Application `config.py` automatically normalizes `postgres://` and `postgresql://` URIs to `postgresql+psycopg://` and enforces `sslmode=require` for `.neon.tech` hosts.)*

### Backend (Render Web Service)
- **Root Directory**: `backend`
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Environment Variables**:
  - `DATABASE_URL`: Neon PostgreSQL URI
  - `SECRET_KEY`: Strong random hex string
  - `CORS_ORIGINS`: Deployed frontend URL (e.g., `https://careerfit-frontend.onrender.com`)
  - `FRONTEND_URL`: Deployed frontend URL
  - `COOKIE_SECURE`: `true`
  - `COOKIE_SAMESITE`: `none` (required for cross-origin HTTPS cookies when frontend and backend are on separate domains)

### Stateless File Handling
Uploaded PDF/DOCX resumes are processed strictly in memory via `PyMuPDF` and `python-docx` without relying on Render's ephemeral local filesystem; extracted text, structured skills, and compatibility reports are stored persistently in PostgreSQL.
