# Known Issues

- PostgreSQL and Redis containers must be running before database-backed services are used.
- The default Node.js runtime is 24.14.1; Node.js 22 is recommended by the project specification but is not currently active.
- PowerShell script execution policy blocks `npm.ps1`; use `npm.cmd` or configure a process-local policy override.
- Phase 1 intentionally has no domain migration or authentication implementation.
- Local development uses a separate SQLite database because Docker Desktop is not running in the current environment.
- PostgreSQL remains the production database target; live PostgreSQL migration validation is pending Docker or a local PostgreSQL service.
- Email verification and password-reset delivery are not yet connected to an email provider.
- Client account authentication and full client/project ownership enforcement require a dedicated client-token flow before production use.
- Live PostgreSQL migration execution and Docker container startup were not possible while Docker Desktop was stopped.
