# TenderLens — Technical & Deployment Guide

## 1. System Overview
TenderLens is packaged as a three-tier containerized SaaS application:
1. **Frontend (`tenderlens-frontend`)**: React 18 + Tailwind CSS + Recharts SPA compiled via Vite and served by Nginx (`frontend/Dockerfile`, `frontend/nginx.conf`). Nginx serves static assets and reverse-proxies `/api/*` requests directly to the FastAPI backend.
2. **Backend (`tenderlens-backend`)**: FastAPI + Uvicorn + SQLAlchemy + ReportLab (`backend/Dockerfile`), exposing REST endpoints for auth, dashboard aggregation, tender PDF ingestion, Company Digital Twin management, Phase 2 decision intelligence engines, and PDF report generation.
3. **Database (`tenderlens-db`)**: PostgreSQL 16 (`postgres:16-alpine`) with persistent Docker volume storage (`tenderlens_pgdata`).

---

## 2. Environment Configuration
Copy `.env.example` to `.env` (or configure secrets in your cloud orchestrator) before deploying:

| Variable | Description | Production Recommendation |
| --- | --- | --- |
| `DATABASE_URL` | SQLAlchemy DB URI (`postgresql://...`) | Use strong credentials & managed PostgreSQL in cloud |
| `JWT_SECRET_KEY` | Signing secret for HS256 JWT tokens | Generate 64-char random hex secret |
| `JWT_EXPIRE_MINUTES` | Token lifetime in minutes | `1440` (24 hours) or `480` (8 hours) |
| `REQUIRE_AUTH` | Enforce JWT authentication on all API routes | `true` in production (`docker-compose.yml` defaults to `true`) |
| `OPENAI_API_KEY` | Optional OpenAI key for LLM narrative enrichment | Leave blank for deterministic grounded mode, or set key |
| `OPENAI_MODEL` | OpenAI model name when key is provided | `gpt-4o-mini` |
| `UPLOAD_DIR` | Directory for uploaded tender PDFs | `/app/uploads` (backed by persistent volume) |
| `REPORTS_DIR` | Directory for generated ReportLab PDFs | `/app/reports` (backed by persistent volume) |
| `MAX_UPLOAD_SIZE_MB` | Maximum allowed PDF upload size | `25` |

---

## 3. Containerized Deployment (Docker Compose)

1. **Build and launch all services**:
   ```bash
   docker compose up --build -d
   ```
2. **Verify service health**:
   ```bash
   docker compose ps
   curl http://localhost:8000/health
   ```
3. **Access the platform**:
   - Web UI: `http://localhost:3000`
   - FastAPI Swagger UI: `http://localhost:8000/docs`
4. **Stop services (preserving volumes)**:
   ```bash
   docker compose down
   ```

---

## 4. Cloud Hosting Guidelines (AWS / GCP / Azure / Render / Railway)
- **Backend Container**: Build from repo root using `backend/Dockerfile`. Set `PORT=8000`, `REQUIRE_AUTH=true`, a secret `JWT_SECRET_KEY`, and connect `DATABASE_URL` to a managed PostgreSQL instance (RDS, Cloud SQL, Neon, or Supabase). Attach persistent block storage or mount `/app/uploads` and `/app/reports` (or extend storage helpers to S3/GCS).
- **Frontend Container**: Build `frontend/Dockerfile` or deploy `frontend/dist/` to Vercel/Netlify/Cloudflare Pages. If hosted on a separate domain from the backend, set `VITE_API_URL=https://api.your-domain.com` at build time and configure `allow_origins` in `backend/app/main.py` CORS middleware to your frontend domain.
- **Database Initialization**: On FastAPI startup, `lifespan()` runs `init_db()` (`Base.metadata.create_all`), creating tables (`users`, `companies`, `company_certifications`, `company_projects`, `company_resources`, `past_tender_outcomes`, `tenders`, `requirements`, `tender_analysis_records`) automatically.

---

## 5. Verification & End-to-End Testing
Run the complete backend unit & integration test suite:
```bash
pytest backend/tests -v
```
Covered suites:
- `backend/tests/test_phase1.py`: PDF extraction, requirement categorization, tender CRUD.
- `backend/tests/test_company_digital_twin.py`: Company Digital Twin CRUD, sub-resources, readiness scoring.
- `backend/tests/test_eligibility_engine.py`: Deterministic PASS/FAIL/REVIEW eligibility assessment.
- `backend/tests/test_phase2_engines.py`: Risk Engine, Competitiveness & Pricing Engine, Bid/No-Bid Decision Engine, AI Explanation Engine.
- `backend/tests/test_phase3_end_to_end.py`: JWT registration/login, RBAC permission boundaries (`admin`, `bid_manager`, `analyst`, `viewer`), Dashboard overview, analysis persistence, and ReportLab PDF binary verification.

Verify the frontend production bundle:
```bash
cd frontend
npm install
npm run build
```
