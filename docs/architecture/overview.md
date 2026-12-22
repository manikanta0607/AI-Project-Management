# Phase 1 Architecture

## Runtime

- Frontend: React, TypeScript, Vite, Tailwind CSS
- API: Python 3.12 and FastAPI
- Database: PostgreSQL with SQLAlchemy and Alembic
- Cache and jobs: Redis and Celery
- API format: JSON under `/api/v1`

## Tenant isolation

Every tenant-owned model will contain `organization_id`. Repository and service queries will require the authenticated organization context, and authorization checks will be enforced independently of frontend behavior.

## Security layers

Planned controls include JWT access and refresh tokens, Argon2 password hashing, role and permission checks, validated Pydantic schemas, CORS restrictions, rate limiting, audit events, secure secrets, and support-access approval.

## Next phase

Phase 2 will add organization, role, permission, user, and tenant-context database models with migrations and tenant-isolation tests.
