# TenderLens — API Documentation

## 1. Overview
TenderLens exposes RESTful APIs for tender document ingestion, requirement analysis, eligibility assessment, risk evaluation, competitiveness analysis, bid/no-bid decision support, and report generation.

## 2. API Configuration

- **Framework:** FastAPI
- **API Style:** REST
- **Data Format:** JSON (with `application/pdf` binary streaming for ReportLab PDF downloads)
- **File Upload Format:** `multipart/form-data`
- **Base URL (Development):** `http://127.0.0.1:8000`
- **Frontend Proxy Prefix (Nginx / Vite):** `/api` (rewritten to `/`)

## 3. Authentication & RBAC
Authentication uses JWT Bearer tokens (`Authorization: Bearer <token>`) signed with HS256 (`PyJWT`) and PBKDF2-SHA256 password hashing.
Roles: `admin`, `bid_manager`, `analyst`, `viewer`.
- `POST /auth/register`, `POST /auth/login`, `GET /auth/me`
- `GET /auth/users`, `PATCH /auth/users/{user_id}/role` (`admin` only)

## 4. Implemented Endpoints

### 4.1 Health & Dashboard
- `GET /` — API metadata
- `GET /health` — API & database connectivity status
- `GET /dashboard/overview` — Aggregated KPIs, recommendation mix, requirement categories, company readiness, and recent analyses

### 4.2 Company Digital Twin (`/companies`)
- `POST /companies/`, `GET /companies/`, `GET /companies/{company_id}`, `PATCH /companies/{company_id}`, `DELETE /companies/{company_id}`
- `GET /companies/{company_id}/twin-summary`
- Sub-resources: `/certifications`, `/projects`, `/resources`, `/past-tenders`

### 4.3 Tenders & Requirement Extraction (`/tenders`)
- `POST /tenders/upload` (`multipart/form-data`)
- `GET /tenders/`, `GET /tenders/{tender_id}`, `GET /tenders/{tender_id}/requirements`
- `POST /tenders/{tender_id}/reprocess`, `DELETE /tenders/{tender_id}`

### 4.4 Decision Intelligence & ReportLab PDF Reports (`/analysis`)
- `POST /analysis/eligibility` & `GET /analysis/tenders/{tender_id}/eligibility?company_id=...`
- `POST /analysis/risks` & `GET /analysis/tenders/{tender_id}/risks?company_id=...`
- `POST /analysis/competitiveness` & `GET /analysis/tenders/{tender_id}/competitiveness?company_id=...`
- `POST /analysis/decision` & `GET /analysis/tenders/{tender_id}/decision?company_id=...`
- `GET /analysis/history` & `GET /analysis/history/{analysis_id}`
- `GET /analysis/reports/{analysis_id}/download` (ReportLab PDF download)
- `GET /analysis/tenders/{tender_id}/report/pdf?company_id=...` (Direct ReportLab PDF generation)

## 5. Standard Error Responses

### 400 — Bad Request
The request is malformed or contains invalid input.

### 401 — Unauthorized
Authentication is required or invalid.

### 403 — Forbidden
The user does not have permission to access the requested resource.

### 404 — Not Found
The requested tender or resource does not exist.

### 413 — Payload Too Large
The uploaded file exceeds the configured size limit.

### 422 — Validation Error
The request failed input validation.

### 500 — Internal Server Error
An unexpected server-side error occurred.

## 6. API Response Principles

- Use consistent JSON response structures.
- Validate all incoming data.
- Return meaningful HTTP status codes.
- Avoid exposing sensitive internal error details.
- Include identifiers to track tender analysis requests.
- Distinguish processing, completed, and failed states.

## 7. API Versioning & Documentation

Interactive OpenAPI / Swagger documentation is served automatically at `/docs` and `/redoc`.

## 8. Implementation Status

All Phase 1, Phase 2, and Phase 3 endpoints listed in Section 4 are implemented and verified by automated tests in `backend/tests/`.