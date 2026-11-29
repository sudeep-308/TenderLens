# TenderLens — Project Structure

## 1. Overview
TenderLens follows a modular project structure designed to separate frontend, backend, AI intelligence, data processing, database management, and documentation components.

## 2. Root Directory

    TenderLens/
    ├── README.md
    ├── requirements.txt
    ├── .gitignore
    ├── SYSTEM_ARCHITECTURE.md
    ├── PROJECT_STRUCTURE.md
    ├── WORKFLOW.md
    ├── API_DOCUMENTATION.md
    ├── DATABASE_SCHEMA.md
    ├── TECHNICAL_DESIGN.md
    ├── backend/
    ├── frontend/
    ├── data/
    ├── models/
    ├── tests/
    └── docs/

## 3. Directory Responsibilities

### backend/
Contains server-side logic, API endpoints, business logic, service orchestration, authentication, and backend configuration.

### frontend/
Contains dashboard UI, tender upload interfaces, analytical visualizations, risk reports, and decision summaries.

### data/
Stores development datasets, sample tender documents, processed data, and evaluation datasets. Sensitive or large files should not be committed.

### models/
Contains trained machine learning models, model configurations, feature-processing pipelines, and model artifacts.

### tests/
Contains unit tests, integration tests, API tests, and validation tests.

### docs/
Contains supplementary documentation, design references, diagrams, and technical resources.

## 4. Proposed Backend Structure

    backend/
    ├── app/
    │   ├── main.py
    │   ├── config.py
    │   ├── api/
    │   ├── core/
    │   ├── services/
    │   ├── intelligence/
    │   ├── document_processing/
    │   ├── database/
    │   ├── schemas/
    │   └── utils/
    └── requirements.txt

## 5. Backend Module Responsibilities

### main.py
Application entry point responsible for initializing the FastAPI application and registering routes.

### config.py
Manages application settings, environment variables, and configuration.

### api/
Contains API endpoints and request-handling logic.

### core/
Contains shared application functionality such as security, logging, exceptions, and common configuration.

### services/
Implements application services and coordinates business operations.

### intelligence/
Contains eligibility evaluation, risk assessment, competitiveness analysis, and bid/no-bid decision logic.

### document_processing/
Handles document ingestion, text extraction, preprocessing, and requirement extraction.

### database/
Contains database connections, models, repositories, and persistence logic.

### schemas/
Defines data validation models and API request/response schemas.

### utils/
Contains reusable helper functions and utilities.

## 6. Frontend Structure

    frontend/
    ├── src/
    │   ├── components/
    │   ├── pages/
    │   ├── services/
    │   ├── hooks/
    │   ├── assets/
    │   └── styles/
    └── public/

## 7. Testing Structure

    tests/
    ├── unit/
    ├── integration/
    └── api/

## 8. Organization Principles

- Separation of concerns.
- Modular and reusable components.
- Clear naming conventions.
- Maintainable code organization.
- Independent testing of core modules.
- Scalable structure for future development.

## 9. Structure Evolution

The proposed structure may evolve as implementation progresses. Modules should be introduced when required by actual functionality rather than creating unnecessary complexity at the beginning.