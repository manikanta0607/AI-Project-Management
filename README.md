# AI Project Management Enterprise

Independent multi-tenant project management and workforce intelligence platform.

## Phase 1 status

- Python 3.12 virtual environment
- FastAPI backend with versioned `/api/v1` routing
- React, TypeScript, Vite, Tailwind, TanStack Query, React Hook Form, Zod, and Recharts
- PostgreSQL and Redis Docker services
- SQLAlchemy async foundation and Alembic migration configuration
- Health endpoint and backend test skeleton

## Run locally

For local development without Docker/PostgreSQL, from the repository root:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-backend-dev.ps1
```

In a second terminal:

```powershell
cd frontend
npm.cmd run dev
```

Open `http://localhost:5173` and `http://localhost:8000/docs`.

The local script creates/updates `backend\taskpilot-dev.db` using Alembic. This SQLite database is for development only; production remains PostgreSQL-based.

## Manager project workflow

After signing in, open **Projects** from the workspace navigation. Enter a project name, optionally select a client, paste the requirements, and choose **Analyze requirements**. Review the estimate, proposed modules, risks, and clarification questions before creating a draft project. A company administrator or manager can approve the draft from the Project directory; approval changes its status to active.

Requirement analysis uses a deterministic fallback unless an AI provider is configured. The UI identifies which analysis source was used.

The **Manager** page also shows tenant-scoped activity totals for projects, open and blocked tasks, logged hours, and active allocations, plus delivery risks reported by blocked tasks and daily updates.

The **Projects** directory shows task completion, to-do, in-progress, review, blocked, unassigned, and logged-hour totals per project. Cancelled tasks are reported separately and excluded from the completion denominator. These summaries refresh after task or work-log changes. Use **Export project report (CSV)** to download the current tenant's project statuses and delivery metrics.

Open **Tasks** to create and assign work, generate one task per analyzed project module, update task status, and record employee work logs. Module task generation skips tasks already generated for that module so it can be safely repeated.

Employees can open **Employee** to see tasks assigned to their profile, update task status, and log work. Employee records are linked to an existing account in the same organization by user ID or sign-in email; managers should use the employee's account email when creating the profile.

To set up an employee account, a company administrator or manager can create a setup link from that employee's row in **Manager**. Share the one-time link with the employee; it expires after seven days and the employee chooses their own password (minimum 12 characters). The app does not send email, so the manager must share the link securely. After setup, the employee is signed in and can use **Employee**.

Open **Team allocation** to rank employees against required skills, create a draft project staffing plan, and approve it after review. Re-optimizing replaces overlapping unapproved plans; approved allocations are protected.
