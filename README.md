# TenderLens

AI-powered tender intelligence platform for analyzing RFP documents, evaluating eligibility, identifying risks, and supporting bid/no-bid decisions.

## Features
- Tender document analysis (PDF ingestion & page-level text extraction)
- Requirement extraction & categorization (financial, technical, eligibility)
- Eligibility evaluation *(Phase 2)*
- Risk assessment *(Phase 2)*
- Bid competitiveness analysis *(Phase 2+)*
- AI-powered bid/no-bid recommendations *(Phase 2+)*

## Tech Stack
- Python & FastAPI
- PostgreSQL & SQLAlchemy
- pypdf (PDF processing)
- NLP / Machine Learning / LLM

## Phase 1 Architecture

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
│   │   ├── routes/
│   │   │   ├── health.py
│   │   │   └── tender.py
│   │   └── services/
│   │       ├── pdf_extractor.py
│   │       └── requirement_extractor.py
│   └── tests/
│       └── test_phase1.py
├── .env.example
├── requirements.txt
└── README.md
```

## Quick Start (Phase 1)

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

4. **Run Phase 1 tests**
   ```bash
   pytest backend/tests/test_phase1.py -v
   ```

## Project Status
Phase 1 (Core Infrastructure & Document Intelligence) implemented — ready for local verification & PostgreSQL setup.
