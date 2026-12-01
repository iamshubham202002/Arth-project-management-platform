# Architecture Guide

## System Architecture

```mermaid
flowchart LR
    Browser["React SPA (Vite + Nginx)"] -->|"HTTPS / REST + Bearer JWT"| API["FastAPI Backend"]
    API -->|"Depends(get_current_user)"| Auth["JWT + RevokedToken Check"]
    API -->|"authorize(user, action, resource)"| PBAC["Centralized PBAC Engine (policies.yaml)"]
    API -->|"Business Logic"| Services["Service Layer (Project, Task, Dashboard)"]
    Services -->|"SQLAlchemy ORM + Alembic"| DB[("PostgreSQL 16")]
```

## Request Lifecycle

1. **Authentication**: Protected endpoints resolve `current_user` via FastAPI's `Depends(get_current_user)` dependency, which verifies the JWT signature, expiration, and `revoked_tokens` table.
2. **Resource Resolution**: Services fetch the target `Project` or `Task` (returning `404 Not Found` when absent).
3. **Centralized PBAC Enforcement**: Services call `authorize(current_user, action, resource, db=db, context=...)`. The policy engine loads rules from `backend/app/authorization/policies.yaml` and evaluates attribute/relationship predicates (`project_policies.py` and `task_policies.py`).
4. **Centralized Exception Handling**: Any `AuthorizationDeniedError`, `AppException`, `RequestValidationError`, or `SQLAlchemyError` is caught in `app/core/exceptions.py` and serialized into a uniform error response without exposing internal stack traces.

## Database Entity-Relationship Model

- `users` 1:N `projects` (`owner_id`)
- `users` M:N `projects` via `project_members` (unique `(project_id, user_id)`)
- `projects` 1:N `tasks` (`ondelete="CASCADE"`)
- `users` 1:N `tasks` (`created_by`) and 0..N `tasks` (`assignee_id`, `ondelete="SET NULL"`)
- `revoked_tokens` stores `jti` claims invalidated via `POST /api/auth/logout`
