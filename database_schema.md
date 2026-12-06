# TenderLens — Database Schema

## 1. Overview
TenderLens uses a structured database to store tender information, company profiles, extracted requirements, analytical assessments, identified risks, and bid/no-bid decisions.

## 2. Database Technology

- **Database:** PostgreSQL (with SQLite support for local dev/testing)
- **ORM:** SQLAlchemy
- **Data Model:** Relational
- **Primary Key Strategy:** Auto-incrementing Integer IDs
- **Relationship Strategy:** Foreign keys (`ON DELETE CASCADE` / `SET NULL`) and indexed lookup columns

## 3. Implemented Tables
- `users`: Authenticated accounts (`id`, `full_name`, `email`, `hashed_password`, `role`, `is_active`, `default_company_id`, timestamps)
- `companies`: Company Digital Twin profiles (identity, financial capacity, technical domains/stack, geography, past win counters)
- `company_certifications`, `company_projects`, `company_resources`, `past_tender_outcomes`: Digital Twin child tables
- `tenders`: Uploaded RFP PDFs, page-level text (`pages_data` JSON), status
- `requirements`: Extracted requirements (`category`, `title`, `description`, `page_number`, `mandatory`, `keywords_matched`, `confidence_score`)
- `tender_analysis_records`: Persisted Phase 2/3 consolidated Bid/No-Bid evaluations (`eligibility_status`, `eligibility_score`, `overall_risk_score`, `risk_level`, `competitiveness_score`, `recommendation`, `confidence_score`, `estimated_bid_value`, `recommended_margin_pct`, `analysis_payload` JSON, `report_path`)

## 3. Core Entities

### 3.1 Users
Stores registered user information and access-related metadata.

**Fields:**
- user_id (UUID, Primary Key)
- name (VARCHAR)
- email (VARCHAR, Unique)
- role (VARCHAR)
- created_at (TIMESTAMP)

### 3.2 Company Profiles
Stores company qualifications, financial information, capabilities, certifications, and business experience.

**Fields:**
- company_id (UUID, Primary Key)
- user_id (UUID, Foreign Key)
- company_name (VARCHAR)
- industry (VARCHAR)
- financial_capacity (NUMERIC)
- experience_years (INTEGER)
- certifications (JSONB)
- technical_capabilities (JSONB)
- created_at (TIMESTAMP)
- updated_at (TIMESTAMP)

### 3.3 Tenders
Stores tender metadata and document-processing status.

**Fields:**
- tender_id (UUID, Primary Key)
- company_id (UUID, Foreign Key)
- title (VARCHAR)
- reference_number (VARCHAR)
- issuing_authority (VARCHAR)
- estimated_value (NUMERIC)
- submission_deadline (TIMESTAMP)
- document_path (TEXT)
- processing_status (VARCHAR)
- created_at (TIMESTAMP)
- updated_at (TIMESTAMP)

### 3.4 Tender Requirements
Stores requirements extracted from tender documents.

**Fields:**
- requirement_id (UUID, Primary Key)
- tender_id (UUID, Foreign Key)
- category (VARCHAR)
- description (TEXT)
- mandatory (BOOLEAN)
- source_page (INTEGER)
- evidence_text (TEXT)
- verification_status (VARCHAR)
- created_at (TIMESTAMP)

### 3.5 Eligibility Assessments
Stores company eligibility evaluation results for individual tender requirements.

**Fields:**
- assessment_id (UUID, Primary Key)
- tender_id (UUID, Foreign Key)
- requirement_id (UUID, Foreign Key)
- company_id (UUID, Foreign Key)
- evaluation_status (VARCHAR)
- score (NUMERIC)
- explanation (TEXT)
- evaluated_at (TIMESTAMP)

### 3.6 Risk Assessments
Stores identified tender risks and associated evaluations.

**Fields:**
- risk_id (UUID, Primary Key)
- tender_id (UUID, Foreign Key)
- category (VARCHAR)
- description (TEXT)
- severity (VARCHAR)
- likelihood (VARCHAR)
- mitigation (TEXT)
- evidence_reference (TEXT)
- created_at (TIMESTAMP)

### 3.7 Competitiveness Assessments
Stores the company's capability alignment and competitiveness analysis.

**Fields:**
- competitiveness_id (UUID, Primary Key)
- tender_id (UUID, Foreign Key)
- company_id (UUID, Foreign Key)
- score (NUMERIC)
- strengths (JSONB)
- gaps (JSONB)
- explanation (TEXT)
- evaluated_at (TIMESTAMP)

### 3.8 Bid Decisions
Stores final bid/no-bid recommendations and their supporting rationale.

**Fields:**
- decision_id (UUID, Primary Key)
- tender_id (UUID, Foreign Key)
- company_id (UUID, Foreign Key)
- recommendation (VARCHAR)
- confidence_score (NUMERIC)
- decision_rationale (TEXT)
- created_at (TIMESTAMP)

### 3.9 Analysis Reports
Stores generated analytical reports and their metadata.

**Fields:**
- report_id (UUID, Primary Key)
- tender_id (UUID, Foreign Key)
- report_type (VARCHAR)
- report_path (TEXT)
- generated_at (TIMESTAMP)

## 4. Entity Relationships

- One user can own multiple company profiles.
- One company can be associated with multiple tenders.
- One tender can contain multiple requirements.
- One requirement can have multiple assessment records over time.
- One tender can have multiple identified risks.
- One tender can have multiple competitiveness assessments.
- One tender can have multiple bid decision records.
- One tender can generate multiple reports.

## 5. Data Integrity

- Primary keys uniquely identify records.
- Foreign keys maintain relationships between entities.
- Unique constraints prevent duplicate user accounts.
- Required fields enforce essential data completeness.
- Appropriate indexes support common queries.
- Timestamps track record creation and updates.
- Validation prevents invalid assessment statuses and scores.

## 6. Data Security

- Sensitive company information must be access-controlled.
- Credentials must never be stored directly in database records.
- Database connection strings must be stored in environment variables.
- Uploaded tender documents should be stored securely.
- Access to company financial and tender data should be restricted.

## 7. Future Enhancements

- Historical bidding performance.
- Tender version tracking.
- Audit logs for decision changes.
- Vector storage for semantic retrieval.
- Document-level evidence indexing.
- Multi-company and multi-user collaboration.
- Analysis history and model version tracking.

## 8. Schema Evolution

The database schema may evolve as features are implemented. Migrations should be used to maintain schema changes, preserve existing data, and ensure compatibility across application versions.