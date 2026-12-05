# TenderLens

AI-powered tender intelligence platform for analyzing RFP documents, modeling company capabilities, evaluating eligibility, identifying risks, and supporting bid/no-bid decisions.

## Features
- **Phase 1 — Core Infrastructure & Document Intelligence**
  - Tender document analysis (PDF ingestion & page-level text extraction)
  - Requirement extraction & categorization (`financial`, `technical`, `eligibility`)
- **Phase 2 — Decision Intelligence (In Progress)**
  - **Step 1: Company Digital Twin** *(Implemented)* — Structured company profiles covering financial capacity, technical capabilities, project experience, certifications, available resources, geographical reach, past tender performance, and readiness scoring
  - **Step 2: Eligibility Assessment Engine** *(Next)*
  - Risk Analysis, Competitiveness Scoring, Pricing Intelligence, Bid/No-Bid Engine, AI Explanation Engine, and Historical Learning *(Planned)*

## Tech Stack
- Python & FastAPI
- PostgreSQL & SQLAlchemy
- Pydantic v2
- pypdf (PDF processing)
- NLP / Machine Learning / LLM *(later phases)*

## Current Project Architecture

```text
TenderLens/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database/
│   │   │   └── connection.py
│   │   ├── models/
│   │   │   ├── tender.py
│   │   │   ├── company.py
│   │   │   └── requirement.py
│   │   ├── schemas/
│   │   │   └── company.py
│   │   ├── routes/
│   │   │   ├── health.py
│   │   │   ├── tender.py
│   │   │   └── company.py
│   │   └── services/
│   │       ├── pdf_extractor.py
│   │       ├── requirement_extractor.py
│   │       └── company_twin.py
│   └── tests/
│       ├── test_phase1.py
│       └── test_company_digital_twin.py
├── .env.example
├── requirements.txt
└── README.md
```

## Quick Start

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure PostgreSQL**
   Create the `tenderlens` database in PostgreSQL, then copy `.env.example` to `.env` and update `DATABASE_URL`:
   ```bash
   cp .env.example .env
   ```

3. **Run the FastAPI server**
   ```bash
   uvicorn backend.app.main:app --reload
   ```
   - Home: `http://127.0.0.1:8000/`
   - Health check: `http://127.0.0.1:8000/health`
   - Swagger UI: `http://127.0.0.1:8000/docs`

4. **Run tests**
   ```bash
   pytest backend/tests -v
   ```

## Project Status
- **Phase 1**: Core Infrastructure & Document Intelligence — complete.
- **Phase 2 → Step 1**: Company Digital Twin — implemented (`/companies/` CRUD, sub-resources, and `/twin-summary` readiness scoring).
