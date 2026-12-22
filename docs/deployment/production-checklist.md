# Production Preparation Checklist

Before deployment:

1. Copy `.env.production.example` to a secret-managed environment file.
2. Replace all placeholder database and JWT secrets.
3. Set the public frontend origin explicitly in `CORS_ORIGINS`.
4. Start PostgreSQL and Redis and apply migrations.
5. Configure the AI provider URL, key, and model only through server-side secrets.
6. Configure TLS and DNS in front of the Nginx container.
7. Configure external monitoring, log shipping, and backups.
8. Replace the in-memory rate limiter with Redis-backed distributed limiting.
9. Add an email provider for verification and password reset delivery.
10. Complete migration against a live PostgreSQL instance before release.

## Run migrations

```powershell
docker compose -f docker-compose.prod.yml run --rm backend alembic upgrade head
```

## Backups

```powershell
$env:POSTGRES_USER = "taskpilot"
.\scripts\backup-postgres.ps1 -OutputDirectory "D:\TaskPilotBackups"
```
