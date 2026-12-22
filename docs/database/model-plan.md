# Database Model Plan

The database will use PostgreSQL with normalized models and organization-scoped records. Phase 2 begins organization and identity tables.

Planned tenant-owned groups include organizations, settings and subscriptions, users, roles and permissions, departments, employees and skills, clients and projects, assignments and tasks, work logs and targets, approvals and risks, notifications and audit logs, reports and usage records.

All tenant-owned tables will use UUID primary keys where practical, organization foreign keys, timestamps, and soft-deletion fields unless stricter handling is required.
