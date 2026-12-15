# Production Cutover Runbook

## 1. Managed Services Provisioning
1. **Neon PostgreSQL**: Create database `scheme_advisor`; copy connection string (`postgresql+asyncpg://...?ssl=require`).
2. **Upstash Redis**: Create Redis database; copy TLS URL (`rediss://...`).
3. **Qdrant Cloud**: Create cluster; copy `QDRANT_URL` and `QDRANT_API_KEY`.
4. **Cloudflare R2 / AWS S3**: Create bucket `scheme-documents` and API credentials.

## 2. Backend & Worker (Render)
1. Connect GitHub repository using [render.yaml](../../render.yaml).
2. Set environment variables on both `scheme-advisor-api` and `scheme-advisor-worker`:
   - `ENVIRONMENT=production`
   - `SECRET_KEY` (32+ random characters)
   - `DATABASE_URL`, `REDIS_URL`, `QDRANT_URL`, `QDRANT_API_KEY`, `QDRANT_VECTOR_SIZE=3072`
   - `GEMINI_API_KEY`, `GEMINI_CHAT_MODEL=gemini-2.5-pro`, `GEMINI_EMBEDDING_MODEL=models/gemini-embedding-001`
   - `STORAGE_BACKEND=s3`, `S3_ENDPOINT_URL`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `S3_BUCKET_NAME`
   - `CORS_ORIGINS=https://<your-vercel-domain>`
3. Run Alembic migrations and seed the initial admin user:
   ```bash
   alembic upgrade head
   ADMIN_EMAIL=admin@yourdomain.in ADMIN_PASSWORD=<strong-password> python -m app.scripts.seed_admin
   ```

## 3. Frontend (Vercel)
1. Import `frontend/` in Vercel (uses [vercel.json](../../frontend/vercel.json) SPA rewrites).
2. Set `VITE_API_BASE_URL=https://<your-render-api-domain>/api/v1`.

## 4. Verification
- Liveness: `GET https://<api-domain>/api/v1/health` → `200 {"status":"ok"}`
- Readiness: `GET https://<api-domain>/api/v1/health/ready` → `200 {"status":"ready","postgres":"ok","redis":"ok","qdrant":"ok"}`
