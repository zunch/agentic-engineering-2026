# Revoke and Leave

**Plan**: docs/specs/let-people-share-their-lists/plan.json
**Story-ID**: S03

## Feature Overview and Goal

**Intent**: A Share made by mistake or no longer needed has to be undoable by whichever side notices it, and an Owner must not cut household members off without knowing it when deleting a shared List.

**Expected Outcomes**:

- [OC01] The Owner takes any one Recipient's access away from the share dialog, and that Recipient no longer sees the List from their next page load.
- [OC02] A Recipient drops a shared List they no longer need, from its "Shared with me" entry or its header, and lands back on their own Lists.
- [OC03] Ending a Share is safe from either side: one that is already gone ends without an error, and a User who may not end a Share changes nothing.
- [OC04] Before deleting a shared List, the Owner is told how many people will lose access.


## Required Context

- `docs/specs/let-people-share-their-lists/prd.md#fr4-manage-recipients-and-revoke` – acceptance seeds of scenarios S01–S04.
- `docs/specs/let-people-share-their-lists/prd.md#fr5-leave-a-shared-list` – acceptance seeds of scenarios S05–S08; its first criterion ("if that List was open") sets where a Leave lands (TI03).
- `docs/specs/let-people-share-their-lists/prd.md#edge-cases` – the delete-confirmation copy of scenario S09.
- `docs/specs/let-people-share-their-lists/prd.md#non-functional-requirements` – Security rows: a refusal test per new write endpoint, and the Recipient write-endpoint row as TI03 reads it.
- `docs/adrs/ADR-002-list-access-helpers.md#decision` – the helper each new route uses (Revoke: `get_owned_list`; Leave: the caller's own Share plus an Owner check), the Revoke lookup filtered on both Share id and List id, and the Owner-only Share count (Architecture Decision).
- `docs/adrs/ADR-003-refusals-answer-404.md#decision` – the 404 refusal and its exceptions for Revoke and Leave (a missing Share is not a refusal; Leave by the Owner answers 404).
- `docs/specs/let-people-share-their-lists/plan.json#sharedDecisions` – "Read-only render contract" (Leave only where `can_edit` is false, beside the Owner-email label), "Share routes module" and "Shared with me section": the router and partials story S02 creates and this story extends.


## Acceptance Scenarios

- **S01 [OC01] The Owner Revokes one Recipient from the share dialog**
  - **Given** `test@example.com` owns "Groceries", shared with `r1@example.com` and `r2@example.com`
  - **When** the Owner Revokes `r1@example.com` from the share dialog
  - **Then** the answer is 200 and the dialog's Recipient list shows `r2@example.com` and no longer `r1@example.com`; in the database r1's Share is gone and r2's remains

- **S02 [OC01] A Revoked Recipient loses the List on their next page load**
  - **Given** scenario S01 after the Revoke, and `r1@example.com` owns no Lists
  - **When** r1 loads `/app`, loads the List page of "Groceries", and requests its List fragment
  - **Then** `/app` answers 200 without "Groceries" (no "Shared with me" entry for it), the List page redirects to `/app`, and the fragment answers 404 "List not found"

- **S03 [OC03] Revoking a Share that is already gone refreshes the dialog without an error**
  - **Given** "Groceries" shared with `r1@example.com`, whose Share was just Revoked (or Left); and the Owner's second List "Chores", shared with `r2@example.com`
  - **When** the Owner Revokes r1 again from "Groceries", and separately sends a Revoke on "Groceries" carrying the Share id of r2's Share of "Chores"
  - **Then** both answer 200 with the current Recipient list of "Groceries", and r2's Share of "Chores" still exists

- **S04 [OC03] Nobody but the Owner can Revoke**
  - **Given** "Groceries" shared with `r1@example.com` and `r2@example.com`, and `stranger@example.com` with no Share
  - **When** r2 Revokes r1's Share, r1 Revokes their own Share, and the stranger Revokes r1's Share
  - **Then** each answers 404 and both Shares still exist

- **S05 [OC02] A Recipient Leaves the shared List they have open**
  - **Given** "Groceries" owned by `test@example.com` and shared with `r1@example.com`, who owns no Lists and has "Groceries" open
  - **When** r1 confirms Leave from the List header
  - **Then** the answer is 200 and reloads r1's page, which lands on `/app` because r1 can no longer read "Groceries"; r1's Share is gone, the Owner's List and its other data are unchanged, and r1's `/app` shows no "Shared with me" entry for "Groceries"

- **S06 [OC02] [runtime] A Recipient Leaves from the "Shared with me" entry while reading another List**
  - **Given** r1 has their own List "Work" open and "Groceries" listed in "Shared with me"
  - **When** r1 chooses Leave on the "Groceries" entry, sees a confirmation, and confirms
  - **Then** choosing Leave does not open "Groceries", the Share is gone, the reloaded page still shows "Work" with no "Groceries" entry, and no error toast appears; cancelling the confirmation leaves the Share and the entry in place

- **S07 [OC03] Leaving a Share that is already gone ends without an error**
  - **Given** r1's Share of "Groceries" was Revoked while r1 still sees its entry
  - **When** r1 Leaves "Groceries", Leaves it a second time, and Leaves a List id that does not exist; and `stranger@example.com`, holding no Share, Leaves "Groceries"
  - **Then** each answers 200 and reloads the caller's page, and "Groceries" and every other Share of it are unchanged

- **S08 [OC03] The Owner cannot Leave their own List**
  - **Given** `test@example.com` owns "Groceries", shared with `r1@example.com`
  - **When** the Owner loads the List page and the List fragment, and sends a Leave request for "Groceries"
  - **Then** neither view offers a Leave control, the Leave request answers 404, and "Groceries" and r1's Share are unchanged

- **S09 [OC04] [runtime] Deleting a shared List warns how many people lose access**
  - **Given** the Owner's Lists "Groceries" (shared with `r1@example.com` and `r2@example.com`), "Chores" (shared with r1 only) and "Notes" (not shared), with the Shares made before the Owner's page loaded
  - **When** the Owner asks to delete each List, from the sidebar and from the List header, then asks to delete a Task; and r1 loads `/app`
  - **Then** the delete confirmation for "Groceries" reads "This list is shared with 2 people; they will lose access", for "Chores" "This list is shared with 1 person; they will lose access", and for "Notes" carries no warning; the Task delete confirmation carries no warning; r1's page carries no warning; confirming the delete of "Groceries" leaves 0 Shares of it, and r1's next `/app` load shows no entry for it
  - ASSUMPTION: the singular "1 person" for N = 1 is the author's; the PRD fixes "This list is shared with N people; they will lose access" – a copy decision from the user would replace both strings here.


## Structural Criteria

- **SC01** Revoke and Leave controls carry their List and Share ids only in `hx-*` or `data-*` attributes, never in an inline event handler, because a Recipient's email and an Owner's List name now render in another User's browser (ADR-002 Consequences, GAP-D03).
- **SC02** The project documents agents load describe Revoke, Leave and the delete warning: `docs/ARCHITECTURE.md` (the Revoke and Leave routes in the share router, the sidebar entry's warning attribute and the delete dialog's use of it, the test inventory) and the `CLAUDE.md` Conventions' "Navigation after a mutation" line, which must name Leave's `HX-Refresh` and its reason.


## Scope & Boundaries

### Work Areas
- `src/app/routes/shares.py` (story S02's router) – Revoke and Leave.
- `src/app/templates/partials/share_recipients.html` – a Revoke control per Recipient row.
- `src/app/templates/partials/shared_lists.html` – a Leave control per entry.
- `src/app/templates/partials/todo_list_content.html` – a Leave control in the Recipient's List header.
- `src/app/templates/partials/todo_list_item.html` – the delete warning on the Owner's sidebar entry.
- `src/app/static/js/app.js` – the warning in the delete confirmation.
- `tests/test_shares.py` – `TestRevoke`, `TestLeave`, `TestDeleteWarning`, `TestEndShareControls`, added beside story S02's classes in the file story S02 creates.
- `docs/ARCHITECTURE.md`, `CLAUDE.md` (Conventions).

### What We're NOT Doing
- Creating Shares, opening the share dialog, listing Recipients, and rendering "Shared with me" – story S02; this story adds controls to its partials and routes.
- A Recipient's open page after a Revoke or a List delete (the next request refused, a page load redirecting to `/app`) – proven by story S01's scenario S05; nothing here changes it.
- A confirmation step for Revoke – the PRD asks for one only on Leave (FR5) and User Flow 4 names none.
  - ASSUMPTION: Revoke acts on one click with no confirmation – a design or copy decision asking for one would add it to TI02.
- Navigating to `/app` after a Leave from a List that was not open – the reload keeps the current view, per FR5's first criterion ("if that List was open"); TI03's ASSUMPTION carries the PRD's conflicting wording.
- Notifying a Recipient of a Revoke, "Revoke all", or removing entries live in other tabs – PRD Out of Scope (notifications, live updates); FR4 Revokes one Recipient at a time.
- Showing a Recipient how many others hold a Share – PRD Out of Scope ("Recipients seeing one another"); the warning is Owner-only (scenario S09).


## Architecture Decision

**Approach**: Two routes in story S02's `src/app/routes/shares.py` – Revoke `DELETE /api/lists/{list_id}/shares/{share_id}` and Leave `POST /api/lists/{list_id}/leave` – with access per ADR-002's table and refusals and exceptions per ADR-003. The delete warning renders into the Owner's sidebar entry (`partials/todo_list_item.html`, `#list-{id}`) as a `data-list-share-warning` attribute that `confirmDeleteList` appends to the dialog message; that entry renders only Lists the caller owns, which is the Owner-only access ADR-002 asks of the Share count, so the warning needs no route.
**Why this over the floor**: The warning takes the floor – it extends the `data-*` attributes the confirmation already reads – so its count is as of that sidebar entry's last render: an Owner who shares and then deletes in the same page view without reloading sees an older count or none, an accepted limit. Revoke and Leave have no floor: FR4 and FR5 require them.


## Constraints & Gotchas

- **Constraint**: A Leave control nested in a "Shared with me" entry inherits the entry's `hx-target="#main-content"` and `hx-push-url` (htmx 2 attribute inheritance), and its click also triggers the entry's own `hx-get` unless the control's `hx-trigger` carries the `consume` modifier (`click consume`). Workaround: keep `consume` on the control's trigger and override the inherited target and push-url on the control itself (its own `hx-target`, `hx-push-url="false"`).


## Implementation Plan

### Implementation Tasks

- **TI01** Revoke ends the Share whose id and List match an owned List (ADR-002), answers 200 with that List's current Recipient list rendered from `partials/share_recipients.html` whether or not the Share still existed, and answers an empty 404 to anyone but the Owner
  - ASSUMPTION: a refused Revoke answers an empty 404, the ADR-003 form for delete routes, rather than the error partial – ADR-003 naming the error partial for this route would change the body, not the status.
  - **Verify**: `tests/test_shares.py#TestRevoke` – Revoking r1 answers 200 whose body has r2's email and not r1's, with r1's Share gone and r2's kept; r1 then gets `/app` without "Groceries", a 302 to `/app` from the List page (`follow_redirects=False`) and a 404 "List not found" fragment; a second Revoke of r1, and a Revoke of r2's "Chores" Share through "Groceries", answer 200 with "Chores"' Share kept; Revokes by r2, by r1 of their own Share and by a stranger answer 404 with both Shares unchanged
  - **SATISFIES**: S01, S02, S03, S04

- **TI02** Each Recipient row of `partials/share_recipients.html` carries a Revoke control that sends TI01's request for that row's Share and replaces the dialog's Recipient list with the answer; every route rendering the partial passes each Recipient's Share id
  - Depends on TI01. Story S02's Recipient list already carries each row's Share id; render the control from it rather than querying in the template.
  - ASSUMPTION: story S02's partial renders one row per Recipient inside a container that TI01's response can replace – a different shape in story S02's code moves the swap target, not this task's outcome.
  - **Verify**: `tests/test_shares.py#TestEndShareControls::test_recipient_rows_offer_revoke` – the Owner's dialog Recipient list (story S02's route) contains `/api/lists/{list_id}/shares/{share_id}` for each of r1's and r2's Shares and no `onclick`; after TI01's Revoke its body no longer contains r1's Share id
  - **SATISFIES**: S01, SC01

- **TI03** Leave deletes the caller's own Share of the List if one exists and answers 200 with `HX-Refresh: true`, also when no Share or no such List exists, and answers an empty 404 to the List's Owner with nothing changed (ADR-003 exceptions)
  - htmx 2.0.4 (`base.html`) handles `HX-Refresh: true` by reloading the page before any swap. If the left List was open, the reload hits its List page, which redirects to `/app` once access is gone (story S01's `app_list_page`); otherwise the caller stays where they were and the entry is gone.
  - ASSUMPTION: Leave answers HX-Refresh: true so only a Recipient who had the left List open ends on /app (FR5 criterion 1; the PRD's criterion 2 and Flow 5 say always /app, and the user left that question unanswered) – the user choosing "always /app" switches it to HX-Redirect: /app.
  - ASSUMPTION: the NFR Security row "0 write endpoints under /api/lists accept a Recipient's request" is read as "cannot change the List or its Tasks", since FR5 requires a Recipient's Leave, which deletes only the caller's own Share – a stricter reading would move Leave off /api/lists.
  - **Verify**: `tests/test_shares.py#TestLeave` – r1's Leave answers 200 with `HX-Refresh` `true` and no `HX-Redirect`, r1's Share is gone, the List's name and Tasks are unchanged, r1's List page of "Groceries" then answers 302 with `location` `/app` (`follow_redirects=False`) and r1's `/app` has no "Groceries" entry; a Leave after a Revoke, a second Leave, a Leave of an unknown id and a stranger's Leave each answer 200 with `HX-Refresh` `true` and the List's other Shares unchanged; the Owner's Leave answers 404 with r1's Share unchanged
  - **SATISFIES**: S05, S07, S08

- **TI04** A Recipient's List header (beside the Owner-email label, only when `can_edit` is false) and each `partials/shared_lists.html` entry carry a Leave control that asks for confirmation with `hx-confirm` and sends TI03's request; the entry's control neither opens the List nor retargets the page (Constraints & Gotchas)
  - Depends on TI03.
  - ASSUMPTION: the browser confirmation of `hx-confirm` with fixed text (no List name or email in it) is the confirmation FR5 asks for, rather than the app's Shoelace delete dialog – a design contract for the Leave confirmation would replace it.
  - **Verify**: `tests/test_shares.py#TestEndShareControls::test_leave_controls` – r1's List page contains `/api/lists/{id}/leave` both inside the `shared-list-{id}` entry and in the List header, each with `hx-confirm`; the entry's control tag carries `consume` in its trigger, `hx-push-url="false"` and an `hx-target`; r1's List fragment contains the header control and no `onclick`; the Owner's List page and fragment contain no `/leave`
  - **SATISFIES**: S05, S06, S08, SC01

- **TI05** The Owner's sidebar entry (`partials/todo_list_item.html`, `#list-{id}`) carries scenario S09's warning sentence for its List's Share count in a `data-list-share-warning` attribute, rendered only when the List has Shares, on every route that renders the entry
  - Count through story S01's `TodoList.shares` relationship in the template, so the entry's render sites (`app.html`, `partials/sidebar_lists.html`, `create_list`, `update_list`) need no route change.
  - **Verify**: `tests/test_shares.py#TestDeleteWarning` – in the Owner's `/app`, the `list-{id}` entry of "Groceries" carries `data-list-share-warning="This list is shared with 2 people; they will lose access"`, that of "Chores" the "1 person" sentence, and that of "Notes" no `data-list-share-warning`; the `PUT /api/lists/{id}` answer for "Groceries" carries the 2-people sentence; r1's `/app` contains no "they will lose access"; `DELETE /api/lists/{id}` of "Groceries" leaves 0 Shares of it and r1's next `/app` has no "Groceries" entry
  - **SATISFIES**: S09

- **TI06** The delete confirmation appends the List's warning from its sidebar entry when opened from the sidebar or the List header, and a Task delete confirmation shows none
  - Depends on TI05. Both openings call `src/app/static/js/app.js#confirmDeleteList` with the List id, so read the attribute from `#list-{id}` and append it to `#delete-confirm-message`; `confirmDeleteTodo` already overwrites the whole message.
  - **Verify**: `cmd: git grep -n -e listShareWarning -e list-share-warning -- src/app/static/js/app.js` – `confirmDeleteList` reads the entry's warning attribute; the dialog text itself is observed in the Final Validation Checklist (scenario S09's `[runtime]` tag)
  - **SATISFIES**: S09

- **TI07** `docs/ARCHITECTURE.md` and the `CLAUDE.md` Conventions describe Revoke, Leave and the delete warning per SC02
  - **Verify**: `cmd: git grep -n --all-match -e "Revoke" -e "/leave" -e "data-list-share-warning" -- docs/ARCHITECTURE.md` – all appear: Revoke and Leave in the share routes' component row, the warning attribute in the templates or client-script row, and Revoke, Leave and the delete warning in the `tests/test_shares.py` row of the test inventory; then `cmd: git grep -n -e "HX-Refresh" -- CLAUDE.md` – the "Navigation after a mutation" convention names Leave's `HX-Refresh` and why only a Recipient who had the left List open ends on `/app`
  - **SATISFIES**: SC02


## Final Validation Checklist

State for every item: the app running via `uv run uvicorn app.main:app --reload`; a second User registered through `/register`, since the seed holds only `demo@example.com`; and a List of `demo@example.com` shared with that User through story S02's share dialog, re-shared before each item that ends the Share.

- As the second User, choosing Leave on the shared List's "Shared with me" entry does not open the List behind the confirmation, and cancelling the confirmation keeps the entry (scenario S06).
- As the second User with the shared List open, confirming Leave lands on `/app`; with a List of their own open (create one first), confirming Leave on the shared entry keeps that List in view, the entry is gone, and no error toast appears (scenarios S05, S06).
- As `demo@example.com` with the share dialog open, Revoke removes the second User's row while the dialog stays open (scenario S01).
- As `demo@example.com` after a page load, the delete dialog for the shared List, opened from the sidebar and from the List header, ends with "This list is shared with 1 person; they will lose access"; for an unshared List ("Personal" from the seed) it shows no warning; and a Task delete opened afterwards shows none (scenario S09).


## Discovered Requirements

- **Title**: Reuse story S01's Recipient fixtures. **Description**: `tests/conftest.py` provides `recipient_user` (`recipient@example.com`, holding a Share of `test_list`, seeded through `db_session`) and `recipient_client` (the shared `client` logged in as that User); tests needing a Recipient use them, and a test that creates its own User avoids `recipient@example.com` while `recipient_user` is active, since `users.email` is unique. Templates show the Owner-email label as `<p class="list-header-owner">Shared by {{ owner_email }}</p>` under the List header when `can_edit` is false. **Rationale**: the fixtures and label markup were built in story S01 after this FIS was written. **Interpretation**: additive test and markup facts; no scenario or Expected Outcome changes. **Traced from**: S01/TI01, S01/TI06. **Date**: 2026-12-03.
- **Title**: Build on story S02's share markup and routes as built. **Description**: `src/app/routes/shares.py` renders `partials/share_recipients.html` through `_render_recipients(request, db, list_obj, error=None)`. That helper passes `recipients` as rows of `(id, email)`, where `id` is the Share id, oldest Share first, together with an optional `error`. The partial includes `partials/error.html` above `<ul id="share-recipient-list">`, whose rows are `<li class="share-recipient" id="share-{id}">`. Every answer swaps into the dialog's `#share-recipients`, inside `#share-list-dialog` in `app.html`. The dialog is opened by a delegated click listener in `app.js` (`openShareListDialog`), not by `initButtonHandlers`. Shared with me entries in `partials/shared_lists.html` are `<div class="list-item shared-list-item" id="shared-list-{id}">`; their own `hx-get` opens the List, so a Leave control inside one must stop propagation. `styles.css` keeps a shared entry's count visible on hover (`.list-item.shared-list-item:hover .list-count`). Revisit that rule once the entry gets Leave as a hover action. Visual validation of S02 left two P3 findings open, both in the files this story edits. First, the share notice renders under the "Shared with" heading rather than beside the email field. Second, the color bars of shared entries sit about 31px left of those of own entries, because own entries keep a drag-handle column. **Rationale**: story S02 built these after this FIS was written. **Interpretation**: additive markup and route facts plus two open cosmetic findings; no scenario or Expected Outcome changes (unattended triage). **Traced from**: S02/TI02, S02/TI04, S02/TI05. **Date**: 2026-12-03.
