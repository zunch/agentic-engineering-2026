# Product Requirements Document: Share a List (view-only)

> **Source**: inline:sha256:95083c2c0484
> **Shipped**: 2026-12-03T10:01Z
> **Context**: Foundation lab F2; reverses the 2026-11-09 "Lists are private to their owner" decision in `docs/PRODUCT.md`.
> **Related Assets**: `docs/PRODUCT.md` (Proportionality, Non-Goals), `docs/UBIQUITOUS_LANGUAGE.md` (Share, Recipient, Revoke, Leave)


## Executive Summary

- **Problem**: Household members who share chores or shopping copy a List by hand or send screenshots, and those copies go stale as soon as the Owner changes the List.
- **Vision**: A Recipient opens the app and sees the Owner's List as it is at that moment, so nobody needs a copy.
- **Target Users**: Households of two or three registered Users (partners, family) coordinating shopping and chores.
- **Success Metrics**: copied or screenshotted Lists in pilot households drop to 0 two weeks after release; a pilot household still uses ≥ 2 of every 3 shared Lists 7 days after sharing.

### Capabilities at a Glance

- **FR1: Share a List by email** _(Must / P0)_ – the Owner shares a List with a registered User by entering that User's exact email.
- **FR2: Shared with me** _(Must / P0)_ – a Recipient sees the Lists shared with them in their own sidebar section, each with the Owner's email.
- **FR3: View-only access** _(Must / P0)_ – a Recipient can open, read and Search a shared List, and every change they attempt is refused.
- **FR4: Manage Recipients and Revoke** _(Must / P0)_ – the Owner sees who a List is shared with and can Revoke any one Recipient.
- **FR5: Leave a shared List** _(Must / P0)_ – a Recipient removes a shared List from their own sidebar.

### Scope Highlights
- **In scope**: Share by exact email to registered Users, a "Shared with me" sidebar section, view-only reading (Search included), Revoke, Leave.
- **Out of scope**: editing or ticking off Tasks by Recipients, invitations to people without an account, roles, notifications, public links, live updates.
- **MVP boundary**: one Owner can let registered Users view a List, current on each page load, and can take that access away again.

### Key Constraints, Assumptions & Dependencies
- *Constraint:* prototype stage with a handful of Users: one SQLite file, one process, and no external services, so no email can be sent (`docs/PRODUCT.md` § Proportionality).
- *Constraint:* there are no migrations. Adding the Share table needs no reset (`create_all` adds missing tables); a later change to its columns means deleting `todo.db` (ADR-001).
- *Constraint:* email matching stays exact and case-sensitive, as in Log In (RULE-D06, GAP-D07).
- *Open:* how a Share is stored and checked is decided in `decide`, not here. Settled by `docs/adrs/ADR-001-share-storage-list-shares-table.md` and `docs/adrs/ADR-002-list-access-helpers.md`.


## Problem Definition

### Problem Statement
Lists are private to their Owner (RULE-D02). A household that coordinates shopping or chores can share a List only by copying it into another User's account, or by sending a screenshot or a message outside the app. Each copy is stale as soon as the Owner adds or completes a Task, so household members act on outdated Lists: they buy something twice, or miss a chore.

### Target Users
- **Household member**: one of two or three registered Users in the same household. The Owner keeps the shopping or chores List, and the others need to see what is on it now, typically just before they shop or do a chore.

### Desired Outcome
A Recipient opens the app and finds the Owner's List in "Shared with me". It shows the Owner's Tasks, Due Dates, Priorities and Completed states as they were when the page loaded. The Owner still alone maintains the List. Copies, screenshots and messages are no longer needed to keep others informed. Recipients still tell the Owner by other means what has been bought or done, because they cannot change the List in this release.

### Evidence & Context
- The request is "Let people share their lists" (foundation lab F2), with household coordination named as the problem during the interview.
- The request reverses the `docs/PRODUCT.md` Non-Goal "Multi-user sharing of lists" and the 2026-11-09 Decisions Log row. The user reversed them deliberately on 2026-12-02.


## Success Metrics

| Metric | Baseline | Target | How observed |
|--------|----------|--------|--------------|
| Lists that pilot households keep in sync by copying, screenshots or messages | unknown | 0, two weeks after release | Asking each pilot household, which is feasible at a handful of Users |
| Shared Lists a pilot household still uses 7 days after sharing | none (no sharing exists) | ≥ 2 of every 3 Shares | Asking each pilot household; Shares are hard-deleted, so `todo.db` keeps no history |


## Scope

### In Scope
- The Owner shares a List with a registered User by exact email.
- The Recipient's sidebar shows a "Shared with me" section listing each shared List with its Owner's email and Incomplete Count.
- The Recipient opens a shared List read-only: Tasks with their Title, Note, Due Date, Priority, Completed state, Overdue and Due Today markers, in the Owner's Position order. Search works on it too.
- The Owner sees the List's Recipients in a share dialog and can Revoke any of them.
- A Recipient can Leave a shared List.
- The server refuses every change a Recipient attempts.

### Out of Scope
- Recipients adding, editing, completing, deleting or reordering Tasks, or editing the List. This is deferred; household ticking-off is the obvious next slice.
- Invitations to an email with no User account. These need an email service, which the standing technical non-goals rule out.
- Roles beyond Owner and Recipient, and transferring ownership.
- Notifications to the Recipient that a List was shared, Revoked or changed.
- Public or secret links that open a List without logging in.
- Live updates without a page load (polling, server-sent events, WebSockets).
- Recipients seeing one another.
- Case-insensitive email matching. That is a separate, app-wide decision (GAP-D07).

### MVP Boundary
An Owner shares a List by exact email; the Recipient sees it, current on each page load, in "Shared with me" and cannot change it; the Owner can Revoke and the Recipient can Leave.


## Functional Requirements

### User Stories

| ID | Story | Acceptance Criteria | Priority |
|----|-------|---------------------|----------|
| US01 | As an Owner, I want to share my List with my partner by email, so that they see it without me copying it | FR1 | Must / P0 |
| US02 | As a Recipient, I want shared Lists in their own sidebar section, so that I find them without mixing them into my own Lists | FR2 | Must / P0 |
| US03 | As a Recipient, I want to see the List as it is now, so that I don't act on a stale copy | FR3 | Must / P0 |
| US04 | As an Owner, I want to see who can view my List and take access away, so that a mistaken or old Share can be undone | FR4 | Must / P0 |
| US05 | As a Recipient, I want to remove a shared List I no longer need, so that my sidebar holds only what I use | FR5 | Must / P0 |

### Feature Specifications

#### FR1: Share a List by email
**Description**: From a List it owns, the Owner opens a share dialog, enters an email and shares the List with the User registered under that exact email.

**Acceptance Criteria**:
- [ ] While the User is the List's Owner, when they submit the email of another registered User, the system shall create a Share for that User and show their email in the dialog's Recipient list.
- [ ] If the email matches no User exactly (case-sensitive, as in Log In), then the system shall show "No user with that email" and create no Share.
- [ ] If the email is the Owner's own, then the system shall show "You already own this list" and create no Share.
- [ ] If the List is already shared with that User, then the system shall show "Already shared with <email>" and leave the Shares unchanged.
- [ ] If the email field is blank or not a valid email, then the system shall show a validation error and create no Share.
- [ ] If a User who is not the List's Owner (a Recipient included) attempts to share it, then the system shall refuse the request and create no Share.

**Inputs / Outputs**:
- **Inputs**: List id, the Recipient's email.
- **Outputs**: a Share row; an updated Recipient list in the dialog, or an error alert in the form's error target.

**Priority**: Must / P0

#### FR2: Shared with me
**Description**: A Recipient's sidebar shows a "Shared with me" section below their own Lists. Each entry shows the List's name and color, the Owner's email and the List's Incomplete Count.

**Acceptance Criteria**:
- [ ] When a User with at least one Share loads the app, the system shall list each List shared with them in "Shared with me", showing the List name, List Color, the Owner's email and the Incomplete Count.
- [ ] While a User has no Shares, the system shall not show the "Shared with me" section.
- [ ] When a User Reorders their own Lists, the system shall leave the "Shared with me" entries out of the reorder and keep the User's own Positions unchanged.
- [ ] If a Share was Revoked, Left or its List deleted since the last page load, then the system shall omit that List from "Shared with me" on the next load.

**Inputs / Outputs**:
- **Inputs**: the logged-in User.
- **Outputs**: sidebar section HTML.

**Priority**: Must / P0

#### FR3: View-only access
**Description**: A Recipient opens a shared List and reads it, as it stands at that page load, with no controls that change it.

**Acceptance Criteria**:
- [ ] When a Recipient opens a shared List, the system shall show its name, List Description and Tasks (Title, Note, Due Date, Priority, Completed state, Overdue and Due Today markers) in the Owner's Position order, as they stand at that moment.
- [ ] While a Recipient views a shared List, the system shall show no Quick Add, Toggle Completion, edit, delete, Reorder or share controls, and shall label the List with its Owner's email.
- [ ] When a Recipient Searches a shared List, the system shall return the matching Tasks of that List, as Search does for an Owner.
- [ ] If a Recipient sends a request that would change the List or its Tasks (create, update, toggle, delete, reorder, share), then the system shall refuse it and leave the data unchanged.
- [ ] If a Recipient requests a single Task (`GET /api/todos/{id}`), then the system shall answer as for a Task they cannot access; that endpoint stays Owner-only, since no UI calls it (GAP-D10).
- [ ] If a User with no Share and no ownership opens the List's page URL, then the system shall behave as for a missing List (redirect to `/app`), as RULE-D02 does today.

**Inputs / Outputs**:
- **Inputs**: List id, an optional Search query.
- **Outputs**: a read-only List page or fragment; a refusal for a change attempt.

**Priority**: Must / P0

#### FR4: Manage Recipients and Revoke
**Description**: The Owner's share dialog lists the List's Recipients by email, each with a Revoke action.

**Acceptance Criteria**:
- [ ] When the Owner opens the share dialog, the system shall list every Recipient of the List by email.
- [ ] When the Owner Revokes a Recipient, the system shall delete that Share and remove the email from the dialog's list.
- [ ] When a Revoked Recipient next loads a page, the system shall no longer show the List in their sidebar and shall treat its URL as a missing List.
- [ ] If a User who is not the List's Owner attempts to Revoke, then the system shall refuse the request and leave the Shares unchanged.
- [ ] If the Share was already removed (Left, or Revoked from another tab), then the system shall refresh the dialog's list without an error toast.

**Inputs / Outputs**:
- **Inputs**: List id, the Recipient to Revoke.
- **Outputs**: the deleted Share; the updated Recipient list.

**Priority**: Must / P0

#### FR5: Leave a shared List
**Description**: A Recipient ends their own Share from the shared List's sidebar entry or its header.

**Acceptance Criteria**:
- [ ] When a Recipient confirms Leave on a shared List, the system shall delete their Share, remove the List from "Shared with me", and, if that List was open, navigate to `/app`.
- [ ] If the Share no longer exists (Revoked meanwhile), then the system shall remove the entry and navigate to `/app` without an error toast.
- [ ] If the Owner attempts to Leave their own List, then the system shall offer no Leave action and refuse the request.

**Inputs / Outputs**:
- **Inputs**: List id, the logged-in Recipient.
- **Outputs**: the deleted Share; updated sidebar; `HX-Redirect` to `/app` when the List was open.

**Priority**: Must / P0

### User Flows
1. **Share**: the Owner opens a List, then Share in the list header, enters their partner's email and submits. The partner's email appears in the Recipient list.
2. **View**: the partner loads the app, sees the List under "Shared with me" with the Owner's email, opens it and reads the current Tasks. Reloading shows the Owner's latest changes.
3. **Mistaken email**: the Owner enters an email with a typo, sees "No user with that email", corrects it and submits again.
4. **Revoke**: the Owner opens the share dialog and Revokes a Recipient. On the Recipient's next page load, the List is gone.
5. **Leave**: a Recipient chooses Leave on a shared List and confirms. The List disappears and the app shows their own Lists.

### Data Requirements
- A Share links one List to one Recipient User. There is at most one Share per (List, User) pair, the Owner never has a Share for their own List, and each Share records when it was created.
- Deleting a List, or a User on either side, removes its Shares.
- How Shares are stored and how access checks use them is open for `decide`. Adding the table needs no `todo.db` reset. Settled by `docs/adrs/ADR-001-share-storage-list-shares-table.md` and `docs/adrs/ADR-002-list-access-helpers.md`.


## Non-Functional Requirements

| Category | Requirement | Threshold / Target |
|----------|-------------|--------------------|
| Security | A Recipient cannot change a shared List or its Tasks through any endpoint | 0 of the write endpoints under `/api/lists` and `/api/todos` accept a Recipient's request; each has a test |
| Security | A User without a Share or ownership learns nothing about a List | Same response as a missing List, for every read endpoint |
| Performance | Loading the app with shared Lists stays fast on the prototype | Page load ≤ 300 ms locally with 10 own and 10 shared Lists |
| Usability | Sharing is quick from the List | ≤ 3 interactions from the list header to a created Share |


## Edge Cases

| Scenario | Expected Behavior | Recovery Path |
|----------|-------------------|---------------|
| The Owner deletes a shared List | The delete confirmation states "This list is shared with N people; they will lose access"; on confirm every Share is removed and the Recipient's next page load no longer shows it | The Owner cancels in the confirmation |
| The Recipient has the List open when it is Revoked or deleted | The open page stays as it was until the Recipient's next request. That request is refused like a missing List, and a page load redirects to `/app` | The Recipient reloads |
| The Recipient's Session expires on a shared List | The same as today (RULE-D01): a redirect to Log In, then to `/app` | The Recipient Logs In again |
| A Recipient owns a List with the same name as a shared one | Both appear, in separate sections, and the shared one shows the Owner's email | None needed |
| The Owner's email changes | Not possible: no route changes emails (GAP-D14) | — |


## Constraints & Assumptions

### Constraints
- Prototype stage with a handful of Users; one SQLite file and one process; no external services (`docs/PRODUCT.md` § Proportionality).
- There are no migrations: adding the Share table needs no reset, but a later change to its columns means deleting `todo.db` (ADR-001).
- Every endpoint returns HTML fragments; validation errors use the error partial with status 200 (RULE-D20).
- Email matching is exact and case-sensitive, consistent with Log In (RULE-D06).

### Assumptions
- Household members each have their own registered User. Nobody shares a login.
- A view that is current on each page load is fresh enough: Recipients load or switch Lists right before they use them.
- Recipients tell the Owner by other means what they have done, until an editing slice exists.

### Dependencies

| Dependency | Why It Matters |
|------------|----------------|
| `andthen:decide` on the access model | How a Share is stored and checked shapes every List and Task route. Settled by `docs/adrs/ADR-001-share-storage-list-shares-table.md`, `docs/adrs/ADR-002-list-access-helpers.md` and `docs/adrs/ADR-003-refusals-answer-404.md` |
| `docs/PRODUCT.md` reflects the reversal (Non-Goal removed; Vision, Value Proposition, Principle, persona, Roadmap and Decisions Log updated 2026-12-02) | `plan` and `decide` read it and would otherwise flag a contradiction |


## Open Questions

- How is a Share stored and enforced: a join table checked in each route, or a shared access helper that every route uses? (for `decide`) Settled by `docs/adrs/ADR-001-share-storage-list-shares-table.md` and `docs/adrs/ADR-002-list-access-helpers.md`.
- What status does a refused Recipient change get: the 404 used for foreign Lists, or the 403 used for foreign Tasks (GAP-D08)? (for `decide` or `plan`) Settled by `docs/adrs/ADR-003-refusals-answer-404.md`.


## Decisions Log

| Decision | Rationale | Alternatives Considered |
|----------|-----------|-------------------------|
| Reverse the "no sharing" Non-Goal (2026-12-02) | Household coordination needs others to see one current List | Keep sharing out of the product |
| View-only for the first slice | The smallest slice that ends stale copies; no write paths for non-owners | Toggle Completion only; full Task editing |
| Smallest MVP, no phased roadmap in this PRD | Later slices are listed as Out of Scope | Name every phase (invitations, roles, notifications) |
| Share with registered Users by exact email | No email service is allowed; this is consistent with Log In | Public link; both |
| Explicit "No user with that email" | Known Users, prototype; Register already reveals registered emails | A neutral message that hides registration |
| Sharing twice is a no-op with a notice; sharing with yourself is an error | Clear feedback, no duplicate Shares | An error; a silent no-op |
| The Owner Revokes and the Recipient Leaves | Mistakes can be undone by either side | Owner only; no revoke |
| "Shared with me" sidebar section | Keeps the Recipient's own order and Reorder untouched | Mixing shared Lists into own Lists |
| Current on each load, no live push | Proportionality: no extra machinery | Polling or server-sent events |
| Owner and Recipient see each other; Recipients don't see one another | Enough to manage and to know whose List it is | Every Recipient sees all Recipients |
| Terms Recipient, Share, Revoke, Leave | Recorded in `docs/UBIQUITOUS_LANGUAGE.md` | viewer, collaborator, unshare |
| No design step before planning | Reuses the Shoelace dialog and sidebar patterns | Run ui-ux-design first |
| Share-survival metric observed by asking households; Shares hard-deleted | No history state for a handful of users | Keep ended Shares with `ended_at`; drop the metric |
| Delete confirmation warns when a List is shared | Prevents silent loss of Recipients' access | Unchanged confirmation |
