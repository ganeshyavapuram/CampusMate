# CampusMate back end

FastAPI app, laid out as described in [docs/folder-structure.md](../docs/folder-structure.md) (ADR-030).

## First-time setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
```

## Run

```bash
uvicorn app.main:app --reload --port 8001
```

- Health check: <http://127.0.0.1:8001/api/v1/health>
- Interactive API docs: <http://127.0.0.1:8001/docs>

Port 8001 is used because 8000 is often taken by Docker. If you change it, also change `apiBaseUrl` in `frontend/campusmate-web/src/environments/environment.development.ts`.

## Tests

```bash
python -m pytest
```

Tests use a temporary SQLite database, never `campusmate.db`.

## Changing the database

Edit a model in `db/models/`, then:

```bash
alembic revision --autogenerate -m "describe the change"
alembic upgrade head
```

Commit the new file in `migrations/versions/` (ADR-017).

## Deploy (DEP-01)

The database runs on Neon and the API on Render, both free (ADR-006, ADR-016). Keep every secret in Render's settings, never in Git (ADR-027).

1. Create a PostgreSQL database on Neon and copy its connection string (`postgresql://…?sslmode=require`).
2. Create its tables from your computer:

   ```bash
   DATABASE_URL="<connection string>" alembic upgrade head
   ```

3. On Render, create a web service from this repository:

   | Setting | Value |
   |---|---|
   | Root directory | `backend` |
   | Build command | `pip install -r requirements.txt` |
   | Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
   | Health check path | `/api/v1/health` |

4. Set these environment variables on Render: `DATABASE_URL`, `OPENROUTER_API_KEY`, `AI_MODEL`, `AI_FALLBACK_MODELS`, `CORS_ORIGINS` (for example `["https://campusmate-f6440.web.app"]`), and `UPLOAD_DIR` with an empty value, because Render wipes its disk (ADR-014). A Firebase service account isn't needed to check sign-ins.
5. Deploy the front end: see [its README](../frontend/campusmate-web/README.md#deploy-dep-01).

Run step 2 again before deploying a version with a new migration. The free service sleeps when idle, so open the site a minute before a demo.
