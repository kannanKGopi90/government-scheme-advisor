# User Stories — AI Government Scheme Advisor (India)

## Epic 1: User Authentication & RBAC

### US-01: Citizen Registration
- **As a** citizen
- **I want to** register with my name, email, and password
- **So that** I can save my eligibility profile and access personalized scheme recommendations.
- **Acceptance Criteria**:
  - Email must be unique; duplicate emails return `409 Conflict`.
  - Password must be at least 8 characters and hashed using Argon2.
  - Registration issues a short-lived JWT `access_token` (15m) and an `HttpOnly` `refresh_token` cookie (7d).
  - Default role is `citizen`.

### US-02: Login & Silent Token Refresh
- **As a** registered user (citizen or admin)
- **I want to** stay logged in seamlessly across API calls
- **So that** I am not interrupted while chatting or managing documents.
- **Acceptance Criteria**:
  - `POST /api/v1/auth/login` verifies credentials and sets the `HttpOnly` refresh cookie.
  - When an API call returns `401 Unauthorized`, the frontend automatically calls `POST /api/v1/auth/refresh`, rotates the refresh token, and retries the original request.
  - Revoked or expired refresh tokens force a redirect to `/login`.

### US-03: Role-Based Access Control (RBAC)
- **As a** system administrator
- **I want** admin routes and endpoints to be restricted to users with the `admin` role
- **So that** citizens cannot upload, modify, or delete official scheme documents.
- **Acceptance Criteria**:
  - Any citizen calling `/api/v1/admin/*` or `/api/v1/analytics/*` receives `403 Forbidden`.
  - Frontend `ProtectedRoute` redirects non-admin users away from `/admin/*` routes.

---

## Epic 2: Citizen Eligibility Profile & Recommendations

### US-04: Manage Eligibility Profile
- **As a** citizen
- **I want to** enter and update my age, gender, occupation, state, annual income (INR), and category (General/OBC/SC/ST/EWS)
- **So that** the advisor filters out schemes I am not eligible for.
- **Acceptance Criteria**:
  - `GET /api/v1/profile` and `PUT /api/v1/profile` persist profile attributes in PostgreSQL.
  - Validation rejects negative `annual_income` or `age` outside `0–120`.

### US-05: Personalized Eligibility Recommendations
- **As a** citizen
- **I want to** view a ranked list of Central and State schemes I qualify for with clear explanations
- **So that** I know why I am eligible and what documents I need.
- **Acceptance Criteria**:
  - `POST /api/v1/eligibility/recommend` evaluates the user's profile against scheme rules and RAG context.
  - Each recommendation includes `match_score`, `eligibility_reasons`, `missing_criteria` (if any), and grounded citations.

---

## Epic 3: Scheme Knowledge Base & PDF Ingestion

### US-06: Upload Scheme PDFs
- **As an** admin
- **I want to** upload official Central/State scheme PDFs (including scanned circulars) linked to a scheme record
- **So that** the AI advisor can answer questions from authoritative sources.
- **Acceptance Criteria**:
  - `POST /api/v1/admin/documents/upload` computes SHA-256 to prevent duplicate uploads.
  - File is stored in S3/R2 and a background job is queued in Redis (`status = pending`).

### US-07: Automated Text Extraction, Chunking & Vector Indexing
- **As an** admin
- **I want** uploaded PDFs to be automatically parsed (with OCR fallback), chunked, embedded with Gemini, and indexed in Qdrant
- **So that** both native and scanned government circulars are searchable.
- **Acceptance Criteria**:
  - Worker extracts text via `PyPDF`/`Unstructured` and falls back to Tesseract OCR for image-based pages.
  - Chunks preserve `page_number` and `section_title` and are stored in both PostgreSQL (`document_chunks`) and Qdrant (`indian_schemes_v1` with dense + sparse BM25 vectors).
  - Document status transitions: `pending` → `processing` → `indexed` (or `failed` with `error_message`).

### US-08: Re-index & Delete Documents
- **As an** admin
- **I want to** re-index failed/updated documents or delete obsolete ones
- **So that** the knowledge base stays accurate and clean.
- **Acceptance Criteria**:
  - `POST /api/v1/admin/documents/{id}/reindex` clears old chunks/vectors and re-queues the document.
  - `DELETE /api/v1/admin/documents/{id}` removes the document from PostgreSQL, Qdrant, and object storage.

---

## Epic 4: RAG Chat & Grounded Citations

### US-09: Natural Language Scheme Q&A (Streaming)
- **As a** citizen
- **I want to** ask questions in plain language (e.g., *"Am I eligible for PM-KISAN if I own 1.5 hectares in Maharashtra?"*) and receive streaming answers
- **So that** I get fast, clear guidance without reading 100-page PDFs.
- **Acceptance Criteria**:
  - `POST /api/v1/chat/sessions/{id}/messages` streams tokens via SSE (`status`, `token`, `citations`, `done`).
  - Pipeline performs query expansion, Qdrant hybrid search with profile metadata filters, and reranking before Gemini 2.5 Pro generation.

### US-10: Inline Verifiable Citations
- **As a** citizen
- **I want to** click inline citation markers like `[1]` in the AI response
- **So that** I can inspect the exact scheme document name, page number, section, and quoted snippet.
- **Acceptance Criteria**:
  - Every factual claim about eligibility or benefits includes `[N]` markers mapped to `message_citations` in PostgreSQL.
  - Clicking `[N]` opens the citation drawer/panel with the exact source snippet.

### US-11: Conversation History
- **As a** citizen
- **I want** my past chat sessions and follow-up context to be saved
- **So that** I can ask follow-up questions like *"What documents do I need to apply?"* and revisit previous answers.
- **Acceptance Criteria**:
  - Sessions and messages are persisted in `chat_sessions` and `chat_messages`.
  - Follow-up queries include recent conversation history during query expansion and synthesis.

---

## Epic 5: Admin & Analytics Dashboard

### US-12: Monitor Embeddings & Queue Health
- **As an** admin
- **I want to** see total indexed documents, failed jobs, Qdrant point counts, and Redis queue depth
- **So that** I can detect and resolve ingestion bottlenecks quickly.

### US-13: Usage & Search Analytics
- **As an** admin
- **I want to** view daily chat usage, most popular schemes, and average search latency
- **So that** I can understand citizen demand and optimize system performance.
