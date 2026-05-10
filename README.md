# JobCopilot

A job application tool that generates a fit analysis, tailored CV, and cover letter from a job description.

## How it works

Paste a job description into the analyzer and submit. The backend sends it to Claude alongside your stored base CV, which produces a fit score (STRONG / MODERATE / WEAK / INSUFFICIENT), a list of strengths and gaps, a CV rewritten for that role, and a cover letter. The result is saved to Postgres and, if Google Drive is connected, uploaded as formatted Google Docs into a per-job subfolder.

## Tech stack

- TypeScript — Next.js 16 App Router — frontend UI
- React 19 — component layer
- Tailwind CSS 4 — styling
- Python — FastAPI 0.115 — REST API
- SQLAlchemy 2 (async) + asyncpg — database ORM
- Alembic — schema migrations
- Supabase Postgres — database
- Supabase Auth — ES256 JWT verification
- Anthropic claude-sonnet-4-20250514 — analysis and generation
- Google Drive + Sheets API — document storage and application log

## Local setup

### Backend

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
cp ../.env.example .env
# fill in .env — see Environment variables below

alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
cp ../.env.example .env.development
# fill in .env.development — see Environment variables below

npm run dev
```

## Environment variables

All variables are documented in `.env.example` at the repo root. Copy the relevant section to the right file (`backend/.env` or `frontend/.env.development`) and fill in real values.

| Variable | Where | Purpose |
|---|---|---|
| `DATABASE_URL` | backend | Supabase Postgres connection string (Transaction Pooler, port 6543) |
| `ANTHROPIC_API_KEY` | backend | Key for Claude API calls |
| `GOOGLE_CLIENT_ID` | backend | OAuth 2.0 client ID for Drive integration |
| `GOOGLE_CLIENT_SECRET` | backend | OAuth 2.0 client secret |
| `GOOGLE_REDIRECT_URI` | backend | OAuth callback URL (default: `http://localhost:8000/google/callback`) |
| `SUPABASE_URL` | backend | Supabase project URL, used to fetch JWKS for token verification |
| `SECRET_KEY` | backend | 32-byte hex string for session signing |
| `FRONTEND_URL` | backend | Origin for CORS and OAuth redirects |
| `NEXT_PUBLIC_API_URL` | frontend | Backend base URL |
| `NEXT_PUBLIC_DEV_USER_ID` | frontend | Dev-only UUID that bypasses auth; remove once Google OAuth is wired |

## Demo

[YouTube demo — link pending]

## Contact

GitHub: https://github.com/aricaldoni  
LinkedIn: https://www.linkedin.com/in/aricaldoni/
