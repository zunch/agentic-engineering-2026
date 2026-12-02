# Key Development Commands

<!-- Keep commands up to date as the project evolves.

     Two ways a command silently lies about a green check, both worth care
     because these rows run unattended inside a story's execution:
     - Config discovery is relative to the working directory. A row that only
       works from one directory says so; otherwise write it to run from the
       project root.
     - These rows execute in the host's shell, including PowerShell and CMD on
       Windows. Keep POSIX-only idioms (`$(...)`, backticks, `2>/dev/null`,
       shell globs) out of them, or the row fails for reasons unrelated to the
       code. -->

Python 3.11+, dependencies managed by `uv`. Every command runs from the project root (`todo-app/`) and works in PowerShell, CMD and bash.

## Running the Application
| Command | Description |
|---------|-------------|
| `uv sync` | Install / sync dependencies |
| `uv run uvicorn app.main:app --reload` | Start development server (demo login `demo@example.com` / `demo123`) |
| `./run.sh` | Sync and start in one step – bash only |

Application URL: `http://localhost:8000`

Reset the local database: delete `todo.db`; it is recreated and demo-seeded on startup (no migrations).

## Code Quality (Formatting, Linting, Type Checking)
No formatter, linter or type checker is configured.

## Testing
<!-- Keep `{file}` and `{test}` literal in the run-one-test row – the executor
     substitutes them to execute a single proof target. -->
Pytest config lives in `pyproject.toml` (`pythonpath = src`, `testpaths = tests`). The whole suite finishes in under a second (63 passed in 0.55–0.61s, measured 2026-12-02 in bash and PowerShell), so the fast tier is the whole suite, fail-fast. To narrow it to one file, use `uv run pytest -q -x tests/<file>.py`.

| Tier | Command | Description |
|------|---------|-------------|
| fast | `uv run pytest -q -x` | Fail-fast run of the whole suite (under a second) |
| full | `uv run pytest -q` | End of run on the integrated tree – the whole suite |
| run one test | `uv run pytest {file}::{test}` | One test, by file and name, e.g. `uv run pytest tests/test_utils.py::TestDueDates::test_yesterday_is_overdue` |

## Build & Deployment
No build step: no front-end bundling (HTMX, Shoelace and SortableJS load from CDNs), and no deploy target.

No CI runs the tests. `../.github/workflows/pages.yml` (course repo root) publishes the course site only; nothing in `todo-app/` is built or deployed.
