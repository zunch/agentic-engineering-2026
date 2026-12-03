# ADR-002: Enforce List access through named helpers in one module

## Status
Accepted (2026-12-02), amended 2026-12-02 after a second opinion

## Context
Lists are no longer visible only to their Owner: a Recipient may read a shared List and Search it, but may change nothing (PRD FR3, and the NFR "0 write endpoints accept a Recipient"). Recipients must not see one another (PRD Out of Scope). Today ownership is checked in two shapes: `_verify_list_access` in `src/app/routes/todos.py`, and the same owner-filtered query repeated inline in `src/app/routes/todo_lists.py` and `src/app/routes/pages.py`. Each route now has to choose between "Owner or Recipient" and "Owner only", and one wrong choice would let a Recipient change data or see other Recipients.

## Decision
A new module `src/app/core/access.py` holds three functions:

- `get_viewable_list(db, list_id, user_id)` returns the List when the User is its Owner or holds a Share for it ([ADR-001](ADR-001-share-storage-list-shares-table.md)), else `None`.
- `get_owned_list(db, list_id, user_id)` returns the List only to its Owner, else `None`.
- `get_shared_lists(db, user_id)` returns the Lists shared with the User, as a `TodoList`-first inner join on `list_shares`, ordered by Share `created_at`. It feeds the "Shared with me" section.

The rule: **only the List itself and its Tasks are readable by a Recipient; everything else is Owner-only.**

| Route | Access |
|---|---|
| `GET /app/lists/{id}` (page), `GET /api/lists/{id}`, `GET /api/todos/search` | `get_viewable_list` |
| `GET /app`, `GET /app/lists/{id}` sidebar | own Lists as today, plus `get_shared_lists` |
| List update, delete; Task create, update, toggle, delete, reorder; share; Revoke; the share dialog's Recipient list; the Share count in the delete confirmation | `get_owned_list` |
| `GET /api/todos/{id}` | `get_owned_list` (no template or script calls it; it stays Owner-only, PRD FR3, GAP-D10) |
| `reorder_lists`, and its `Referer`-based active-List lookup | `get_owned_list` per id, keeping today's silent skip (RULE-D05) |
| Leave | the caller's own Share, plus an Owner check to refuse an Owner's Leave ([ADR-003](ADR-003-refusals-answer-404.md)) |
| `GET /api/lists`, `create_list` | unchanged: own Lists only |

The helpers replace `_verify_list_access` and the inline owner queries, and the old helper is deleted in the same change. A Task route loads the Task, then calls the helper with `todo.list_id`. Revoke loads the Share filtered on both its id and the owned List's id (`ListShare.id == share_id, ListShare.list_id == list_obj.id`), so an Owner cannot remove another List's Share.

Templates render change controls only when `can_edit` is true, derived once per render as `list_obj.user_id == user_id`. An absent `can_edit` means read-only, so a missed render site costs the Owner a control instead of showing one to a Recipient. Recipient views omit change controls from the HTML, not by CSS.

## Consequences
- Each route's access choice is visible in one call, and a test for each write endpoint can assert a Recipient is refused (PRD NFR Security).
- Access rules live in one place, so the Recipient-editing slice changes one helper (or adds one) instead of a dozen queries.
- The change edits every List and Task route once. Behavior for Owners is unchanged; the refusal status is set by [ADR-003](ADR-003-refusals-answer-404.md).
- A User with no own Lists who holds a Share lands on `/app` and sees "Shared with me", so a Recipient who registered only to view reaches the shared List (FR2).
- "Shared with me" renders outside the `#sidebar-lists` reorder form, because every entry in that form posts its `list_id` and is draggable.
- Owner-controlled names and titles now reach another User's browser. The existing inline `onclick="...('{{ x | e }}')"` pattern is not safe there: HTML-escaping is decoded before the handler runs (GAP-D03). New Share, Revoke and Leave controls pass values only through `data-*` or `hx-*` attributes, and Recipient views carry none of the inline handlers because they omit change controls. Whether to validate the List `color` that renders into `style=` (GAP-D04), now also in Recipients' browsers, is for `plan`.
- `todo_item.html` renders from seven sites (`get_list`, `search_todos`, `app_list_page`, and the Owner-only `create_todo`, `get_todo`, `update_todo`, `toggle_todo`); each passes `can_edit`.

**Reversal**: two-way door – internal functions with no schema or public contract. Inlining them again is a mechanical edit.

## Alternatives Considered
1. **An inline owner-or-Share join in each route** – rejected: the check would repeat across about 12 routes, and one copy written wrong grants a Recipient access it should not have.
2. **A FastAPI dependency that resolves the List** – rejected: the List id arrives from the path, a form field, a query parameter, or through a Task, so one dependency signature cannot cover the routes without wrappers per shape.
3. **Floor option – extend only the read routes** – rejected, narrowly: write routes already filter on the Owner, so Recipients would be refused with no edits there. But access logic would stay in two shapes, the five repeated inline queries (CLAUDE.md Inconsistencies, "Ownership check") would remain, and [ADR-003](ADR-003-refusals-answer-404.md) edits those branches anyway.
4. **Helpers in `core/deps.py`** – rejected: that module holds request dependencies and imports no ORM models today.

## Implementation Notes
- Migrate every caller, including `routes/pages.py` (`app_page`, `app_list_page`), and delete `_verify_list_access`.
- Add a one-line comment on `GET /api/todos/{id}` saying why a read uses the Owner helper.
- Remove the unused owner query in `update_list` (`routes/todo_lists.py`) when that function is edited.
- Update the `CLAUDE.md` Conventions ("Ownership", "Not found / forbidden", Inconsistencies "Ownership check" and "Error status codes") and `docs/ARCHITECTURE.md` in the same change, since agents load them beside this ADR.

## Project Compliance
Resolves the CLAUDE.md Inconsistency "Ownership check" in favor of a shared helper. It follows the rule to migrate callers of a replaced internal API in the same change, and it keeps "scope every query by the session User" (Conventions, Ownership) with a Share as the only addition.

## References
- `docs/specs/let-people-share-their-lists/prd.md` (FR2, FR3, FR4, NFR Security, Out of Scope)
- `docs/requirements-discovered.md` (RULE-D02, RULE-D03, RULE-D04, RULE-D05, GAP-D03, GAP-D04, GAP-D09, GAP-D10)
