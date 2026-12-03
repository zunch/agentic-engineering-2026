# Architecture

## System Overview
<!-- One paragraph: what the system is and what it is built on – language, runtime, main framework.
     Versions stay in the manifest and lockfile. -->

A single-process, server-rendered todo web app: users register, log in, and manage multiple todo lists with todo items (title, note, due date, priority, completion, position). It is written in Python and served by Uvicorn (`run.sh`). FastAPI handles routing and dependency injection (`src/app/main.py`), SQLAlchemy ORM persists to a local SQLite file (`src/app/database.py`), and Jinja2 renders full pages and HTML fragments (`src/app/templates/`). The browser side is HTMX plus Shoelace Web Components and SortableJS, all loaded from CDNs (`src/app/templates/base.html`), with one hand-written script (`src/app/static/js/app.js`). Every endpoint, including those under `/api/`, returns HTML or an empty response with HTMX headers, never JSON. Dependency versions live in `pyproject.toml` and `uv.lock`.

## Key Components
<!-- List major components/modules and their responsibilities. With more than one process,
     deployable units first, then the modules inside each. -->

One deployable unit: the FastAPI app object `app.main:app`.

| Component | Responsibility | Key Files/Dirs |
|-----------|---------------|----------------|
| App entry and wiring | Creates the FastAPI app; lifespan runs `init_db()` and `seed_demo_data()` (`demo@example.com` / `demo123`, lists "Work Tasks" with 3 todos and "Personal" with 2, skipped if the user exists); mounts `/static`; includes the five routers; handles `SQLAlchemyError` (renders `partials/error.html`, 500) and 401 (HTMX: 401 with `HX-Redirect` to `/login?next=...`; otherwise 302). Holds its own `Jinja2Templates` instance, without the helper globals | `src/app/main.py` |
| Persistence | Engine for `sqlite:///./todo.db` with `NullPool` and `check_same_thread=False`; `SessionLocal`; ORM models `User`, `TodoList`, `Todo` and `ListShare` (UUID string keys, `position` columns, composite indexes `ix_todo_lists_user_position` and `ix_todos_list_position`, ORM `cascade="all, delete-orphan"`). `ListShare` (table `list_shares`, ADR-001) grants one Recipient User view-only access to one List: unique per (`list_id`, `user_id`), indexed by `user_id`, removed through `TodoList.shares` and `User.received_shares` when either side is deleted; `init_db()` via `create_all`; `get_db()` session dependency | `src/app/database.py` |
| Auth and request deps | In-memory `sessions` dict (UUID session id, 1 hour expiry, expired entries dropped on read); `get_current_user_id` (raises 401) and `get_optional_user_id` cookie dependencies; `session_id` cookie set httponly, `samesite=lax`, `max_age=3600`; `is_htmx_request` (imported by `routes/auth.py`, called nowhere) | `src/app/core/deps.py` |
| List access | `get_viewable_list` (the Owner, or a Recipient holding a Share), `get_owned_list` (the Owner only) and `get_shared_lists` (the Lists shared with a User, `TodoList`-first join on `list_shares`, oldest Share first, feeding "Shared with me"); every List, Task, share and List page route resolves its List here, and a `None` answers exactly as a missing List or Task (ADR-002, ADR-003) | `src/app/core/access.py` |
| Page routes | `GET /` redirects by session; `GET /login`, `GET /register` (redirect to `/app` when logged in); `GET /app` redirects to the first own list or renders the empty state; `GET /app/lists/{list_id}` renders the full app page through `get_viewable_list`, read-only for a Recipient (a List the User may not view: 302 to `/app`). Both pass `get_shared_lists` to `app.html` for the "Shared with me" section, so a Recipient who owns no List reaches their shared Lists from `/app`. Reads the cookie through `get_session` directly rather than the 401-raising dependency, so its redirects carry `next` | `src/app/routes/pages.py` |
| Auth routes | `POST /auth/login` (email checked with `EmailStr`, plain-text password compare, `next` checked by `is_safe_redirect`), `POST /auth/register` (email format, password >= 6 chars, confirmation match, unique email; auto-login), `POST /auth/logout` (deletes the cookie's session); responses carry `HX-Redirect` | `src/app/routes/auth.py` |
| List routes | `/api/lists`: `GET` (sidebar fragment), `POST` (create at max position + 1; returns `todo_list_item.html` plus `HX-Redirect` to the new list), `GET /{list_id}` (`todo_list_content.html`, Owner or Recipient), `PUT /{list_id}` (returns `todo_list_item.html`), `DELETE /{list_id}` (`HX-Redirect: /app`), `POST /reorder` (takes ordered `list_id` form values; skips ids the caller does not own; reads the active list from the `Referer` header through `get_owned_list`). Name validated inline: non-blank, <= 100 chars; color must match `#RRGGBB` | `src/app/routes/todo_lists.py` |
| Share routes | A second router on `/api/lists`: `GET /{list_id}/shares` (the share dialog's Recipient list, `partials/share_recipients.html`, Recipients oldest Share first) and `POST /{list_id}/shares` (form `email`: format checked with `EmailStr`, exact-match User lookup, refuses the Owner's own email and an existing Share with a 200 notice above the Recipient list). Both resolve the List through `get_owned_list`; anyone else gets 404 "List not found" (ADR-003) | `src/app/routes/shares.py` |
| Todo routes | `/api/todos`: `GET /search` (`ilike` on title within a list), `POST` (quick add, title only, priority `low`, title <= 200 chars), `GET/PUT/DELETE /{todo_id}`, `PATCH /{todo_id}/toggle`, `POST /{todo_id}/reorder` (form `position`; shifts positions between old and new index; empty 200). Search resolves its List through `get_viewable_list`, every other route resolves the Task's List through `get_owned_list`; a missing or refused Task answers 404 "Task not found"; `_get_list_todo_count` feeds the OOB count | `src/app/routes/todos.py` |
| Template helpers | `is_overdue`, `is_due_today` (calendar-day comparison via `_as_date`), `format_date` (`%b %d, %Y`), `format_date_input` (`%Y-%m-%d`); the pages, lists and todos routers each register them as Jinja globals on their own `Jinja2Templates` instance | `src/app/utils.py` |
| Pydantic models | `LoginRequest`, `RegisterRequest`, `TodoCreate/Update`, `TodoListCreate/Update` with field validators. No route imports them: routes take `Form()` fields and validate inline. Only `tests/test_models.py` uses them | `src/app/models/` |
| Templates | `base.html` (CDN assets), full pages `login.html`, `register.html`, `app.html` (sidebar with own Lists and "Shared with me" (`partials/shared_lists.html`, below the `#sidebar-lists` reorder form, entries `shared-list-{id}`), main area, Shoelace dialogs for create list, edit list, share list, edit todo, confirm delete); fragments in `partials/` returned by API routes (`sidebar_lists`, `todo_list_item`, `todo_list_content`, `todos_list`, `todo_item`, `share_recipients`, `error`), including out-of-band count updates (`todo_item_with_oob.html`, `todo_deleted_oob.html`) | `src/app/templates/` |
| Client script | Theme toggle persisted in `localStorage`; SortableJS setup for sidebar lists (triggers HTMX `end` on the form) and todos (`htmx.ajax` POST to `/api/todos/{id}/reorder`); edit and delete dialogs fed from `data-*` attributes, delete sent with `htmx.ajax('DELETE', ...)`; one delegated click listener opens the share dialog and points its form at the List (the Share control's own `hx-get` loads the Recipient list); re-binds handlers on `htmx:afterSwap` and marks the active sidebar item (own or shared entry) from the URL; `sl-alert` error toast on `htmx:responseError`; adds no-cache request headers on `htmx:configRequest` | `src/app/static/js/app.js` |
| Styles | CSS custom properties (colors, radius, sidebar width 280px, header height 56px) and app styling layered over the Shoelace themes | `src/app/static/css/styles.css` |

## Data Flow
<!-- Describe how data moves through the system. A simple numbered list or diagram reference. -->

1. Startup: Uvicorn imports `app.main:app`; the lifespan creates tables in `./todo.db` and seeds `demo@example.com` if absent (`src/app/main.py`).
2. Login: the HTMX form in `login.html` posts to `/auth/login`; on success the route stores a session in the in-memory dict, sets the `session_id` cookie, and returns `HX-Redirect`; on failure it returns `partials/error.html` into `#error-container` (`src/app/routes/auth.py`).
3. Page load: `/app/lists/{list_id}` reads the cookie via `get_session`, queries the user's lists and the active list's todos ordered by `position`, and renders `app.html` (`src/app/routes/pages.py`).
4. Interaction: HTMX attributes in the templates call `/api/lists` and `/api/todos`; each route resolves the user through `get_current_user_id`, resolves the List through `core/access.py`, commits through a `get_db` session, and returns a fragment that HTMX swaps into a target (`#main-content`, `#sidebar-lists`, `#todos-list`, `#todo-{id}`).
5. Side effects on other regions: create, toggle and delete of a todo return an `hx-swap-oob` span that updates the sidebar's incomplete count `#list-{id}-count` (`src/app/templates/partials/todo_item_with_oob.html`, `todo_deleted_oob.html`).
6. Reordering: SortableJS drag events either submit the sidebar form (`hx-trigger="end"` on `#sidebar-lists`) or call `htmx.ajax` with the new index; the server rewrites `position` values (`src/app/static/js/app.js`, `src/app/routes/todo_lists.py`, `src/app/routes/todos.py`).
7. Unauthenticated API call: `get_current_user_id` raises 401; the handler in `main.py` answers HTMX requests with `HX-Redirect` to `/login?next=...` (API paths fall back to `next=/app`).
8. (new) List creation: the dialog form posts to `/api/lists` with `hx-swap="beforeend"` on `#sidebar-lists`, but the response's `HX-Redirect` makes HTMX navigate to `/app/lists/{new_id}`, so the page reloads instead of appending the fragment (`src/app/routes/todo_lists.py`, `src/app/templates/app.html`).
9. (new) List selection: a sidebar item does `hx-get="/api/lists/{id}"` into `#main-content` with `hx-push-url="/app/lists/{id}"`; reloading that URL hits the full-page route (`src/app/templates/partials/todo_list_item.html`, `src/app/routes/pages.py`).
10. Sharing: the Owner's Share control in the List header `hx-get`s `/api/lists/{id}/shares` into the share dialog's `#share-recipients` while `app.js` opens the dialog; the email form posts to the same path and swaps the updated Recipient list, with any notice above it, into the same target (`src/app/routes/shares.py`, `src/app/templates/app.html`).
11. Shared with me: the page routes render the Lists from `get_shared_lists` below the reorder form, so a Reorder or `GET /api/lists` swap of `#sidebar-lists` leaves them in place; each entry selects its List like an own sidebar item, read-only, and the section refreshes on the next page load (`src/app/templates/partials/shared_lists.html`, `src/app/routes/pages.py`).

## Integration Points
<!-- External services, APIs, databases the system depends on. -->

| Service | Purpose | Config Location |
|---------|---------|-----------------|
| SQLite file `todo.db` | All persistent data; created and seeded on startup, path relative to the working directory; git-ignored (`*.db`) | `src/app/database.py` (`DATABASE_URL`), `.gitignore` |
| In-process session store | Login sessions; a Python dict, lost on restart, not shared across processes | `src/app/core/deps.py` (`sessions`) |
| Shoelace via jsDelivr CDN | Web Components (autoloader), light and dark theme CSS, icon base path | `src/app/templates/base.html` |
| HTMX via unpkg CDN | Declarative AJAX and fragment swaps | `src/app/templates/base.html` |
| SortableJS via jsDelivr CDN | Drag-and-drop reordering of lists and todos | `src/app/templates/base.html` |
| Browser `localStorage` | Persists the theme choice (`theme` key) | `src/app/static/js/app.js` |
| Uvicorn via `uv` | Serves `app.main:app` with `--reload --host 0.0.0.0` after `uv sync` | `run.sh` |

## Key Constraints
<!-- Architectural decisions or constraints that shape the system. Reference ADRs if available. -->

- Educational, not production: passwords are stored and compared in plain text, and sessions are in memory (`README.md`, `src/app/database.py`, `src/app/core/deps.py`).
- HTML over the wire: routes return Jinja fragments and `HX-*` headers; there is no JSON API.
- Paths are relative to the working directory (`src/app/templates`, `src/app/static`, `./todo.db`), so the app must be started from the project root; `run.sh` does `cd "$(dirname "$0")"` first.
- Schema is created by `Base.metadata.create_all`; there are no migrations, so column changes need the database file recreated.
- Cascading deletes rely on the ORM relationship cascade; no code enables SQLite's `PRAGMA foreign_keys`, so the `ondelete="CASCADE"` clauses are not enforced by the database itself.
- List access is enforced in `src/app/core/access.py`: a Recipient may read a List and Search it, only the Owner may change it, and Tasks are authorized through their parent List. Templates show change controls only when the route passes `can_edit` true (ADR-002); refusals answer 404 like a missing target (ADR-003).
- Front-end libraries come from public CDNs at pinned versions in `base.html`; the UI does not work offline.
- (new) Validation failures (blank or too-long list name or todo title, bad email, short password, duplicate email) render `partials/error.html` with HTTP 200, so HTMX swaps them into the request's target; only 4xx/5xx responses fire the `htmx:responseError` toast in `app.js`.
- (new) Six modules build their own `Jinja2Templates` instance (`main.py` and the five routers); pages, lists and todos each register the same four helper globals, so a new template helper must be registered in each.
- (new) No route deletes a user; the `User` -> `TodoList` cascade is exercised only through the ORM in `tests/test_integration.py`.

## Testing

- **Framework:** pytest with FastAPI's `TestClient` (httpx). Both are runtime dependencies in `pyproject.toml` by design ("workshop simplicity"). `[tool.pytest.ini_options]` sets `pythonpath = ["src"]` and `testpaths = ["tests"]`. Commands: the `Key Dev Commands` document (`docs/KEY_DEVELOPMENT_COMMANDS.md`).
- **Layout:** flat `tests/` package, one file per area, test classes grouping related cases; 120 tests.

  | File | Covers | Tests |
  |------|--------|-------|
  | `tests/test_auth.py` | Register (success, duplicate, mismatch, short password), login (success, wrong password, unknown user), `next` redirect, open-redirect guard, logout, protected page 302 and API 401 | 13 |
  | `tests/test_access.py` | Share storage and cascades, access helpers, Recipient reading and Search without change controls, Recipient change refusals (404, data unchanged), outsiders answered as for a missing id, Owner controls on every render site, `get_shared_lists` | 36 |
  | `tests/test_shares.py` | Share dialog's Recipient list, share by email with every refusal notice, non-Owners answered as for a missing List, the Share control and dialog markup, Shared with me (order, Owner email, count, absent without Shares, `/app` without own Lists, outside Reorder, gone after a deleted Share or List), 300 ms page load with 10 own and 10 shared Lists | 19 |
  | `tests/test_todo_lists.py` | List create, empty-name error, hex color rule, get, not found, update, delete, cascade to todos, reorder | 9 |
  | `tests/test_todos.py` | Todo create, empty title, update, toggle, delete, OOB count on delete, reorder up and down, search (match, case-insensitive, empty query), cross-user read and modify (404) | 13 |
  | `tests/test_integration.py` | Journey (register, create list, add todo, logout, login, verify), list and user cascades, `next` on protected routes, count update on completion, search filtering, Owner shares a List and the Recipient opens it from Shared with me | 7 |
  | `tests/test_models.py` | Pydantic validators in `src/app/models/` | 19 |
  | `tests/test_utils.py` | `is_overdue` and `is_due_today` calendar-day semantics | 4 |

- **Fixtures (`tests/conftest.py`):** `db_session` (fresh in-memory SQLite with `StaticPool`, tables created and dropped per test); `client` (overrides `get_db` with `db_session`, clears the `sessions` dict before and after); `test_user`; `authenticated_client` (creates a session directly and sets the `session_id` cookie); `test_list`; `test_todo`; `recipient_user` (`recipient@example.com`, holding a Share of `test_list`) and `recipient_client` (logged in as that User).
- **Helpers:** `tests/test_utils.py` builds todos as `SimpleNamespace` objects (`_todo`, `_midnight`) instead of ORM rows.
- **Patterns:** route tests assert on status codes, `HX-Redirect` and `location` headers, rendered HTML substrings, and database state read back through `db_session`.
- **Integration and E2E:** "integration" means multi-request journeys through `TestClient`; there is no browser or E2E suite, so HTMX swaps (OOB included), SortableJS and `app.js` are untested.
- **Coverage:** no coverage tool or threshold is configured. No test calls `GET /`, `GET /login` or `GET /register`. Untested paths: the `SQLAlchemyError` 500 handler, session expiry, the routes' list name and todo title length limits (tested only on the unused Pydantic models), the `Referer`-based active list in `POST /api/lists/reorder`, seed data, `format_date` and `format_date_input`.
- **Gotcha:** `TestClient(app)` runs the lifespan, and `init_db()` and `seed_demo_data()` use the module-level engine, not the override. Tests therefore create and seed `./todo.db` in the working directory even though requests use the in-memory database.
