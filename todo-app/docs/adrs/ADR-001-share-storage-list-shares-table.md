# ADR-001: Store a Share as a `list_shares` join table

## Status
Accepted (2026-12-02), amended 2026-12-02 after a second opinion

## Context
View-only sharing (`docs/specs/let-people-share-their-lists/prd.md`) needs a persisted grant from one List to one Recipient. PRD Data Requirements: at most one Share per (List, User), the Owner never holds a Share for their own List, each Share records when it was created, deleting a List or either User removes its Shares, and Revoke or Leave hard-deletes it. Proportionality (`docs/PRODUCT.md`): prototype, a handful of Users, one SQLite file, one process. There are no migrations: `create_all` creates missing tables but never alters existing ones, so adding this table needs no reset, but any later change to its columns means deleting `todo.db`.

## Decision
Add an ORM model `ListShare` in `src/app/database.py` with table `list_shares`:

- `id` `String(36)` primary key from `generate_uuid`; `list_id` FK `todo_lists.id`; `user_id` FK `users.id` (the Recipient); `created_at` from `utc_now`.
- `UniqueConstraint("list_id", "user_id")`, which also serves the share dialog's lookup by List (FR4).
- `Index("ix_list_shares_user", "user_id")` for the "Shared with me" sidebar lookup by Recipient (FR2).
- Relationships `TodoList.shares` and `User.received_shares` (the Shares the User holds as Recipient), both `cascade="all, delete-orphan"`, so deleting a List or either User removes its Shares through the ORM, the same way Lists and Tasks cascade today.
- The route that creates a Share enforces "the Owner never shares with themselves" and that the List and User exist. The database cannot check either: a `CHECK` cannot span tables, and SQLite foreign keys are not enabled.
- Queries that list Shares start from `TodoList` (or `User`) with an inner join to `list_shares`, never from `ListShare` alone, so a dangling Share stays invisible instead of failing a page render.
- No role column.

## Consequences
- "Shared with me" and the share dialog each read one indexed lookup. Deleting a List or User cleans up its Shares with no extra code.
- The cascade runs only through `db.delete(obj)`. A bulk `query(...).delete()` skips ORM cascades and leaves orphan Shares (confirmed in a scratch run), so deletes of Lists and Users must keep using `db.delete`, as `routes/todo_lists.py` and `routes/todos.py` do today. The List-first join keeps any orphan out of the UI.
- Foreign keys are not enforced (`PRAGMA foreign_keys` is 0), so a Share with a dangling `list_id` would insert. The share route's existence checks and its own tests carry that rule.
- Introducing the table needs no reset: `init_db()` creates `list_shares` at the next startup and keeps existing Users, Lists and Tasks (confirmed in a scratch run against a file database). The new relationships add no columns to existing tables.
- A second opinion found the table had no index for the Recipient lookup, so the `user_id` index was added. It confirmed in a scratch run that both User-side cascades remove Shares, and that a duplicate pair raises `IntegrityError`.

**Reversal**: one-way door for the columns. Once real Shares exist, a change to this table's columns (for example a role column for the Recipient-editing slice) means deleting `todo.db` and losing data, because there are no migrations. Dropping the feature is cheap: an unused table does no harm.

## Alternatives Considered
1. **Join table plus a `role` column (only `viewer` for now)** – rejected: Recipient editing is explicitly deferred (PRD Out of Scope), so the column would hold one value while every access check had to read it (YAGNI). Adding it later costs one `todo.db` delete.
2. **A list of Recipient user ids in a JSON or text column on `todo_lists`** – rejected: no uniqueness per pair, no `created_at` per Share, no cleanup when a Recipient User is deleted, and "Shared with me" would scan every List.
3. **Composite primary key `(list_id, user_id)` with no surrogate `id`** – rejected: equivalent integrity, but every other table uses a `String(36)` UUID `id` (Conventions, Database).
4. **Enable `PRAGMA foreign_keys=ON` so the database cascades and rejects dangling rows** – rejected: it reverses the recorded "cascades in the ORM, not the database" decision (`docs/decisions-discovered.md`) for every table, which is beyond this slice.
5. **Floor option – do nothing** – rejected: the PRD requires persisted Shares, and no existing table can hold a grant to a non-Owner.

## Implementation Notes
- No `todo.db` reset is needed for this slice; restart the app and `init_db()` adds the table.
- Test the Owner-self-share refusal, the duplicate-Share notice, and that Shares disappear when their List, Owner User, or Recipient User is deleted (the last two through the ORM, as in `tests/test_integration.py::test_delete_user_cascades_to_lists_and_todos`).

## Project Compliance
Follows the Conventions in `CLAUDE.md`: plural snake_case table, `String(36)` UUID key, `utc_now` timestamp, `ix_<table>_<column>` index naming, and ORM cascades as recorded under Still Current in `docs/decisions-discovered.md`. The "Do Not / Never" rule on `todo.db` targets changes to existing tables; adding a table is the case `create_all` handles.

## References
- `docs/specs/let-people-share-their-lists/prd.md` (Data Requirements, FR2, FR4, Out of Scope)
- `docs/PRODUCT.md` (Proportionality)
- [ADR-002](ADR-002-list-access-helpers.md), [ADR-003](ADR-003-refusals-answer-404.md)
