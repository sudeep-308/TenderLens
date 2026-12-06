# TenderLens

Enterprise-grade AI Tender Decision Intelligence SaaS platform for analyzing RFP documents, modeling Company Digital Twins, evaluating eligibility, quantifying multi-category risks, scoring competitiveness, recommending Bid / No-Bid decisions, and generating downloadable PDF reports.

## Roadmap Status
- **Phase 1 — Core Infrastructure & Document Intelligence**: Complete
- **Phase 2 — Decision Intelligence & Analytical Engines**: Complete
- **Phase 3 — Interface, Integration & Deployment**: Complete

## Core Capabilities
1. **Authentication & RBAC (`/auth`)**: JWT Bearer authentication (`PyJWT`) and PBKDF2-SHA256 password hashing with role tiers (`admin`, `bid_manager`, `analyst`, `viewer`).
2. **Company Digital Twin (`/companies`)**: Structured modeling of legal identity, financials, certifications, project track record, workforce/equipment resources, geography, past tender outcomes, and readiness scoring.
3. **Tender Ingestion & Requirement Extraction (`/tenders`)**: PDF parsing (`pypdf`) with page-level text extraction and classification into `financial`, `technical`, and `eligibility` requirements with confidence scores and mandatory flags.
4. **Decision Intelligence Engines (`/analysis`)**:
   - **Eligibility Assessment Engine**: Deterministic `PASS` / `FAIL` / `REVIEW` verification with blocking issues and missing evidence.
   - **Risk Analysis Engine**: 6-category risk register (`financial`, `contractual`, `technical`, `operational`, `compliance`, `delivery`) scored by likelihood × impact with mitigations.
   - **Bid Competitiveness & Pricing Engine**: Weighted 6-dimension scoring (`technical_capability`, `relevant_experience`, `financial_capacity`, `resource_availability`, `certification_alignment`, `past_performance`), contract value estimation, and margin guidance.
   - **Bid / No-Bid Decision & Historical Calibration Engine**: Consolidates all pillars into `BID`, `NO-BID`, or `REVIEW_REQUIRED` with confidence score and conditions to win.
   - **AI Explanation & Evidence Engine**: Grounded narrative reasoning and traceable evidence citations (with optional OpenAI enrichment when `OPENAI_API_KEY` is configured).
5. **ReportLab PDF Decision Reports**: Downloadable executive decision report PDFs (`/analysis/reports/{id}/download` & `/analysis/tenders/{id}/report/pdf`).
6. **Enterprise React Dashboard (`frontend/`)**: React 18 + Vite + Tailwind CSS + Recharts SPA featuring Executive Dashboard, Company Digital Twin Manager, Tender & Requirement Explorer, Decision Intelligence Studio, Decision History, and Admin Access Control.

## Architecture

```text
TenderLens/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI application factory & routers
│   │   ├── config.py                # Pydantic settings & JWT/DB/LLM config
│   │   ├── core/security.py         # JWT auth, PBKDF2 hashing, RBAC guards
│   │   ├── database/connection.py   # SQLAlchemy engine (PostgreSQL / SQLite)
│   │   ├── models/                  # Tender, Requirement, Company, User, TenderAnalysisRecord
│   │   ├── schemas/                 # Pydantic v2 request/response contracts
│   │   ├── routes/                  # auth, dashboard, tender, company, analysis, health
│   │   └── services/                # pdf_extractor, requirement_extractor, company_twin,
│   │                                # eligibility_engine, risk_engine, competitiveness_engine,
│   │                                # decision_engine, ai_explainer, report_generator
│   ├── tests/                       # Phase 1, Phase 2, and Phase 3 E2E test suites
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/client.js            # JWT-authenticated API client + PDF blob download
│   │   ├── context/AuthContext.jsx  # Session & active Company Digital Twin state
│   │   ├── components/              # Layout, ScoreBadge, KpiCard
│   │   └── pages/                   # Login, Dashboard, Tenders, TenderDetail,
│   │                                # DecisionStudio, CompanyProfile, History & Admin
│   ├── nginx.conf                   # SPA fallback & /api reverse proxy
│   └── Dockerfile
├── docker-compose.yml               # PostgreSQL + FastAPI Backend + Nginx Frontend
├── DEPLOYMENT_GUIDE.md
└── requirements.txt
```

## Quick Start (Local Development)

### 1. Backend (FastAPI)
```bash
pip install -r requirements.txt
cp .env.example .env
# Optionally set DATABASE_URL=sqlite:///./tenderlens.db for zero-setup local testing
uvicorn backend.app.main:app --reload
```
- API Docs (Swagger UI): `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/health`

### 2. Frontend (React + Vite + Tailwind)
```bash
cd frontend
npm install
npm run dev
```
- Web App: `http://localhost:5173` (automatically proxies `/api/*` to `http://127.0.0.1:8000/*`).
- Click **"Launch Instant Demo Workspace"** on the login page to auto-create an admin session and seed a sample Company Digital Twin.

### 3. Docker Compose (Full Stack + PostgreSQL)
```bash
docker compose up --build -d
```
- Frontend UI: `http://localhost:3000`
- Backend API: `http://localhost:8000/docs`

### 4. Run Automated Tests
```bash
pytest backend/tests -v
```
