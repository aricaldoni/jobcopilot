# JobCopilot — Project Conventions

## Stack
- Frontend: Next.js 16.2.4 App Router + TypeScript + Tailwind (React 19)
- Backend: FastAPI + SQLAlchemy async + asyncpg (Python 3.14)
- DB: Supabase (Postgres, Transaction Pooler only)
- AI: Anthropic claude-sonnet-4-20250514, max_tokens: 4000

## Project Structure
- frontend/ → deploys to Vercel
- backend/ → deploys to Railway
- No shared packages (types duplicated intentionally)

## Implementation Status
- P0 ✅ Models, async database, Alembic migrations, Supabase connection
- P1 ✅ Analysis endpoint, Claude service, schema matching frontend contract
- P1.5 ✅ Global exception handler, request logging, health+DB ping, input validation
- P2 ✅ Supabase Auth — ES256 JWKS verification, auto-provision on first login
- P3 ✅ Storage API (base CV CRUD, applications history, user preferences)
- P4 ✅ Google Drive/Sheets integration (full: subfolder per job, formatted CV Doc, cover letter Doc, Drive IDs on application)
- P5 🔶 Frontend scaffolded (analyzer/history/CV editor, typed API client) — auth not wired

**P5 next step (start here):**
1. `cd frontend && npm install @supabase/supabase-js`
2. Create `src/lib/supabase.ts` (createBrowserClient)
3. Add Google OAuth login gate: `supabase.auth.signInWithOAuth({ provider: 'google' })`
4. Replace `X-User-Id` in `api.ts` `headers()` with `Authorization: Bearer {session.access_token}`
5. Add `application_id` to `JobAnalysisResponse` (backend + frontend) so history entries use real UUIDs
6. Add Settings view with Google Drive connect button → `GET /google/connect` redirect

## Session Log

### 2026-05-09
**P4 extended** — base Drive integration existed but was missing key pieces per spec:
- `services/google.py`: per-analysis subfolder (`Company — JobTitle`) created inside master folder; CV uploaded as formatted HTML Google Doc (Arial font, blue h1/h2 headings, bold metrics from `**...**` markers); cover letter uploaded as separate Google Doc; sheet row expanded to 8 columns (added Cover Letter URL)
- `models/application.py`: added `drive_subfolder_id`, `drive_cv_doc_id`, `drive_cover_letter_doc_id` columns
- `migrations/versions/2a3b4c5d6e7f_add_drive_ids_to_applications.py`: Alembic migration — applied to Supabase
- `routers/analysis.py`: background task now passes `cover_letter` + `application_id`; Drive IDs written back to DB via `AsyncSessionLocal` inside the background task
- `schemas/application.py`: `ApplicationDetail` exposes all three Drive ID fields

## Backend Conventions
- Async everywhere: AsyncSession, async def on all endpoints
- No hardcoded credentials — all config via pydantic-settings (app/config.py)
- No create_all() — Alembic is the only schema authority
- `professional_name` fallback: resolve as `user.professional_name or user.name` at service layer
- `preferred_language` NULL = auto-detect — never default 'es' at DB level
- `fit_score` values: STRONG | MODERATE | WEAK | INSUFFICIENT (strings, never integers)
- Token usage tracked per analysis: `claude_input_tokens`, `claude_output_tokens` → applications table
- Dev test user ID: `6e69dd5c-97e3-4be1-bce7-a87930830ec2` (seeded, has active base CV)

## Frontend Conventions
- Read `node_modules/next/dist/docs/` before writing frontend code — APIs differ from training data.

## Security Rules
- `.env` is gitignored — never commit credentials
- Never hardcode API keys in Python or TypeScript files
- Use `.env.development` / `.env.production` separately — never skip-permissions with prod creds
- Google API scopes: `drive.file` only (not full drive access)
- SQLAlchemy ORM params only — no string concatenation in queries
- Supabase RLS must be enabled on users, base_cvs, applications before production deploy
- Rotate any key immediately if exposure is suspected

## Cost Controls
- Hard spending limit: $10/month in Anthropic Console
- No API calls on server startup or reload
- Max job_description input: 10,000 characters (validated at endpoint)

## Claude Code Usage
- `--dangerously-skip-permissions`: dev credentials only
- Periodically verify CORS config in main.py hasn't been overwritten
- Check uvicorn logs for silent errors after unattended runs

---

## Known Issues & Solutions (Windows Dev Environment)

### .env files — always use Python to write, never a text editor or PowerShell
BOM/encoding issues cause pydantic-settings to read the entire line as the value.

    python -c "
    with open('.env', 'w', encoding='utf-8') as f:
        f.write('KEY=value\n')
    "

### PowerShell has no && operator
Run commands separately, never chained with &&.

### PowerShell curl is not real curl
Use Python's `urllib` for HTTP tests instead of curl flags.

### Supabase connection
- Use Transaction Pooler only: `aws-1-us-east-1.pooler.supabase.com:6543` (direct IPv6 not available on Argentine ISPs)
- Username format: `postgres.PROJECT_REF`
- `database.py` strips `sslmode` from URL, passes `{"ssl": "require"}` via connect_args
- asyncpg + Transaction Pooler requires `prepared_statement_cache_size=0`

Working DATABASE_URL format:
    DATABASE_URL=postgresql://postgres.PROJECT_REF:PASSWORD@aws-1-us-east-1.pooler.supabase.com:6543/postgres?sslmode=require

### Alembic migrations — always use psycopg2, never asyncpg
Strip `?sslmode=require` and pass `sslmode=require` as keyword arg in env.py.

### Python 3.14 venv
Do NOT run `pip install -r requirements.txt` with strict pins — `pydantic-core==2.33.1` requires
PyO3 ≤ 3.13 and will fail to build. The existing `.venv` has compatible newer versions; leave it.

### Model imports in scripts
Always import ALL models before instantiating any (SQLAlchemy needs full relationship registry):

    from app.models.user import User
    from app.models.base_cv import BaseCV
    from app.models.application import Application

## Standard Session Commands
- Start of session: `/status`
- End of session: `/wrap`
