# Test Cases — AI Government Scheme Advisor (India)

## 1. Authentication & Security Test Cases

| ID | Title | Type | Preconditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-01** | Citizen registration succeeds | Integration / API | Email not registered | `POST /api/v1/auth/register` with valid `name`, `email`, `password` (≥8 chars) | Returns `201 Created`, `access_token`, `user.role == "citizen"`, and `Set-Cookie: refresh_token` (`HttpOnly`). |
| **TC-02** | Duplicate email registration blocked | Integration / API | User already exists | `POST /api/v1/auth/register` with existing email | Returns `409 Conflict` with error detail. |
| **TC-03** | Argon2 password hashing & verification | Unit | None | Call `hash_password("Pass@123")` and `verify_password()` with right/wrong passwords | Hash differs from plaintext; `verify_password` returns `True` for match, `False` for mismatch. |
| **TC-04** | Refresh token rotation | Integration / API | Valid login session | Call `POST /api/v1/auth/refresh` with valid cookie, then reuse the old cookie | First call returns `200` with new `access_token` + new cookie; reusing old cookie returns `401 Unauthorized`. |
| **TC-05** | RBAC blocks citizen from admin endpoints | Security / API | Logged in as `citizen` | Call `POST /api/v1/admin/documents/upload` with citizen JWT | Returns `403 Forbidden`. |

---

## 2. User Profile & Scheme Discovery Test Cases

| ID | Title | Type | Preconditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-06** | Update citizen eligibility profile | Integration / API | Logged in as `citizen` | `PUT /api/v1/profile` with `age=28`, `state="Maharashtra"`, `annual_income=180000`, `occupation="farmer"`, `category="OBC"` | Returns `200 OK`; subsequent `GET /api/v1/profile` returns updated fields. |
| **TC-07** | Profile validation rejects invalid values | API | Logged in as `citizen` | `PUT /api/v1/profile` with `age=-5` or `annual_income=-100` | Returns `422 Unprocessable Entity`. |
| **TC-08** | Filter schemes by state and keyword | Integration / API | Schemes seeded in DB | `GET /api/v1/schemes?state=Maharashtra&q=KISAN` | Returns matching Maharashtra + Central schemes only. |

---

## 3. Document Ingestion & Vector Indexing Test Cases

| ID | Title | Type | Preconditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-09** | PDF upload enqueues ingestion job | Integration | Admin logged in; scheme exists | Upload valid PDF via `POST /api/v1/admin/documents/upload` | Returns `202 Accepted`; `documents.status == "pending"`; job pushed to Redis. |
| **TC-10** | Duplicate PDF hash rejected | Integration | Same PDF already uploaded | Re-upload identical PDF file | Returns `409 Conflict` without creating duplicate Qdrant vectors. |
| **TC-11** | Scanned PDF triggers OCR fallback | Unit / Worker | Scanned image-only PDF | Run `loader.py` on scanned PDF | OCR extracts text cleanly and preserves `page_number`. |
| **TC-12** | Re-index replaces stale Qdrant vectors | Integration | Document in `indexed` or `failed` state | Call `POST /api/v1/admin/documents/{id}/reindex` | Old `document_chunks` and Qdrant points are deleted; new chunks are indexed. |

---

## 4. RAG Pipeline, Citations & Eligibility Test Cases

| ID | Title | Type | Preconditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-13** | Profile metadata filtering in Qdrant | Unit / RAG | User `state="Karnataka"`, `annual_income=150000` | Build Qdrant filter and query `retriever.py` | Excludes schemes restricted to other states or with `max_income < 150000` (if applicable). |
| **TC-14** | Streaming RAG chat returns grounded citations | E2E / API | Indexed PM-KISAN PDF | `POST /api/v1/chat/sessions/{id}/messages` with *"What is the annual benefit under PM-KISAN?"* | SSE emits `status`, `token`, `citations`, `done`; response contains `[1]` matching `message_citations` in PostgreSQL. |
| **TC-15** | Zero-hallucination guardrail on unknown scheme | RAG Evaluation | No matching docs in Qdrant | Ask about a fictional scheme *"PM-XYZ Space Grant"* | Assistant states it cannot find official information in the knowledge base and fabricates zero citations. |
| **TC-16** | Follow-up question uses conversation history | RAG Evaluation | Prior turn about PM-KISAN | Send follow-up *"What documents are required for it?"* | Query expander resolves *"it"* to PM-KISAN and retrieves PM-KISAN application documents. |
| **TC-17** | Eligibility recommendation returns reasons | Integration / API | Citizen profile saved | Call `POST /api/v1/eligibility/recommend` | Returns ranked schemes with `match_score`, `eligibility_reasons`, and citations. |

---

## 5. Frontend UI & E2E Test Cases

| ID | Title | Type | Preconditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-18** | Unauthenticated user redirected to login | E2E (Playwright) | No active session | Visit `/` or `/profile` | Redirects to `/login`. |
| **TC-19** | Silent token refresh in browser | E2E | Access token expired, valid refresh cookie | Trigger profile save on `/profile` | Frontend refreshes token transparently and completes `PUT /profile` without logging user out. |
| **TC-20** | Admin dashboard route protection | E2E | Logged in as `citizen` | Navigate to `/admin/documents` | Redirects to `/` (Citizen Dashboard). |
