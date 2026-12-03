# Decisions
> Status: Discovered – requires validation by team

<!-- Current ADRs are settled decisions in `docs/adrs/`. Every other entry is an implicit decision reverse-engineered
     from the code, with evidence. Validate, then promote contested ones to ADRs. -->

## Current ADRs

| ID | Title | Status | Scope |
|----|-------|--------|-------|
| [ADR-001](adrs/ADR-001-share-storage-list-shares-table.md) | Store a Share as a `list_shares` join table | Accepted | List sharing data model |
| [ADR-002](adrs/ADR-002-list-access-helpers.md) | Enforce List access through named helpers in one module | Accepted | Access checks in every List and Task route |
| [ADR-003](adrs/ADR-003-refusals-answer-404.md) | A refused List or Task request answers 404 | Accepted | Refusal status codes (settles GAP-D08) |

## Superseded

<!-- Inferred from drift between docs or unused code and the running code; confirm before relying on them. -->

| Prior Decision | Superseded By | Notes |
|----------------|---------------|-------|
| Reorder lists and todos with up/down buttons (`README.md` Features) | Drag-and-drop reordering with SortableJS (`src/app/static/js/app.js`, `POST /api/lists/reorder`, `POST /api/todos/{id}/reorder`) | No up/down controls exist in the templates; the README line is stale or the requirement changed. Inferred, Medium confidence |
| Authorization – per-user ownership checked in every route; no roles, no sharing (formerly under Still Current) | [ADR-002](adrs/ADR-002-list-access-helpers.md), with [ADR-001](adrs/ADR-001-share-storage-list-shares-table.md) and [ADR-003](adrs/ADR-003-refusals-answer-404.md) | View-only sharing lets Recipients read a List; changes stay Owner-only through `get_owned_list`, and a refused List or Task answers 404 |

## Still Current

- **Language and web framework**: Python `>=3.11` with FastAPI, served by Uvicorn as one ASGI app `app.main:app`. Evidence: `pyproject.toml`, `src/app/main.py`, `run.sh`
- **Rendering model – HTML over the wire**: Every endpoint, including `/api/*`, returns Jinja2 HTML (full pages or fragments) or an empty response with `HX-*` headers; there is no JSON API. Evidence: `src/app/routes/*.py` (`TemplateResponse`, `HX-Redirect`), `src/app/templates/partials/`
- **Front-end stack without a build step**: HTMX 2.0.4 for requests and swaps, Shoelace 2.19.1 Web Components for UI, SortableJS 1.15.6 for drag-and-drop, all from public CDNs at pinned versions, plus one plain global-function script. Evidence: `src/app/templates/base.html`, `src/app/static/js/app.js`
- **Cross-region UI updates via out-of-band swaps**: Fragments that change the sidebar count carry an `hx-swap-oob` span instead of the client refetching. Evidence: `src/app/templates/partials/todo_item_with_oob.html`, `todo_deleted_oob.html`
- **Persistence – SQLite through SQLAlchemy ORM**: One local file `./todo.db`, `NullPool`, `check_same_thread=False`, SQLAlchemy 2.x used through the legacy `Query` API and `declarative_base`. Evidence: `src/app/database.py`
- **Schema management – `create_all`, no migrations**: Tables are created at startup; schema changes need the database file recreated. Evidence: `src/app/database.py` (`init_db`), `src/app/main.py` (`lifespan`)
- **Data model shape**: Three tables `users` → `todo_lists` → `todos`, UUID4 strings as primary keys, integer `position` columns for user-defined order with composite `(owner, position)` indexes, `created_at`/`updated_at` timestamps. Evidence: `src/app/database.py`
- **Cascades in the ORM, not the database**: Deletes cascade through `cascade="all, delete-orphan"`; the `ondelete="CASCADE"` clauses are not enforced because SQLite foreign keys are never enabled. Evidence: `src/app/database.py`, `tests/test_integration.py::test_delete_user_cascades_to_lists_and_todos`
- **Authentication – own email and password, plain text**: Credentials stored and compared in plain text, deliberately, as an educational simplification. Evidence: `src/app/database.py` (comment "Plain text - educational only!"), `src/app/routes/auth.py`, `README.md` (Educational Notice)
- **Sessions – in-memory dict with a cookie**: UUID4 session ids in a module-level dict, 1-hour fixed expiry, `httponly` `samesite=lax` cookie; lost on restart, single process only. Evidence: `src/app/core/deps.py`
- **Module boundaries**: `src/` layout with package `app`; one router per resource (`auth`, `pages`, `todo_lists`, `todos`) with URL split pages at `/` and `/app/...`, fragments under `/api/...`, auth posts under `/auth/...`; all ORM models and DB wiring in one file `database.py`; auth dependencies in `core/deps.py`; template helpers in `utils.py`; each router module builds its own `Jinja2Templates(directory="src/app/templates")` and registers the same four date globals (`pages`, `todo_lists`, `todos`; `auth` and `main` register none). Evidence: `src/app/`, `src/app/main.py` (`include_router`), `src/app/routes/*.py`, `README.md` (Project Structure)
- **Validation in the route, not a schema layer**: Each handler takes `Form()` fields and checks them inline (trim, length, allowed values), returning the error fragment; the Pydantic models in `src/app/models/` are not imported by any route. Evidence: `src/app/routes/*.py`, `src/app/models/*.py` (imported only by `tests/test_models.py`)
- **Dates as server-local calendar days**: Due dates are stored as naive midnight datetimes and compared with `date.today()` on the server; there is no per-user time zone. Evidence: `src/app/utils.py` (`_as_date`, `is_overdue`, `is_due_today`), `src/app/routes/todos.py` (`strptime(..., "%Y-%m-%d")`)
- **Static assets served by the app**: `/static` is mounted from `src/app/static` (one CSS file, one JS file); no CDN or reverse proxy for own assets. Evidence: `src/app/main.py` (`app.mount("/static", StaticFiles(...))`), `src/app/templates/base.html`
- **Error convention for HTMX**: Validation errors return an `sl-alert` fragment with status `200` so HTMX swaps it in; `401` becomes a login redirect (`HX-Redirect` or `302`); `SQLAlchemyError` becomes a `500` fragment. Evidence: `src/app/main.py`, `src/app/templates/partials/error.html`, `tests/test_auth.py`
- **Environment and packaging tooling**: uv manages dependencies and the lockfile; hatchling builds the wheel from `src/app`. Evidence: `pyproject.toml`, `uv.lock`, `run.sh`
- **Test tooling**: pytest with FastAPI `TestClient`, a fresh in-memory SQLite per test via a `get_db` override; pytest and httpx are runtime dependencies on purpose "for workshop simplicity". No browser or E2E tests. Evidence: `pyproject.toml` (NOTE comment), `tests/conftest.py`
- **No code-quality tooling**: No formatter, linter, type checker, coverage tool or CI workflow is configured. Evidence: `pyproject.toml`, absence of config files and `.github/`
- **Deployment topology – single local process**: One Uvicorn process started from the project root (relative paths for templates, static files and the database), `--reload` on `0.0.0.0`; no container, no config or environment variables, no production deployment. Evidence: `run.sh`, `README.md`, `src/app/database.py` (`DATABASE_URL` hard-coded)
- **Demo data seeded at startup**: A demo user with two lists is created idempotently on every start so the app is usable immediately. Evidence: `src/app/main.py` (`seed_demo_data`), `src/app/templates/login.html` (pre-filled credentials)

## Pending

- **Role of the Pydantic models**: `src/app/models/` defines `LoginRequest`, `RegisterRequest`, `TodoCreate/Update`, `TodoListCreate/Update` with rules that differ from the inline route checks (color pattern `^#[0-9a-fA-F]{6}$`, `is_completed` and `position` on updates). Whether they replace the inline checks, or get deleted, is undecided. Evidence: `src/app/models/*.py`, `tests/test_models.py`, `src/app/routes/*.py`; see GAP-D05 in `docs/requirements-discovered.md`
