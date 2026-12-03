# List access and view-only reading

**Plan**: docs/specs/let-people-share-their-lists/plan.json
**Story-ID**: S01

## Feature Overview and Goal

**Intent**: A household member needs to see the Owner's List as it stands now instead of a stale copy, and that only works if every List and Task request goes through one access check that lets a Recipient read and nothing more.

**Expected Outcomes**:

- [OC01] A Recipient opens and Searches a shared List and sees its content as the Owner has it at that page load, labelled with the Owner's email.
- [OC02] A Recipient can change nothing: their view offers no change control, and every change request they send is refused with the data left unchanged.
- [OC03] A User with neither ownership nor a Share learns nothing about a List or Task: every read answers exactly as for a missing one.
- [OC04] Owners keep every control and behavior they have today, and only a `#RRGGBB` List Color can be saved, because Owner colors now render in Recipients' browsers.


## Required Context

- `docs/specs/let-people-share-their-lists/prd.md#fr3-view-only-access` – the acceptance seeds of scenarios S01–S04.
- `docs/specs/let-people-share-their-lists/prd.md#data-requirements` – the Share invariants SC01 proves; "the Owner never has a Share for their own List" is enforced by story S02's share route (ADR-001).
- `docs/specs/let-people-share-their-lists/prd.md#non-functional-requirements` – Security rows: a Recipient-refusal test per write endpoint, the same answer as a missing List per read endpoint.
- `docs/adrs/ADR-001-share-storage-list-shares-table.md#decision` – the `ListShare` model, its constraint, index, relationships and cascades.
- `docs/adrs/ADR-002-list-access-helpers.md#decision` – the helper module, the per-route access table, and the `can_edit` rule.
- `docs/adrs/ADR-003-refusals-answer-404.md#decision` – refusal statuses and bodies, and the exceptions this story keeps (List page 302, `reorder_lists` silent skip).
- `docs/specs/let-people-share-their-lists/plan.json#sharedDecisions` – "Read-only render contract": the `can_edit` and `owner_email` context that stories S02 and S03 render against.


## Acceptance Scenarios

- **S01 [OC01,OC02] [runtime] A Recipient opens a shared List and reads it without change controls**
  - **Given** `owner@example.com` owns the List "Groceries" (List Description "Weekly shop", List Color `#10b981`) with three Tasks in Position order: "Milk" (Note "2 litres", Priority High, Due Date yesterday), "Bread" (Due Date today), "Eggs" (Completed); and a Share of "Groceries" to `recipient@example.com`, who owns no Lists
  - **When** the Recipient loads the List page `/app/lists/{id}`, and separately requests the List fragment `GET /api/lists/{id}` as a sidebar click does
  - **Then** both answer 200 and show "Groceries", "Weekly shop" and the three Tasks in the order Milk, Bread, Eggs with their Note, Due Date, Priority, Overdue marker on Milk, Due Today marker on Bread and Completed state on Eggs; the List header shows `owner@example.com`; and neither contains a Quick Add form, a Toggle Completion request, a Task or List edit or delete control, a Task drag handle, or any inline `onclick` handler for those controls

- **S02 [OC01,OC02] A Recipient Searches a shared List**
  - **Given** the shared List of scenario S01 also holds the Task "Oat milk"
  - **When** the Recipient Searches it for "milk"
  - **Then** the answer is 200 with "Milk" and "Oat milk" and without "Bread", rendered without change controls, exactly the Tasks an Owner's Search for "milk" returns

- **S03 [OC02] Every change a Recipient sends is refused and changes nothing**
  - **Given** the shared List of scenario S01
  - **When** the Recipient sends, one at a time: update the List, delete the List, Quick Add a Task to it, update "Milk", Toggle Completion of "Milk", delete "Milk", reorder "Milk" to Position 2, and request the single Task `GET /api/todos/{milk_id}`
  - **Then** each answers 404 (the rendering routes with the "List not found" or "Task not found" alert, delete and reorder with an empty body), and the List's name, List Description, List Color, Tasks, Titles, Completed states and Positions in the database are unchanged

- **S04 [OC02] A Recipient's Reorder of their own Lists skips the shared List**
  - **Given** the Recipient owns the Lists "A" (Position 0) and "B" (Position 1), and the shared List "Groceries" sits at Position 0 among the Owner's Lists
  - **When** the Recipient submits Reorder with the ids B, Groceries, A
  - **Then** the answer is 200, B and A take Positions 0 and 2, and "Groceries" keeps Position 0

- **S05 [OC03] A User without ownership or a Share gets the answer for a missing List or Task**
  - **Given** "Groceries" and its Task "Milk" from scenario S01, and `stranger@example.com`, who holds no Share – including a User whose Share of "Groceries" was deleted since their last page load
  - **When** that User requests the List fragment, Searches "Groceries", requests "Milk" (`GET /api/todos/{id}`), updates "Milk", and loads the List page
  - **Then** each API request answers with the same status and body as the same request for a nonexistent id (404, "List not found" or "Task not found", never 403 and never the Task's Title), "Milk" keeps its Title, and the List page redirects to `/app`

- **S06 [OC04] The Owner keeps every change control on every view**
  - **Given** `test@example.com` owns "Groceries" with the Task "Milk"
  - **When** the Owner loads the List page, requests the List fragment, Searches it, Quick Adds "Butter", and updates, Toggles Completion of and requests "Milk"
  - **Then** every response that renders a Task shows its Toggle Completion, edit, delete and drag controls, the List views show the Quick Add form and the List edit and delete controls, and no List header shows an Owner's email label

- **S07 [OC04] A List Color that is not `#RRGGBB` is rejected**
  - **Given** the Owner of "Groceries" (List Color `#10b981`)
  - **When** they create a List "Party" with List Color `red;background:url(x)`, and update "Groceries" with List Color `#12345`
  - **Then** each answers 200 with the error alert "Color must be a hex color like #3b82f6", no List "Party" exists, and "Groceries" keeps `#10b981`; a create or update with `#00FF00` still succeeds
  - ASSUMPTION: the alert wording "Color must be a hex color like #3b82f6" is the author's; the plan fixes only "the existing 200 validation error" – a copy decision from the user would replace the string in this scenario and TI08.


## Structural Criteria

- **SC01** Shares follow the PRD's Data Requirements: a second Share for the same (List, User) pair is rejected by the database, each Share records its creation time, and deleting a List through its route, its Owner User, or its Recipient User removes its Shares.
- **SC02** Every List, Task and List page route resolves its List through `src/app/core/access.py`: `_verify_list_access` is deleted, and no route module filters `TodoList.id` itself or answers 403.
- **SC03** The project documents agents load describe the access helpers and the 404 refusal rule instead of `_verify_list_access` and the foreign-Task 403.


## Scope & Boundaries

### Work Areas
- `src/app/database.py` – `ListShare` model and the `TodoList.shares` / `User.received_shares` relationships.
- `src/app/core/access.py` (new) – `get_viewable_list`, `get_owned_list`.
- `src/app/routes/todo_lists.py`, `src/app/routes/todos.py`, `src/app/routes/pages.py` – access migration, 404 refusals, List Color validation.
- `src/app/templates/partials/todo_list_content.html`, `todo_item.html`, `todos_list.html` – read-only rendering and the Owner-email label.
- `tests/conftest.py`, `tests/test_access.py` (new), `tests/test_todos.py`, `tests/test_todo_lists.py`.
- `CLAUDE.md` (Conventions), `docs/ARCHITECTURE.md`, `docs/requirements-discovered.md`.

### What We're NOT Doing
- Any route or UI that creates a Share, and the self-share and duplicate notices – story S02; tests seed Shares through `db_session`.
- The "Shared with me" section and `get_shared_lists` – story S02, which adds the helper with its first caller, so a Recipient reaches a shared List in this story only by its URL.
  - ASSUMPTION: `get_shared_lists` (named in ADR-002's module) is deferred to story S02 because nothing in this story calls it (YAGNI) – the plan placing it in story S01, or story S02's FIS expecting it to exist, would move it here.
- Revoke, Leave, and the Share count in the delete confirmation – story S03.
- Gating `partials/todo_list_item.html` on `can_edit` – it renders only Lists the User owns, inside the `#sidebar-lists` reorder form; story S02's `partials/shared_lists.html` renders Recipient entries.
- Changes to `GET /api/lists` and `create_list` access – they stay own-Lists-only (ADR-002).
- The NFR Performance and Usability rows – they measure "Shared with me" and the share dialog, both story S02.
- Replacing the inline `onclick` handlers in Owner views (GAP-D03) – Recipient views omit those controls entirely, so no Owner-controlled value reaches another User's handler.
- Validating List Colors already stored, or wiring the unused Pydantic schemas in `src/app/models/` into routes – the route check is the one this story adds (CLAUDE.md Inconsistencies, "Request validation").


## Architecture Decision

**Approach**: Store Shares in a `list_shares` table (ADR-001), route every List and Task request through `get_viewable_list` or `get_owned_list` per ADR-002's table, answer refusals 404 per ADR-003, and render read-only by passing `can_edit` and `owner_email` from each route to the templates per the plan's "Read-only render contract".
**Why this over the floor**: Extending only the read routes leaves access logic in two shapes and the foreign-Task 403, which fails the NFR "same response as a missing List, for every read endpoint" (ADR-002 alternative 3, ADR-003 alternative 2).


## Constraints & Gotchas

- **Constraint**: An absent `can_edit` renders read-only (ADR-002), so every Owner render site must pass `can_edit` explicitly or the Owner silently loses controls – including the Owner-only routes `create_todo`, `get_todo`, `update_todo` and `toggle_todo`, whose responses render `todo_item.html`. Workaround: derive it once per route as `list_obj.user_id == user_id`; scenario S06 covers every render site.
- **Constraint**: Adding `list_shares` needs no `todo.db` reset despite the CLAUDE.md "Never change an ORM model" rule: `create_all` adds the new table, and the relationships add no columns (ADR-001 Consequences). Workaround: none needed; deleting the local `todo.db` is harmless but not required.


## Implementation Plan

### Implementation Tasks

- **TI01** The `ListShare` model exists per ADR-001, and `tests/conftest.py` provides a second logged-in User holding a Share of `test_list`, seeded through `db_session`, for this story's tests and stories S02–S03 to reuse
  - Follow `tests/test_integration.py#TestUserJourneys.test_delete_user_cascades_to_lists_and_todos` for the User-deletion cascades (ORM `db.delete`).
  - **Verify**: `tests/test_access.py#TestShareStorage` – a duplicate (List, User) Share raises `IntegrityError`; a new Share has `created_at` set; deleting the List via `DELETE /api/lists/{id}`, deleting the Owner User and deleting the Recipient User each leave 0 Shares for it
  - **SATISFIES**: SC01

- **TI02** `src/app/core/access.py` holds `get_viewable_list` and `get_owned_list` per ADR-002
  - **Verify**: `tests/test_access.py#TestAccessHelpers` – the Owner gets the List from both helpers; a Recipient gets it from `get_viewable_list` and `None` from `get_owned_list`; a stranger and an unknown id get `None` from both
  - **SATISFIES**: S01, S03, S05

- **TI03** `get_list` uses `get_viewable_list`; `update_list`, `delete_list` and each id in `reorder_lists`, plus its `Referer` active-List lookup, use `get_owned_list`, keeping the silent skip (RULE-D05)
  - Drop the unused sidebar query in `update_list` (ADR-002 Implementation Notes).
  - **Verify**: `tests/test_access.py#TestRecipientRefused` – Recipient update and delete of the List answer 404 with name, List Description, List Color and the List row unchanged; Recipient Reorder answers 200 with the Positions of scenario S04
  - **SATISFIES**: S03, S04, SC02

- **TI04** Every Task route resolves its List through the helpers – `search_todos` through `get_viewable_list`, the rest through `get_owned_list` – answering refusals 404 with "List not found" or "Task not found" (the same body for missing and refused), and `_verify_list_access` is deleted
  - `get_todo` carries the one-line comment saying why a read uses the Owner helper (ADR-002 Implementation Notes).
  - The missing-Task branches answer "Todo not found" today (`src/app/routes/todos.py#get_todo`, `update_todo`, `toggle_todo`); they change to "Task not found" with the refused branches (ADR-003 Decision, the `Ubiquitous Language` document's "Task (not todo)").
  - **Verify**: `tests/test_access.py#TestRecipientRefused` – Recipient Quick Add, update, Toggle Completion, delete and reorder of a Task, and `GET /api/todos/{id}`, each answer 404 per scenario S03 with the Task's Title, Completed state and Position, and the List's Task count, unchanged in the database
  - **SATISFIES**: S03, SC02

- **TI05** `app_list_page` resolves the Active List through `get_viewable_list`, keeping the 302 to `/app` when it returns `None`
  - **Verify**: `tests/test_access.py#TestNoAccess` – for a stranger and for a User whose Share was deleted, the List fragment, Search, `GET /api/todos/{id}` and `PUT /api/todos/{id}` answer with the status and body of the same request for a nonexistent id, the body omits the Task's Title, the Title is unchanged in the database, and the List page answers 302 with `location` `/app` (`follow_redirects=False`)
  - **SATISFIES**: S05, SC02

- **TI06** `todo_list_content.html`, `todos_list.html` and `todo_item.html` render change controls only when `can_edit` is true and show the Owner's email in the List header when it is false; every route rendering them passes `can_edit` and `owner_email`
  - A Recipient still sees each Task's Completed state (the `completed` class); the empty-List copy invites adding a Task only when `can_edit` is true.
  - The browser check of the Recipient view runs in story S02's Final Validation Checklist, because no UI in this story creates a Share.
  - ASSUMPTION: the label wording around the Owner's email (for example "Shared by owner@example.com") and how the Completed state shows without the checkbox's toggle request (a disabled checked checkbox, or the `completed` styling alone) are the executor's choice; the PRD fixes only that the List is labelled with the Owner's email and that no Toggle Completion control appears – a design contract for the Recipient view would fix both.
  - **Verify**: `tests/test_access.py#TestRecipientReading` – the page and fragment of scenario S01 contain the three Titles in Position order, "2 litres", the `overdue`, `due-today` and `completed` markers and `owner@example.com`, and none of `quick-add-form`, `/toggle`, `edit-todo-btn`, `delete-todo-btn`, `todo-drag-handle`, `edit-list-header-btn`, `delete-list-header-btn`, `openEdit`, `confirmDelete`; the Search of scenario S02 returns its Tasks under the same absence checks
  - **SATISFIES**: S01, S02

- **TI07** Owner views render every change control on every render site
  - Depends on TI03–TI06.
  - **Verify**: `tests/test_access.py#TestOwnerViews` – the Owner's List page, List fragment, Search, Quick Add, update, Toggle Completion and `GET /api/todos/{id}` responses each contain `/toggle`, `edit-todo-btn`, `delete-todo-btn` and `todo-drag-handle` for the Task they render; the page and fragment also contain `quick-add-form`, `edit-list-header-btn` and `delete-list-header-btn`; the List fragment does not contain the Owner's email
  - **SATISFIES**: S06

- **TI08** `create_list` and `update_list` reject a List Color that does not match `^#[0-9a-fA-F]{6}$` with the error alert of scenario S07, status 200, before any write
  - Follow the inline name checks in `src/app/routes/todo_lists.py#create_list`; use the same pattern as `src/app/models/todo_list.py#TodoListCreate`.
  - **Verify**: `tests/test_todo_lists.py#TestTodoLists::test_list_color_must_be_hex` – both invalid colors of scenario S07 answer 200 with the alert, no "Party" row exists, "Groceries" keeps `#10b981`, and `#00FF00` saves on create and update
  - **SATISFIES**: S07

- **TI09** `tests/test_todos.py#TestTodoAccess` expects 404 for another User's Task, with the response omitting the Task's Title (GET) and the Title unchanged in the database (PUT)
  - **Verify**: `tests/test_todos.py#TestTodoAccess` – both tests assert 404 plus the added assertions
  - **SATISFIES**: S05

- **TI10** CLAUDE.md Conventions ("Naming", "Ownership", "Not found / forbidden", Inconsistencies "Optional types", "Ownership check", "Error status codes"), `docs/ARCHITECTURE.md`, and RULE-D02, RULE-D03, RULE-D20 and GAP-D08 in `docs/requirements-discovered.md` describe the access helpers, Shares, and the 404 refusal rule
  - **Verify**: `cmd: test -z "$(git grep -n -e _verify_list_access -- CLAUDE.md docs/ARCHITECTURE.md docs/requirements-discovered.md src)"` – no reference to the deleted helper remains; then `cmd: test -z "$(git grep -n -e 403 -e "TodoList.id ==" -- CLAUDE.md docs/ARCHITECTURE.md src/app/routes)"` – no 403 rule or response remains, and no route filters a List by id outside `src/app/core/access.py`; RULE-D20 and GAP-D08 read as settled by ADR-003
  - Run the `cmd:` checks in Git Bash, where `test -z "$(git grep ...)"` exits 0 on no match and 1 on a match. PowerShell has no `test` command; there the bare `git grep` exits 1 on no match, which is the pass.
  - **SATISFIES**: SC02, SC03



## Implementation Observations

- ASSUMPTION: the Recipient's List header label reads "Shared by <owner email>" (`p.list-header-owner`, muted 13px), and a Recipient sees each Task's Completed state as a disabled `sl-checkbox` (checked when Completed) plus the `completed` class – a design contract for the Recipient view would change either (TI06).
- ASSUMPTION: a Recipient's empty List reads "No todos yet." without the invitation to add one – a copy decision would replace it (TI06).
- ASSUMPTION: the tests' Owner of "Groceries" is the conftest `test_user` (`test@example.com`), so scenario S01's `owner@example.com` is asserted as the Owner's actual email (`Shared by test@example.com`) – a requirement for that literal address would add a second Owner fixture (TI06, `tests/test_access.py#groceries`).
- Boy Scout tidies: `src/app/routes/pages.py` drops the unused `get_optional_user_id` import; `tests/conftest.py` and `tests/test_todos.py#TestTodoAccess` move in-function imports to module top (CLAUDE.md Inconsistencies, "Imports inside functions"); `docs/requirements-discovered.md` RULE-D10 and GAP-D04 record the new List Color rule; the CLAUDE.md Inconsistencies bullet "Ownership check" is removed as resolved by ADR-002.
- Deferred to story S02's Final Validation Checklist (per TI06): the browser check of the Recipient view, because no UI in this story creates a Share. This story's evidence for S01 [runtime] is the real app run through `TestClient` (`tests/test_access.py#TestRecipientReading`).
- NOTICED BUT NOT TOUCHING: user-facing copy still says "todo" ("Search todos...", "No todos yet", "Add a new todo...", "Edit todo") where the `Ubiquitous Language` document fixes "Task" – a copy pass across the templates, outside this story's scope.
- Reviewed: a fresh reviewer subagent ran `andthen:review --quick --fix` against this FIS and found 6 issues, 5 of them fixed in the one repair round. F1 (MEDIUM, code-defect): `HEX_COLOR.match` accepted `#00FF00\n` because `$` matches before a trailing newline. Both checks now use `fullmatch`, with a regression assertion in `test_list_color_must_be_hex`. F2–F4 (LOW, docs): RULE-D04 now admits a Recipient's Search, GAP-D09 is marked settled, and the CLAUDE.md fixture list names `recipient_user` and `recipient_client`. F5 (LOW, test): the Priority assertion now checks Milk's `priority-high` class rather than a string `app.html` always holds. Open as a Note: F6 (HIGH). Every endpoint's authorization changed and only the code lens ran, so a security review is recommended (`andthen:review` security lens, on this story or at plan end). Routing: Note.
