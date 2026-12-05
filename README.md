# ARTH — Project Management Platform

A lightweight Jira/Trello-inspired Project Management Platform built with **FastAPI**, **React**, **PostgreSQL**, **SQLAlchemy**, **Alembic**, **JWT authentication**, **centralized Policy-Based Access Control (PBAC)**, and **Docker Compose**.

---

## 1. Project Overview

This platform enables engineering teams and project collaborators to organize projects, invite members, manage tasks across lifecycle stages (`Todo`, `In Progress`, `Completed`), search/filter/paginate work items, and monitor user-specific progress on a real-time dashboard.

### Major Features
- **JWT Authentication & Server-Side Logout**: Secure user registration (`bcrypt`), login with signed JWTs (`HS256` + `jti`), protected routes, and server-side token revocation on logout.
- **Centralized PBAC Authorization**: Attribute- and relationship-based authorization driven by `backend/app/authorization/policies.yaml` and enforced through a single `authorize(user, action, resource)` interface (strictly without RBAC).
- **Project & Membership Management**: Project creation (auto-enrolling owners), member listing, owner-managed member addition/removal, and project updates/deletion.
- **Task Management**: Task creation, assignment to project members, status transitions (`Todo`, `In Progress`, `Completed`), completion invariant validation, keyword search, status/priority filtering, and pagination.
- **User-Scoped Dashboard**: Displays `total_projects`, `active_projects`, `total_tasks`, `completed_tasks`, `pending_tasks`, plus recent projects and recent tasks strictly scoped to accessible projects.

---

## 2. Technology Stack

| Layer | Choice | Rationale |
|---|---|---|
| **Backend** | Python + FastAPI | High-performance async-ready framework, automatic OpenAPI/Swagger generation, Pydantic validation, clean dependency injection. |
| **ORM & Migrations** | SQLAlchemy 2.0 + Alembic | Explicit relational modeling, constraints, indexing, and reproducible schema migrations. |
| **Database** | PostgreSQL 16 (SQLite for isolated unit tests) | ACID compliance, strong foreign key & check constraints, scalable indexing. |
| **Auth & Security** | PyJWT + bcrypt | Industry-standard password hashing (`bcrypt`) and stateless signed tokens paired with a `revoked_tokens` table for logout. |
| **PBAC Engine** | Custom Python + `policies.yaml` (PyYAML) | Separates policy rules from controllers/services and supports configurable policy definitions. |
| **Frontend** | React 19 + Vite + React Router + Axios | Fast modular SPA with protected routing, debounced search, centralized API error extraction, and responsive CSS layout. |
| **Containerization** | Docker + Docker Compose + Nginx | Single-command multi-container startup with healthchecks, automatic migrations, and persistent PostgreSQL storage. |
| **Testing & CI** | Pytest + FastAPI TestClient + GitHub Actions | Automated unit, PBAC, and API integration tests plus CI build verification. |

---

## 3. Architecture Overview

```
┌─────────────────────────┐      HTTP / JSON       ┌──────────────────────────────┐
│   React SPA (Nginx)     │ ─────────────────────► │       FastAPI Routers        │
│  Pages / Context / API  │ ◄───────────────────── │   (Request/Response Schemas) │
└─────────────────────────┘   Standard Envelope    └──────────────┬───────────────┘
                                                                  │
                                                   Depends(get_current_user)
                                                                  ▼
┌─────────────────────────┐                        ┌──────────────────────────────┐
│  Centralized PBAC Layer │ ◄───────────────────── │        Service Layer         │
│ authorize(user,act,res) │                        │   (Project, Task, Dashboard) │
│   + policies.yaml       │                        └──────────────┬───────────────┘
└─────────────────────────┘                                       │
                                                                  ▼
                                                   ┌──────────────────────────────┐
                                                   │  SQLAlchemy ORM + Alembic    │
                                                   │       PostgreSQL 16          │
                                                   └──────────────────────────────┘
```

- **Routers (`app/routers/`)**: Parse inputs via Pydantic schemas, inject `db` and `current_user`, delegate to services, and return standardized envelopes (`{ "success": true, "message": "...", "data": ... }`).
- **Services (`app/services/`)**: Execute domain operations and invoke `authorize(...)` before protected actions.
- **Authorization (`app/authorization/`)**: Centralized PBAC layer; no ownership or membership checks are scattered across routers.
- **Exception Handling (`app/core/exceptions.py`)**: Centralized handlers map `AuthorizationDeniedError`, `AppException`, `RequestValidationError`, and `SQLAlchemyError` to clean JSON errors without exposing stack traces or database internals.

See [docs/architecture.md](docs/architecture.md) for more details.

---

## 4. Database Schema

1. **`users`**: `id` (PK), `name`, `email` (unique, indexed), `password_hash`, `created_at`, `updated_at`.
2. **`projects`**: `id` (PK), `name`, `description`, `owner_id` (FK -> `users.id`, indexed), `created_at`, `updated_at`.
3. **`project_members`**: `id` (PK), `project_id` (FK -> `projects.id` ON DELETE CASCADE, indexed), `user_id` (FK -> `users.id` ON DELETE CASCADE, indexed), `joined_at`, `UniqueConstraint(project_id, user_id)`.
4. **`tasks`**: `id` (PK), `project_id` (FK -> `projects.id` ON DELETE CASCADE, indexed), `title`, `description` (nullable), `created_by` (FK -> `users.id`), `assignee_id` (FK -> `users.id` ON DELETE SET NULL, indexed, nullable), `priority` (`Low`/`Medium`/`High`, indexed, check constraint), `status` (`Todo`/`In Progress`/`Completed`, indexed, check constraint), `due_date` (nullable), `created_at`, `updated_at`.
5. **`revoked_tokens`**: `id` (PK), `jti` (unique, indexed), `expires_at`, `revoked_at`.

---

## 5. Policy-Based Access Control (PBAC)

Traditional RBAC assigns static global roles (`Admin`, `Manager`). This assignment explicitly forbids RBAC, because permissions depend dynamically on **user-resource relationships and resource state** (e.g., whether a task is still `Todo`, whether the user created or was assigned the task, and whether completion fields are filled).

### Central Interface
Every protected operation passes through:
```python
authorize(user, action, resource, db=db, context=...)
```
located in `backend/app/authorization/policy_engine.py`, backed by declarative rules in `backend/app/authorization/policies.yaml` and predicate evaluators in `project_policies.py` and `task_policies.py`.

### Enforced Policies
1. **Project Visibility (`project:view`)**: Allowed only if the user has a `project_members` record for the project (`403` otherwise).
2. **Project Update (`project:update`)**: Allowed only if `project.owner_id == user.id` (`403` otherwise).
3. **Project Delete (`project:delete`)**: Allowed only if `project.owner_id == user.id` (`403` otherwise).
4. **Project Member Management (`project:manage_members`)**: Allowed only if `project.owner_id == user.id`.
5. **Task Creation (`task:create`)**: Allowed only if the user is a member of the target project (`403` otherwise).
6. **Task Update (`task:update`)**: Allowed only if `task.created_by == user.id` **OR** `task.assignee_id == user.id` (`403` otherwise).
7. **Task Delete (`task:delete`)**: Allowed only if `task.status == "Todo"` **AND** `project.owner_id == user.id` (`403` otherwise).
8. **Task Completion (`task:complete`)**: When transitioning to `Completed`, requires `assignee_id` to be present **AND** all required fields (`title`, `description`, `priority`, `due_date`) to be completed (`422` validation error with missing requirements otherwise).

---

## 6. Docker Setup & Execution (Recommended)

### Prerequisites
- Docker & Docker Compose v2

### Quick Start
1. Copy the root sample environment file:
   ```bash
   cp .env.example .env
   ```
   *(Update `SECRET_KEY` and `POSTGRES_PASSWORD` if desired; safe defaults are also provided for local evaluation.)*

2. Build and start PostgreSQL, FastAPI (with automatic Alembic migrations), and the React Nginx frontend:
   ```bash
   docker compose up --build
   ```

3. Access the running application:
   - **Frontend Web App**: http://localhost:3000
   - **Backend API Base**: http://localhost:8000/api
   - **Swagger UI**: http://localhost:8000/docs
   - **ReDoc**: http://localhost:8000/redoc

4. Stop services while preserving database volume:
   ```bash
   docker compose down
   ```

### Free hobby deployment (Vercel + Render + Neon)

This separates the static frontend, API, and persistent database. Free-tier limits apply, so this setup is best for demos and small hobby projects rather than production workloads.

1. Create a PostgreSQL project on [Neon](https://neon.com/) and copy its connection string. Use the pooled connection string and change its prefix from `postgresql://` to `postgresql+psycopg://` for SQLAlchemy.
2. Deploy the API on [Render](https://render.com/) as a Docker Web Service. Set the root directory to `backend`, then configure:
   - `DATABASE_URL`: the Neon connection string
   - `SECRET_KEY`: a long, random secret
   - `ENVIRONMENT`: `production`
   - `CORS_ALLOWED_ORIGINS`: the exact Vercel frontend origin, such as `https://your-app.vercel.app`

   The container runs Alembic migrations when it starts and listens on Render's `PORT`.
3. Deploy the frontend on [Vercel](https://vercel.com/) with `frontend` as the root directory and set `VITE_API_BASE_URL` to `https://<your-render-service>.onrender.com/api`. Vercel detects the Vite build and `dist` output automatically.
4. If you did not know the Vercel URL when configuring Render, update `CORS_ALLOWED_ORIGINS` there once the site is deployed, then redeploy the API.

Free Render web services spin down after inactivity and can take about a minute to wake up. Neon Free compute scales to zero after inactivity, and its free plan has storage and usage limits. Check provider limits before relying on it for important data.

---

## 7. Local Development Setup (Without Docker)

### Backend
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Configure DATABASE_URL for local PostgreSQL or SQLite
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```
Frontend dev server runs at http://localhost:5173.

---

## 8. Environment Variables

| Variable | Scope | Description |
|---|---|---|
| `POSTGRES_USER` | Compose / DB | PostgreSQL username |
| `POSTGRES_PASSWORD` | Compose / DB | PostgreSQL password |
| `POSTGRES_DB` | Compose / DB | PostgreSQL database name |
| `POSTGRES_PORT` | Compose / DB | Exposed host port for PostgreSQL (default `5432`) |
| `DATABASE_URL` | Backend | SQLAlchemy connection string (e.g. `postgresql+psycopg://user:pass@db:5432/arth_pm_db`) |
| `SECRET_KEY` | Backend | Secret key used to sign/verify JWTs |
| `JWT_ALGORITHM` | Backend | JWT signing algorithm (default `HS256`) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Backend | Access token lifetime in minutes (default `60`) |
| `ENVIRONMENT` | Backend | Runtime environment (`development` / `production`) |
| `PORT` | Backend | Listening port provided by the hosting platform (defaults to `8000`) |
| `CORS_ALLOWED_ORIGINS` | Backend | Comma-separated allowed frontend origins |
| `LOG_LEVEL` | Backend | Logging verbosity (default `INFO`) |
| `VITE_API_BASE_URL` | Frontend | Backend API base URL consumed by Axios (default `http://localhost:8000/api`) |

---

## 9. API Documentation

Interactive OpenAPI docs are available at `/docs` (Swagger UI) and `/redoc`. A Postman collection is included at [docs/postman_collection.json](docs/postman_collection.json).

### Endpoint Overview
- **Auth**: `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`
- **Projects**: `POST /api/projects`, `GET /api/projects`, `GET /api/projects/{id}`, `PUT /api/projects/{id}`, `DELETE /api/projects/{id}`
- **Members**: `GET /api/projects/{id}/members`, `POST /api/projects/{id}/members`, `DELETE /api/projects/{id}/members/{user_id}`
- **Tasks**: `POST /api/projects/{id}/tasks`, `GET /api/projects/{id}/tasks`, `GET /api/tasks`, `GET /api/tasks/{id}`, `PUT /api/tasks/{id}`, `PATCH /api/tasks/{id}`, `DELETE /api/tasks/{id}`
- **Dashboard**: `GET /api/dashboard/stats`
- **Health**: `GET /api/health`

---

## 10. Testing

Run the automated backend unit, PBAC, and API integration tests:
```bash
cd backend
pytest -v
```

Covered test suites:
- `app/tests/test_auth.py`: Registration, duplicate email, validation errors, login, invalid credentials, missing/invalid/expired JWT, and server-side logout revocation.
- `app/tests/test_pbac.py`: Independent verification of all 7 mandatory PBAC policies (allow and deny cases).
- `app/tests/test_projects.py`: Project CRUD, visibility isolation, owner-only update/delete, member addition/removal, duplicate prevention, and owner removal guard.
- `app/tests/test_tasks_and_dashboard.py`: Task lifecycle, creator/assignee update policy, completion invariants, Todo-only owner deletion, search/status/priority/pagination queries, and dashboard visibility scoping.

---

## 11. Assumptions and Trade-offs

1. **Project Owner Membership**: When a project is created, a `project_members` record is automatically created for the owner so `project:view` and `task:create` policies treat membership uniformly without special-casing owners everywhere.
2. **Membership Management**: Only the project owner may add or remove members; the owner cannot be removed to prevent orphaned projects.
3. **Task Assignee Rule**: Assignees must already be members of the task's project (`422` otherwise). When a member is removed from a project, any tasks assigned to them in that project are automatically unassigned (`assignee_id = NULL`) to preserve referential consistency.
4. **Logout & Token Revocation**: Rather than relying purely on client-side token deletion, each JWT includes a unique `jti` claim. `POST /api/auth/logout` persists that `jti` in `revoked_tokens`, ensuring logged-out tokens are immediately rejected by `get_current_user`.
5. **Required Task Information for Completion**: `description` and `due_date` are optional when initially creating a `Todo` task, but **required** (along with non-empty `title`, valid `priority`, and `assignee_id`) before a task can be marked `Completed`.
6. **Project Deletion Strategy**: Deleting a project uses database `ON DELETE CASCADE` (mirrored in SQLAlchemy relationships) to cleanly remove dependent `project_members` and `tasks`.
7. **Dashboard Metric Definitions**:
   - **Active Projects**: Accessible projects that contain at least one task whose status is not `Completed`.
   - **Pending Tasks**: Tasks across accessible projects whose status is `Todo` or `In Progress` (`status != 'Completed'`).
8. **Frontend Token Storage**: The React SPA stores the short-lived JWT in `localStorage` for straightforward cross-origin Docker/local development, paired with server-side `jti` revocation on logout. In high-security production deployments, switching to `HttpOnly; Secure; SameSite=Lax` cookies is recommended.
