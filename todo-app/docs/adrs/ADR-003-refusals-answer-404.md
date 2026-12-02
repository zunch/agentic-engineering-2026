# ADR-003: A refused List or Task request answers 404

## Status
Accepted (2026-12-02), amended 2026-12-02 after a second opinion

## Context
A foreign List answers 404, but a foreign Task answers 403, which reveals that the Task id exists (GAP-D08 in `docs/requirements-discovered.md`, RULE-D20). Sharing adds a third case: a Recipient who can see the List sends a change request. The PRD left the Recipient's status open (Open Questions). It also requires that a User with no Share and no ownership learns nothing about a List (NFR Security), that a Revoked Recipient's next request is refused like a missing List (Edge Cases), that the List page redirects to `/app` when access is gone (FR3, FR4), and that Revoke and Leave on an already-removed Share show no error toast (FR4, FR5). HTMX shows a toast for every 4xx (`static/js/app.js`).

## Decision
When [`get_viewable_list` or `get_owned_list`](ADR-002-list-access-helpers.md) returns `None` for the route's target List or Task, the route answers 404. Routes that render return `partials/error.html` with "List not found" or "Task not found", the same body for a missing and a refused target. Delete and reorder routes return an empty `Response(status_code=404)`. This applies to strangers and Recipients alike. A foreign Task now answers 404 instead of 403, which settles GAP-D08.

Exceptions, each required by the PRD or by today's behavior:

- **List page** `GET /app/lists/{id}` keeps its 302 to `/app` (FR3, FR4; `routes/pages.py`).
- **A missing Share is not a refusal.** Revoke by the Owner answers 2xx whether or not the Share still exists (FR4). Leave answers 2xx whether or not the caller holds a Share, including for an unknown List id, so the answer reveals nothing (FR5).
- **Leave by the List's Owner** answers 404 (FR5).
- **`reorder_lists`** keeps skipping ids the caller does not own and answers 200 (RULE-D05).

## Consequences
- There is one refusal rule and one branch per route, plus the four named exceptions. No response reveals whether a List or Task id exists to someone who may not use it.
- A Recipient's crafted change request says "not found" for a List they can see. The UI shows them no change controls (PRD FR3), and HTMX shows the same generic error toast for any 4xx, so nothing visible differs.
- Tests cannot tell "refused because view-only" from "not found" by status alone, so a Recipient-refusal test also asserts that the data is unchanged.
- Two existing tests change their expected status from 403 to 404 (`tests/test_todos.py::TestTodoAccess`). Alone they would pass even with a broken lookup, so they also assert the response omits the Task's title (GET) and that the title is unchanged in the database (PUT).
- RULE-D03 and RULE-D20 in `docs/requirements-discovered.md`, the `CLAUDE.md` Conventions ("Not found / forbidden", Inconsistencies "Error status codes") and `docs/ARCHITECTURE.md` describe the 403 until they are updated in the same change.
- A Revoked Recipient who clicks a stale sidebar entry or Searches gets 404 and the generic toast; a reload redirects to `/app` (PRD Edge Cases).

**Reversal**: two-way door – a status code in route branches and tests. No external client depends on it, since every endpoint serves this app's own HTMX pages.

## Alternatives Considered
1. **403 for Recipients, 404 for strangers (foreign Tasks included)** – rejected: the status is more accurate, but the helpers would have to distinguish three cases and each write route would need two refusal branches. That buys nothing visible, since the UI hides the controls and every 4xx gets the same toast.
2. **Floor option – keep today's split (404 on List routes, 403 on Task routes)** – rejected: GAP-D08's existence leak stays, a Recipient would get different codes for the same kind of refusal depending on the route, and `GET /api/todos/{id}` would fail the NFR "same response as a missing List".
3. **404 for a missing Share on Revoke and Leave** – rejected: it fires the error toast the PRD forbids when a Share was removed from another tab.

## Implementation Notes
- Change the 403 branches in `src/app/routes/todos.py` to 404 while migrating them to the helpers.
- Update `tests/test_todos.py::TestTodoAccess` to expect 404 with the stronger assertions above, and give every write endpoint a Recipient-refusal test that asserts 404 and unchanged data; for `reorder_lists`, assert 200 and the Owner's positions unchanged.
- Test Revoke and Leave twice in a row (second call 2xx, no Share), and Leave by the Owner (404).

## Project Compliance
Keeps the error convention in `CLAUDE.md` (Request handling and errors): validation failures stay 200, and rendered refusals still use `partials/error.html`. It removes the 403 case from "Not found / forbidden".

## References
- `docs/specs/let-people-share-their-lists/prd.md` (FR3, FR4, FR5, NFR Security, Edge Cases, Open Questions)
- `docs/requirements-discovered.md` (GAP-D08, RULE-D03, RULE-D05, RULE-D20)
