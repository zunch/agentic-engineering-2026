# Share by email and Shared with me

**Plan**: docs/specs/let-people-share-their-lists/plan.json
**Story-ID**: S02

## Feature Overview and Goal

**Intent**: Household members act on stale copies of a List because nothing in the app lets an Owner hand them the current one; this story lets the Owner grant that view by email and lets the Recipient find it in their own sidebar.

**Expected Outcomes**:

- [OC01] An Owner shares a List with a registered household member in at most three interactions from the List header, and an input that cannot create a new Share says why and creates none.
- [OC02] A Recipient finds every List shared with them in their own "Shared with me" sidebar section, with its Owner's email and Incomplete Count, and opens it from there, without it mixing into their own Lists or their Reorder.
- [OC03] Only the Owner sees and changes who a List is shared with: anyone else's share or Recipient-list request answers exactly as for a missing List.


## Required Context

- `docs/specs/let-people-share-their-lists/prd.md#fr1-share-a-list-by-email` – the acceptance seeds and fixed notice copy of scenarios S01, S02 and S05.
- `docs/specs/let-people-share-their-lists/prd.md#fr2-shared-with-me` – the acceptance seeds of scenarios S06–S10.
- `docs/specs/let-people-share-their-lists/prd.md#fr4-manage-recipients-and-revoke` – its first criterion only (the dialog lists every Recipient by email), scenario S03; Revoke is story S03's.
- `docs/specs/let-people-share-their-lists/prd.md#non-functional-requirements` – the Security rows (a Recipient-refusal test per write endpoint, the missing-List answer per read endpoint) and the Performance and Usability rows story S01 left to this story.
- `docs/adrs/ADR-001-share-storage-list-shares-table.md#decision` – what the Share-creating route must check itself, and the List-first join for every Share listing.
- `docs/adrs/ADR-002-list-access-helpers.md#decision` – `get_shared_lists`, which this story adds to `src/app/core/access.py` (story S01 added the other two helpers), and the Owner-only rows for share and the Recipient list.
- `docs/adrs/ADR-003-refusals-answer-404.md#decision` – the refusal status and body for both share routes.
- `docs/specs/let-people-share-their-lists/plan.json#sharedDecisions` – "Read-only render contract", "Share routes module" and "Shared with me section": the router, partial and DOM-id names this story creates and story S03 extends.


## Acceptance Scenarios

- **S01 [OC01,OC02] [runtime] An Owner shares a List and the Recipient opens it from Shared with me**
  - **Given** `owner@example.com` owns "Groceries" with the Tasks "Milk" and "Bread", and `partner@example.com` is a registered User with no Shares
  - **When** the Owner submits `partner@example.com` in the share dialog of "Groceries", then `partner@example.com` loads `/app` and opens the "Groceries" entry under "Shared with me"
  - **Then** the share answers 200 with `partner@example.com` in the dialog's Recipient list; the Recipient's page shows "Shared with me" with "Groceries" and `owner@example.com`; and opening the entry answers 200 with "Milk" and "Bread" and no Quick Add form

- **S02 [OC01] Each input that cannot create a new Share says why and creates none**
  - **Given** `owner@example.com` owns "Groceries", already shared with `partner@example.com`
  - **When** the Owner submits, one at a time: `nobody@example.com` (no such User), `Partner@example.com` (case differs), `owner@example.com` (their own), `partner@example.com` (already a Recipient), an empty field, and `not-an-email`
  - **Then** each answers 200 with, in order: "No user with that email" twice, "You already own this list", "Already shared with partner@example.com", and a validation error for the last two; afterwards "Groceries" still has exactly one Share, held by `partner@example.com`
  - ASSUMPTION: the validation error reuses Log In's "Invalid email format" for both a blank and a malformed email, and emails are matched as entered, untrimmed, as Log In does – a copy or normalisation decision from the user would change this scenario and task TI03.

- **S03 [OC03] The Owner's share dialog lists every Recipient of the List by email**
  - **Given** "Groceries" is shared with `partner@example.com` and then `kid@example.com`, and the Owner's other List "Chores" is shared with `neighbour@example.com`
  - **When** the Owner opens the share dialog of "Groceries", and of a List of theirs with no Shares
  - **Then** the "Groceries" dialog lists `partner@example.com` and `kid@example.com` and neither `owner@example.com` nor `neighbour@example.com`; the unshared List's dialog lists no email

- **S04 [OC01] [runtime] Sharing takes three interactions from the List header**
  - **Given** the Owner has "Groceries" open
  - **When** they activate Share in the List header, enter an email and submit
  - **Then** the share dialog opens on the first interaction with an email field and a submit control, the submit creates the Share, and the dialog stays open showing the updated Recipient list; after a notice from scenario S02 the entered email stays in the field for correction

- **S05 [OC03] Anyone but the Owner is refused as for a missing List**
  - **Given** "Groceries" shared with `partner@example.com`, and `stranger@example.com`, who holds no Share
  - **When** the Recipient and the stranger each submit `kid@example.com` to share "Groceries" and each request its Recipient list
  - **Then** each answers 404 with the "List not found" alert, the same status and body as the same request for a nonexistent List id, no body contains `partner@example.com`, and "Groceries" still has exactly one Share; the Recipient's page and List fragment of "Groceries" offer no Share control

- **S06 [OC02] Shared with me lists each shared List with its Owner's email and Incomplete Count**
  - **Given** `partner@example.com` owns a List also named "Groceries"; `owner@example.com` shared their "Groceries" (List Color `#10b981`; Tasks "Milk" and "Bread" Incomplete, "Eggs" Completed) with them first, and `aunt@example.com` shared "Recipes" with them later
  - **When** `partner@example.com` loads a page of the app
  - **Then** "Shared with me" sits below their own Lists and shows "Groceries" with `#10b981`, `owner@example.com` and the count 2, then "Recipes" with `aunt@example.com`; their own "Groceries" shows under their own Lists without an Owner's email; and each shared entry opens its List in the main area with the List page URL `/app/lists/{id}`

- **S07 [OC02] A User with no Shares sees no Shared with me section**
  - **Given** `owner@example.com` owns "Groceries" and holds no Share
  - **When** they load the List page of "Groceries"
  - **Then** the page contains no "Shared with me" heading

- **S08 [OC02] A Recipient who owns no Lists reaches their shared Lists from `/app`**
  - **Given** `partner@example.com` owns no List and holds a Share of "Groceries"
  - **When** they load `/app`
  - **Then** it answers 200 without redirecting, and shows "Shared with me" with "Groceries" and `owner@example.com`

- **S09 [OC02] Reorder of own Lists leaves Shared with me out**
  - **Given** `partner@example.com` owns "A" (Position 0) and "B" (Position 1) and holds a Share of "Groceries"
  - **When** they load a page and Reorder their Lists to B, A
  - **Then** no "Shared with me" entry sits inside the Reorder form or posts a List id with it; the Reorder answer holds "B" and "A" and no "Groceries" entry; B and A take Positions 0 and 1; and the next page load still shows "Groceries" under "Shared with me"

- **S10 [OC02] A List whose Share ended or whose List was deleted is gone on the next load**
  - **Given** `partner@example.com` holds Shares of "Groceries" and "Recipes" from `owner@example.com`, and of "Chores" from `aunt@example.com`
  - **When** their Share of "Groceries" is deleted (as story S03's Revoke and Leave will), the Owner deletes "Recipes" through its delete route, and the Recipient loads `/app` again
  - **Then** "Shared with me" shows "Chores" only

- **S11 [OC02] [runtime] The app page stays fast with shared Lists**
  - **Given** a User owns 10 Lists and holds Shares of 10 Lists of another Owner, each List holding 5 Tasks
  - **When** they load the List page of their first own List
  - **Then** the answer is 200 within 300 ms, showing all 10 shared entries
  - ASSUMPTION: "locally" is measured in the test suite through the test client on its in-memory database, with 5 Tasks per List as the author's load – a measurement against `uv run uvicorn` with a file database, or a different Task load, would move this check to the Final Validation Checklist.


## Structural Criteria

- **SC01** Owner-controlled values (List name, List Color, emails) reach the new Share control, Recipient list and Shared with me markup only through element content and `data-*` or `hx-*` attributes, never an inline `onclick` (ADR-002 Consequences, GAP-D03).
- **SC02** The project documents agents load describe the share routes and the Shared with me section: `docs/ARCHITECTURE.md` (components, page routes, data flow, test inventory) and the `CLAUDE.md` Conventions' "Routers" line, which must now allow a second router on `/api/lists`.


## Scope & Boundaries

### Work Areas
- `src/app/core/access.py` – `get_shared_lists`.
- `src/app/routes/shares.py` (new), `src/app/main.py` – the share routes and their registration.
- `src/app/routes/pages.py` – `app_page`, `app_list_page` pass the shared Lists.
- `src/app/templates/app.html`, `partials/todo_list_content.html`, `partials/share_recipients.html` (new), `partials/shared_lists.html` (new) – the share dialog, the header Share control, the Recipient list, the sidebar section.
- `src/app/static/js/app.js`, `src/app/static/css/styles.css` – opening the share dialog; styles for the dialog list and the section.
- `tests/test_access.py`, `tests/test_shares.py` (new), `tests/test_integration.py`.
- `docs/ARCHITECTURE.md`, `CLAUDE.md` (Conventions).

### What We're NOT Doing
- Revoke in the dialog, Leave on the shared entry or header, and the Share count in the delete confirmation – story S03, which adds them to `share_recipients.html`, `shared_lists.html` and the share router.
- Showing "Shared with me" in fragments that re-render the sidebar (`GET /api/lists`, the Reorder answer) – the section lives outside `#sidebar-lists`, so those swaps leave it in place, and it refreshes on page load (PRD Out of Scope: live updates).
- Case-insensitive or trimmed email matching – RULE-D06 (`docs/requirements-discovered.md`): Log In matches the email exactly, with no normalization, and sharing matches the same way.
- Telling the Recipient a List was shared with them, or the Recipient seeing other Recipients – PRD Out of Scope.
- Marking a List as shared in the Owner's own sidebar entry – no FR asks for it.
- Gating anything story S01 already gates on `can_edit`, or re-testing the read-only rendering of a shared List – story S01's scenarios own it; this story adds only the Share control to that gate.


## Architecture Decision

**Approach**: A new router `src/app/routes/shares.py` (plan "Share routes module") serves `GET` and `POST /api/lists/{list_id}/shares`, each resolving the List through `get_owned_list` (ADR-002) and answering refusals per ADR-003; the share dialog in `app.html` loads and submits through it and swaps `partials/share_recipients.html`. `get_shared_lists` feeds `partials/shared_lists.html`, rendered by the page routes below the `#sidebar-lists` form (plan "Shared with me section").
**Why this over the floor**: After story S01 no route creates a Share and a Recipient reaches a shared List only by its URL, which fails FR1 ("the Owner opens a share dialog, enters an email") and FR2 ("a Recipient's sidebar shows a 'Shared with me' section").


## Constraints & Gotchas

- **Constraint**: Validation failures answer 200 (CLAUDE.md Conventions), so HTMX counts a scenario S02 notice as a successful request, both for `hx-on::after-request` resets and for the `htmx:afterRequest` handler in `app.html` that closes every dialog it lists. Workaround: keep the share dialog out of that handler's list, and clear the email field only when the answer holds no notice, so scenario S04's dialog stays open and the mistyped email stays editable.
- **Constraint**: `initButtonHandlers` in `src/app/static/js/app.js` re-binds click listeners on every `htmx:afterSwap` (GAP-D22), so after k swaps one click fires k+1 handlers. Workaround: load the share dialog's Recipient list through the Share control's own `hx-get` (or once per dialog open), never inside a listener bound by `initButtonHandlers` (TI04).
- **Constraint**: `.sidebar` is a flex column with `overflow: hidden`, and `.sidebar-lists` has `flex: 1; overflow-y: auto` (`src/app/static/css/styles.css`), so a section placed after the `#sidebar-lists` form is pinned to the sidebar's bottom and clipped. Workaround: wrap the own-Lists form and "Shared with me" in one scrolling container, so the section follows the own Lists and scrolls with them (TI05).


## Implementation Plan

### Implementation Tasks

- **TI01** `src/app/core/access.py#get_shared_lists` returns the Lists shared with a User per ADR-002, `TodoList`-first, ordered by Share `created_at`
  - **Verify**: `tests/test_access.py#TestSharedLists` – with Shares seeded at distinct `created_at` values, a Recipient gets their shared Lists oldest Share first; their own Lists, Lists shared only with another User, and a Share whose List row is gone are absent; a User with no Shares gets an empty list
  - **SATISFIES**: S06, S10

- **TI02** `GET /api/lists/{list_id}/shares` in `src/app/routes/shares.py`, registered in `src/app/main.py`, renders `partials/share_recipients.html` with the List's Recipients' emails to the Owner, and the "List not found" alert with 404 to anyone else
  - Render from the List's Shares joined to their Users (each row with its Share id and the Recipient's email), oldest first, because story S03 adds a Revoke action per row keyed by the Share id.
  - Follow `src/app/routes/todo_lists.py#get_list` for the handler shape and the error partial.
  - **Verify**: `tests/test_shares.py#TestShareRecipients` – scenario S03's two dialogs; the Recipient's and the stranger's requests of scenario S05 answer 404 with a body equal to the request for a nonexistent List id and without `partner@example.com`
  - **SATISFIES**: S03, S05

- **TI03** `POST /api/lists/{list_id}/shares` with an `email` form field creates a Share for the User registered under exactly that email when the caller owns the List, and otherwise answers per scenarios S02 and S05, each answer rendering the Recipient list of TI02 with any notice above it
  - Every FR1 outcome that creates no Share – "No user with that email", "You already own this list", "Already shared with <email>" and the invalid email – renders through `partials/error.html`.
  - ASSUMPTION: "Already shared with <email>" renders through partials/error.html (danger variant) like the three errors, although the PRD calls it a notice – a styling decision from the user would add a non-danger variant.
  - Check in this order: List access (404), email format (follow `src/app/routes/auth.py#login`'s `EmailStr._validate`), User lookup, the Owner's own email, an existing Share; checking the duplicate before inserting, so the unique constraint never raises in this path. A blank field reaches the route as `""` and fails the format check with 200 (observed through `POST /auth/login` on FastAPI 0.122.0).
  - **Verify**: `tests/test_shares.py#TestShareCreate` – a valid share answers 200 listing the new email and leaves exactly one Share with that List and User and `created_at` set; each input of scenario S02 answers 200 with its message in a `variant="danger"` alert and the Share count unchanged; the Recipient's and the stranger's share of scenario S05 answer 404 with no Share added; the same POST to a nonexistent List id answers the same 404 body
  - **SATISFIES**: S01, S02, S05

- **TI04** The Owner's List header offers a Share control that opens the share dialog in `app.html`, loads its Recipient list, and points its email form at the List's share route; a Recipient's header offers none
  - Gate the control on `can_edit` in `partials/todo_list_content.html` (plan "Read-only render contract"). Follow `src/app/static/js/app.js#openEditListDialog` and its `.edit-list-header-btn` handler, which read the List id from `#list-content`'s `data-list-id`, for opening the dialog only; load its Recipient list per the GAP-D22 Constraint, and give the control no inline `onclick`.
  - The dialog's email field is `type="email" required`, as Log In's is (`src/app/templates/login.html`).
  - **Verify**: `tests/test_shares.py#TestShareDialog` – the Owner's List page and List fragment contain the `share-list-btn` control, and its tag carries no `onclick`; the page contains the share dialog with an `email` input carrying `type="email"` and `required` inside a form; the Recipient's List page and List fragment of "Groceries" contain no `share-list-btn`
  - **SATISFIES**: S04, S05, SC01

- **TI05** The page routes pass `get_shared_lists` to `app.html`, which renders `partials/shared_lists.html` below the `#sidebar-lists` form only when it is non-empty: a "Shared with me" heading, then per List an entry `shared-list-{id}` with List Color, name, Owner's email and Incomplete Count that loads the List into `#main-content` and pushes `/app/lists/{id}`; `app_page` keeps rendering `/app` without a redirect for a User with no own Lists, as it does today, now with the section
  - Follow `partials/todo_list_item.html` for the entry's color, count and `hx-*` attributes, without its drag handle, `list_id` input, edit and delete controls, or `list-{id}` ids; mark the Active List's entry `active`, and extend the `htmx:afterSwap` active-List marking in `app.js` to `shared-list-{id}`.
  - **Verify**: `tests/test_shares.py#TestSharedWithMe` – scenarios S06–S10 through `GET /app` and `GET /app/lists/{id}`: S06's order, values and `hx-get`/`hx-push-url` targets, with no `onclick` in the section; S07's absent heading; S08's 200 without a `location` header (`follow_redirects=False`); S09's form slice (from `id="sidebar-lists"` to its `</form>`) without the shared List's id, the Reorder answer without it, and the Positions; S10's remaining entry
  - **SATISFIES**: S06, S07, S08, S09, S10, SC01

- **TI06** One journey proves the share flow end to end through real requests, with no Share seeded
  - Depends on TI03–TI05. Log the second User in by `create_session` and `client.cookies.set` (CLAUDE.md Conventions, Testing).
  - **Verify**: `tests/test_integration.py#TestUserJourneys::test_owner_shares_list_and_recipient_opens_it` – scenario S01: the Owner's share POST, the Recipient's `/app` (following redirects) with the entry and `owner@example.com`, and the entry's `hx-get` target answering 200 with both Tasks and without `quick-add-form`
  - **SATISFIES**: S01

- **TI07** The app page with 10 own and 10 shared Lists answers within 300 ms
  - Depends on TI05.
  - **Verify**: `tests/test_shares.py#TestSharedWithMe::test_app_page_with_ten_shared_lists_is_fast` – scenario S11, timing one `GET /app/lists/{id}` with `time.perf_counter` after one warm-up request, asserting 200, all 10 `shared-list-` entries and under 0.3 s
  - **SATISFIES**: S11

- **TI08** `docs/ARCHITECTURE.md` and the `CLAUDE.md` Conventions describe the share routes and the Shared with me section per SC02
  - **Verify**: `cmd: git grep -n --all-match -e "routes/shares.py" -e "Shared with me" -- docs/ARCHITECTURE.md` – both appear, in the components table and the page-route or data-flow rows; then `cmd: git grep -n -e "shares.py" -- CLAUDE.md` – the "Routers" convention names the second router on `/api/lists`
  - **SATISFIES**: SC02


## Final Validation Checklist

State for every item: the app running via `uv run uvicorn app.main:app --reload`, and a second User registered through `/register`, since the seed holds only `demo@example.com`; from the fourth item on, a List of `demo@example.com` shared with that User.

- As `demo@example.com` with a List open, one click on Share in the List header opens the share dialog with its Recipient list (scenario S04).
- Sharing with the second User's email keeps the dialog open with that email listed, and the email field clears (scenario S04).
- Submitting an unknown email, then `demo@example.com`, shows each notice and keeps the entered email in the field (scenarios S02, S04).
- As the second User, clicking the "Shared with me" entry opens the List in the main area and marks the entry active (scenario S06).
- As the second User, the opened List shows story S01's read-only rendering: the Owner-email label, a Task `demo@example.com` completed beforehand shown as Completed, and no Quick Add, Toggle Completion, edit, delete or drag control (story S01's scenario S01).


## Discovered Requirements

- **Title**: Reuse story S01's Recipient fixtures. **Description**: `tests/conftest.py` provides `recipient_user` (`recipient@example.com`, holding a Share of `test_list`, seeded through `db_session`) and `recipient_client` (the shared `client` logged in as that User); tests needing a Recipient use them, and a test that creates its own User avoids `recipient@example.com` while `recipient_user` is active, since `users.email` is unique. Templates show the Owner-email label as `<p class="list-header-owner">Shared by {{ owner_email }}</p>` under the List header when `can_edit` is false. **Rationale**: the fixtures and label markup were built in story S01 after this FIS was written. **Interpretation**: additive test and markup facts; no scenario or Expected Outcome changes. **Traced from**: S01/TI01, S01/TI06. **Date**: 2026-12-03.


## Implementation Observations

- ASSUMPTION: the Shared with me entry and the share dialog render the List Color through a `style="background-color: …"` attribute, as `todo_list_item.html` does, reading SC01's "element content and `data-*` or `hx-*` attributes" as excluding inline handlers rather than styles (the color is `#RRGGBB`-validated since S01, and Jinja autoescapes the attribute) – a ruling that SC01 bars `style` too would move the color to a CSS class or a script reading `data-list-color`.
- ASSUMPTION: the share form clears its email field only when the answer contains no `<sl-alert` (`hx-on::after-request` on `#share-list-form`), the notice marker of `partials/error.html` – a non-alert notice variant would need another marker.
- ASSUMPTION: the share dialog's Recipient list shows "Not shared with anyone yet." when the List has no Shares – the PRD fixes no copy for the empty state; a copy decision would change only `partials/share_recipients.html`.
- ASSUMPTION: a shared entry keeps its Incomplete Count visible on hover (`.list-item.shared-list-item:hover .list-count`), because it has no actions to make room for in this story – story S03's Leave action may restore the hide-on-hover.
- NOTICED BUT NOT TOUCHING: `initButtonHandlers` in `src/app/static/js/app.js` re-binds the edit and delete listeners on every `htmx:afterSwap` (GAP-D22), and the share dialog's swaps into `#share-recipients` count as swaps too, so after opening the dialog an edit or delete click fires its handler more than once (both handlers are idempotent). Fixing GAP-D22 means making those listeners delegated, a change to every edit and delete control outside this story.
- NOTICED BUT NOT TOUCHING: `docs/KEY_DEVELOPMENT_COMMANDS.md` still quotes "63 passed" for the suite timing; the suite is now 120 tests in about 1.4 s, still within the fast tier's intent.

**Chain Attestation**
- OC01: scenarios S01, S02, S04 are carried by TI03 (`POST /api/lists/{id}/shares` with every FR1 refusal checked before insert), TI04 (the `can_edit`-gated `share-list-btn` whose `hx-get` loads the Recipient list, the `share-list-dialog` kept out of the close-on-success handler) and TI06 (the journey through real requests).
- OC02: scenarios S01, S06–S11 are carried by TI01 (`get_shared_lists`, `TodoList`-first join ordered by Share `created_at`), TI05 (`partials/shared_lists.html` rendered below the `#sidebar-lists` form by both page routes, entries `shared-list-{id}` loading into `#main-content`), TI06 and TI07 (the timed page load).
- OC03: scenarios S03 and S05 are carried by TI02 (`GET /api/lists/{id}/shares` through `get_owned_list`, ADR-003 404 body), TI03's same access check, and TI04's `can_edit` gate on the Share control.
- Discovered Requirement "Reuse story S01's Recipient fixtures": `tests/test_shares.py` creates its own Users with emails other than `recipient@example.com` and never combines them with `recipient_user`, and the opened shared List shows S01's `Shared by owner@example.com` label (`TestSharedWithMe::test_section_lists_shared_lists_with_owner_and_count`).

**Proof lines (pre-review)**
- Full tier: `uv run pytest -q` -> exit=0, 120 passed in 1.39s
- TI01 `uv run pytest tests/test_access.py::TestSharedLists` -> exit=0, 2 passed in 0.06s
- TI02 `uv run pytest tests/test_shares.py::TestShareRecipients` -> exit=0, 2 passed in 0.06s
- TI03 `uv run pytest tests/test_shares.py::TestShareCreate` -> exit=0, 8 passed in 0.15s
- TI04 `uv run pytest tests/test_shares.py::TestShareDialog` -> exit=0, 3 passed in 0.10s
- TI05 `uv run pytest tests/test_shares.py::TestSharedWithMe` -> exit=0, 6 passed in 0.19s
- TI06 `uv run pytest tests/test_integration.py::TestUserJourneys::test_owner_shares_list_and_recipient_opens_it` -> exit=0, 1 passed in 0.06s
- TI07 `uv run pytest tests/test_shares.py::TestSharedWithMe::test_app_page_with_ten_shared_lists_is_fast` -> exit=0, 1 passed in 0.08s
- TI08 `git grep -n --all-match -e "routes/shares.py" -e "Shared with me" -- docs/ARCHITECTURE.md` -> exit=0, 8 lines (components table rows 20, 21, 24, 28; data flow 10, 11); `git grep -n -e "shares.py" -- CLAUDE.md` -> exit=0, the "Routers" line
- Falsifiability: swapping `get_owned_list` for `get_viewable_list` in `routes/shares.py` failed 2 tests (both non-Owner refusals); forcing the section on failed `test_user_with_no_shares_sees_no_section`; both restored.
- Repair after review: `openShareListDialog` in `app.js` now clears `#share-recipients` before the List's `hx-get` answers, so a previous List's Recipients never sit beside a form pointed at another List. This was review finding F4, applied by the executor. The full tier was re-run after it: `uv run pytest -q` -> exit=0, 120 passed in 1.49s.

**Visual validation**
- Run by a fresh reviewer with the `andthen:visual-validation` skill, using Playwright Chromium at 1280x800 against `uv run uvicorn app.main:app --port 8765`. Screenshots are in `.agent_temp/vv-s02/`.
- Verdict: pass on all six states: the Share control and dialog, sharing, both notices, Shared with me with its active entry, the read-only List, and light and dark themes.
- The run also exercised the Final Validation Checklist items: the dialog stays open, the field clears on success and keeps the email after a notice, the entry opens its List and is marked active, and the read-only rendering shows the Completed Task.
- Open P3 (cosmetic): the share notice renders under the "Shared with" heading rather than beside the email field (`partials/share_recipients.html`). Routing: Note, carried to S03.
- Open P3 (cosmetic): the color bar of a shared entry sits at x=20, against x=51 for an own entry, in a mixed sidebar (`.shared-list-item` in `styles.css`). Routing: Note, carried to S03.
- Open P3 (pre-existing): dark-theme `.list-item.active` gives low contrast to the secondary text, both own and shared. Routing: Note.
- Coverage gaps: only the 1280px width was checked, and no real-pointer hover or keyboard focus.

Reviewed: a fresh reviewer ran `andthen:review --quick --fix --auto` (gap and code lenses) over the S02 diff and found no code defect; every Chain Attestation sentence holds. The repair round fixed F1 (ARCHITECTURE.md test-table indent) and F2 (blank lines in tests/test_access.py); the executor fixed F4 (stale Recipients when the dialog reopens). F3 (S04 runtime proof missing) was closed by the visual validation pass. Still open as Notes: F5 (two lazy queries per shared entry, within S11's 300 ms) and F6 (field reset keyed on `<sl-alert`, an ASSUMPTION), plus the three P3 visual findings above.
