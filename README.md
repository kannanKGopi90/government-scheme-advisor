# AI Government Scheme Advisor (India)

Production-grade RAG platform helping Indian citizens discover eligible Central and State government schemes.

## Stack
- **Frontend**: React, Vite, TypeScript, Tailwind CSS, Shadcn-style UI, TanStack Query, React Router
- **Backend**: Python, FastAPI (Clean Architecture), SQLAlchemy (Async), Alembic
- **Data**: PostgreSQL (Neon), Qdrant (Qdrant Cloud), Redis (Upstash)
- **AI**: LangChain, Google Gemini 2.5 Pro, Gemini Embeddings

## Quick Start (Local)

1. Copy environment variables:
   ```bash
   cp .env.example .env
   ```
2. Start infrastructure (PostgreSQL, Redis, Qdrant):
   ```bash
   docker compose up -d postgres redis qdrant
   ```
3. Run Backend:
   ```bash
   cd backend
   python -m venv .venv
   # Activate venv, then:
   pip install -e ".[dev]"
   alembic upgrade head
   uvicorn app.main:app --reload
   ```
4. Run Frontend:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
