# Schema migration

Run `python -m backend.db` from the repository root before starting multiple processes. The app also migrates automatically. The SQLAlchemy migration runner reads schema_versions and handles both new databases and existing version 1 databases. Version 2 adds biographies with one row per student and workspace_history with class, actor, event type, payload and timestamps. Existing class policies retain their settings. Missing factor weights inherit the default policy.

001_postgres.sql and 002_postgres.sql document PostgreSQL DDL. The Python runner manages the ledger. The separate demo database has its own migration and seed. Back up both databases, stop other writers and test a restore before upgrading a deployment.
