# Known Issues

- PostgreSQL and Redis containers must be running before database-backed services are used.
- The default Node.js runtime is 24.14.1; Node.js 22 is recommended by the project specification but is not currently active.
- PowerShell script execution policy blocks `npm.ps1`; use `npm.cmd` or configure a process-local policy override.
- Phase 1 intentionally has no domain migration or authentication implementation.
