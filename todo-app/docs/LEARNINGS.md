# Project Learnings

<!-- Traps only, one bullet each: `- **<title>** – <trap + fix>`. Admit a trap only if the code
     and git history don't carry it, it outlives the current initiative, and a frontier model
     doesn't know it or it was made here more than once anyway; an initiative-only trap goes in
     that initiative's PRD, plan, or FIS. Where a lint rule, type, or test could catch the trap,
     the fix names that check, because a red check is enforced and a bullet is not. Before
     appending, check for a reworded duplicate. Delete an entry once a check encodes it. -->

## Access Control

- **A negative access test needs an outsider who holds a Share of another List** – an outsider with no Share at all cannot catch a query that drops its List filter. That happened twice in the share-lists plan: `get_viewable_list` and `leave_list` both passed the full suite with the filter removed. For each new access path, add a case for a User who holds a Share of a different List, as `TestNoAccess`'s `other-list-recipient` outsider and `TestLeave::test_leave_ends_only_that_lists_share` do.

## Database

- **SQLite foreign keys are off, so `ondelete="CASCADE"` does nothing** – `PRAGMA foreign_keys` is never enabled. Deleting a List or User removes its Shares only through the ORM `cascade="all, delete-orphan"` relationships in `database.py`. A bulk `query(...).delete()` skips them and leaves orphan `list_shares` rows. Delete through `db.delete(obj)`, or delete the children explicitly (`TestShareStorage` covers only the ORM path).

## Process & Tooling

- **Git Bash rewrites `/path`-like arguments** – MSYS path conversion turns an argument such as `/leave` into a Windows path, so `git grep -e "/leave"` finds nothing and exits 1. Run such a check in PowerShell, or prefix it with `MSYS_NO_PATHCONV=1` in Git Bash.
