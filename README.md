# TaskPilot AI Enterprise

Independent multi-tenant project management and workforce intelligence platform.

## Phase 1 status

- Python 3.12 virtual environment
- FastAPI backend with versioned `/api/v1` routing
- React, TypeScript, Vite, Tailwind, TanStack Query, React Hook Form, Zod, and Recharts
- PostgreSQL and Redis Docker services
- SQLAlchemy async foundation and Alembic migration configuration
- Health endpoint and backend test skeleton

## Run locally

From the repository root:

```powershell
docker compose up -d postgres redis
.\.venv\Scripts\Activate.ps1
$env:PYTHONPATH = "$PWD\backend"
python -m uvicorn app.main:app --reload --app-dir backend
```

In a second terminal:

```powershell
cd frontend
npm.cmd run dev
```

Open `http://localhost:5173` and `http://localhost:8000/docs`.
