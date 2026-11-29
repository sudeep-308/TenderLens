# TenderLens — API Documentation

## 1. Overview
TenderLens exposes RESTful APIs for tender document ingestion, requirement analysis, eligibility assessment, risk evaluation, competitiveness analysis, bid/no-bid decision support, and report generation.

## 2. API Configuration

- **Framework:** FastAPI
- **API Style:** REST
- **Data Format:** JSON
- **File Upload Format:** Multipart/form-data
- **Base URL (Development):** `http://localhost:8000`
- **API Prefix:** `/api/v1`

## 3. Authentication
Authentication and authorization are planned to protect user-specific tender documents, company profiles, reports, and decision records.

## 4. API Endpoints

### 4.1 Health Check

**Endpoint:** `GET /health`

**Purpose:** Checks whether the backend service is running.

**Example Response:**
```json
{
  "status": "healthy",
  "service": "TenderLens"
}
```

### 4.2 Upload Tender

**Endpoint:** `POST /api/v1/tenders/upload`

**Purpose:** Uploads and validates a tender document.

**Request Content-Type:** `multipart/form-data`

**Request Parameters:**
- `file`: Tender document.

**Example Response:**
```json
{
  "tender_id": "TND-1001",
  "filename": "sample_tender.pdf",
  "status": "uploaded"
}
```

### 4.3 Analyze Tender

**Endpoint:** `POST /api/v1/tenders/{tender_id}/analyze`

**Purpose:** Initiates document processing and tender intelligence analysis.

**Example Response:**
```json
{
  "tender_id": "TND-1001",
  "status": "analysis_started"
}
```

### 4.4 Get Tender Details

**Endpoint:** `GET /api/v1/tenders/{tender_id}`

**Purpose:** Retrieves tender metadata and processing status.

### 4.5 Get Extracted Requirements

**Endpoint:** `GET /api/v1/tenders/{tender_id}/requirements`

**Purpose:** Retrieves categorized tender requirements.

**Example Response:**
```json
{
  "tender_id": "TND-1001",
  "requirements": [
    {
      "category": "technical",
      "description": "Required technical qualification",
      "mandatory": true,
      "status": "pending_verification"
    }
  ]
}
```

### 4.6 Eligibility Assessment

**Endpoint:** `GET /api/v1/tenders/{tender_id}/eligibility`

**Purpose:** Retrieves eligibility evaluation results.

### 4.7 Risk Analysis

**Endpoint:** `GET /api/v1/tenders/{tender_id}/risks`

**Purpose:** Retrieves identified tender risks and severity assessments.

### 4.8 Competitiveness Analysis

**Endpoint:** `GET /api/v1/tenders/{tender_id}/competitiveness`

**Purpose:** Retrieves the company's competitiveness assessment for the tender.

### 4.9 Bid/No-Bid Recommendation

**Endpoint:** `GET /api/v1/tenders/{tender_id}/decision`

**Purpose:** Retrieves the consolidated bid/no-bid recommendation and its supporting rationale.

**Example Response:**
```json
{
  "tender_id": "TND-1001",
  "recommendation": "BID",
  "confidence": 0.82,
  "reasons": [
    "Mandatory eligibility criteria appear satisfied",
    "Strong technical alignment",
    "Manageable risk exposure"
  ]
}
```

### 4.10 Generate Report

**Endpoint:** `POST /api/v1/tenders/{tender_id}/report`

**Purpose:** Generates a consolidated tender analysis report.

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

## 7. API Versioning

Endpoints use the `/api/v1` prefix to support future API changes and backward compatibility.

## 8. Implementation Status

Endpoints described in this document represent the planned API contract. Actual availability depends on backend implementation and testing.