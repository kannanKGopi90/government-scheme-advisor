# Use Cases — AI Government Scheme Advisor (India)

## UC-01: Citizen Registration & Profile Setup
- **Primary Actor**: Citizen
- **Preconditions**: User is not logged in and has a valid email address.
- **Main Success Scenario**:
  1. Citizen opens `/register` and submits `name`, `email`, and `password`.
  2. Backend validates input, hashes password with Argon2, creates `users` (`role=citizen`) and `user_profiles` records.
  3. Backend returns `access_token` and sets `HttpOnly` `refresh_token` cookie.
  4. Frontend redirects citizen to `/profile`.
  5. Citizen fills in `age`, `gender`, `occupation`, `state`, `annual_income`, and `category`, then clicks **Save Eligibility Profile**.
  6. Backend updates `user_profiles` via `PUT /api/v1/profile`.
- **Alternate / Error Flows**:
  - *4a. Email already exists*: Backend returns `409 Conflict`; UI displays inline error.
  - *5a. Invalid age/income*: Pydantic validation returns `422 Unprocessable Entity`.
- **Postconditions**: Citizen is authenticated and has a persisted eligibility profile.

---

## UC-02: Admin PDF Upload & Async RAG Indexing
- **Primary Actor**: Administrator
- **Preconditions**: Admin is authenticated with `role = admin` and a target `scheme` exists.
- **Main Success Scenario**:
  1. Admin navigates to `/admin/documents` and uploads a scheme PDF linked to a `scheme_id`.
  2. Backend computes SHA-256 hash, uploads raw PDF to S3/R2, creates `documents` row (`status=pending`), and pushes job to Redis.
  3. Backend returns `202 Accepted` with `document_id`.
  4. Ingestion worker picks up job, sets `status=processing`, extracts text via `PyPDF`/`Unstructured` (using Tesseract OCR on scanned pages).
  5. Worker cleans text, splits into overlapping chunks with `page_number` and `section_title`, generates Gemini dense embeddings + BM25 sparse vectors.
  6. Worker upserts vectors + eligibility metadata payloads into Qdrant and saves `document_chunks` in PostgreSQL.
  7. Worker updates `documents.status = indexed` and `indexed_at = NOW()`.
- **Alternate / Error Flows**:
  - *2a. Duplicate PDF hash*: Backend rejects with `409 Conflict` to avoid duplicate vectors.
  - *4a. Corrupt/unreadable PDF*: Worker catches exception, sets `status=failed` and records `error_message`; Admin can retry via `POST /admin/documents/{id}/reindex`.
- **Postconditions**: Scheme document is searchable via Qdrant hybrid search and citable in chat.

---

## UC-03: Profile-Aware RAG Chat with Citations
- **Primary Actor**: Citizen
- **Preconditions**: Citizen is authenticated; at least one scheme document is `indexed`.
- **Main Success Scenario**:
  1. Citizen opens `/chat`, creates/selects a session, and sends a question (e.g., *"Which scholarships can I apply for?"*).
  2. Backend loads citizen's `user_profiles` and recent `chat_messages` for the session.
  3. RAG engine emits SSE `status: expanding_query` and expands the query with Gemini + Indian scheme terminology.
  4. RAG engine builds Qdrant payload filters (`state IN [user.state, 'all']`, `max_income >= user.annual_income`, `is_active = true`).
  5. RAG engine emits `status: searching` and executes Hybrid Search (Dense + BM25 RRF) in Qdrant (`top_k=25`).
  6. RAG engine emits `status: reranking` and reranks candidates down to `top_k=6`.
  7. RAG engine emits `status: generating` and streams Gemini 2.5 Pro tokens (`event: token`) with inline `[1]`, `[2]` markers.
  8. Backend validates citation indices against retrieved chunks, emits `event: citations` and `event: done`, and persists assistant message + `message_citations` + `analytics_events`.
  9. Citizen clicks `[1]` in the UI to view the source document name, page number, and snippet.
- **Alternate / Error Flows**:
  - *5a. No relevant chunks found*: Gemini responds that no matching official scheme guidelines were found in the knowledge base without fabricating eligibility.
  - *7a. Gemini API timeout*: Backend emits an SSE error event and logs latency/failure.
- **Postconditions**: Grounded response and verifiable citations are saved in PostgreSQL.

---

## UC-04: Automated Eligibility Recommendation
- **Primary Actor**: Citizen
- **Preconditions**: Citizen has completed their eligibility profile.
- **Main Success Scenario**:
  1. Citizen opens `/eligibility` and clicks **Check My Eligible Schemes**.
  2. Frontend calls `POST /api/v1/eligibility/recommend`.
  3. Backend queries PostgreSQL `schemes` matching age, income, state, gender, category, and occupation constraints.
  4. Backend retrieves supporting chunks from Qdrant for top candidate schemes and uses Gemini 2.5 Pro to generate structured `eligibility_reasons`, `missing_criteria`, and citations.
  5. Backend logs snapshot in `eligibility_recommendations` and returns ranked schemes.
- **Postconditions**: Citizen receives an explainable list of eligible schemes.

---

## UC-05: Admin Analytics & Re-indexing
- **Primary Actor**: Administrator
- **Preconditions**: Admin is authenticated.
- **Main Success Scenario**:
  1. Admin opens `/admin/analytics` to review daily chat volume, popular schemes, and average search latency (`GET /api/v1/analytics/overview`).
  2. Admin checks `/admin/documents` (`GET /api/v1/admin/embeddings/status`), spots a `failed` document, and clicks **Re-index**.
  3. Backend deletes stale Qdrant points for that `document_id` and enqueues a fresh ingestion job.
- **Postconditions**: Stale/failed embeddings are repaired and analytics reflect live usage.
