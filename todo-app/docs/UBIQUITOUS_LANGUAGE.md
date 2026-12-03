# Ubiquitous Language

> Domain glossary for ToDo App. Use these exact terms in code, documentation, and discussion; avoid the listed synonyms.
>
> **Glossary and nothing else.** A term earns a row when getting its name wrong causes a defect – ambiguity, schema drift, misrouting. A row is one sentence under 200 characters: what the term is and where it lives. Mechanism, rationale, status, and open questions stay in the document that owns them – point, don't restate. A row that needs more is a spec in a cell.

Scope: whole project. No Domain Map exists, so clusters group by domain theme and the Bounded Context column is empty.
Canonical choices confirmed by the domain expert on 2026-12-02: Task (not todo/item), User with Owner as its role (not account), Log In / Register (not sign in / sign up), List (not todo list), Recipient (not viewer/collaborator), Share / Revoke / Leave.
Code names that differ from the canonical term are kept as they are; the glossary records them, it does not rename code.

## Identity and Access

| Term | Definition | Avoid (synonyms) | Bounded Context |
|------|-----------|-------------------|-----------------|
| **User** | A person who logs in with an email and password and owns Lists. Code: `User` (`users` table) in `src/app/database.py`. | account, member |  |
| **Owner** | The User a List belongs to; only the Owner can change the List and its Tasks, and only the Owner can Share it. Code: `TodoList.user_id`. | creator, member |  |
| **Register** | Create a User from email, password and password confirmation, then Log In at once. Code: `POST /auth/register`. | sign up, create account |  |
| **Log In** | Start a Session by email and password. Code: `POST /auth/login`. | sign in, login (as a verb) |  |
| **Log Out** | End the current Session. Code: `POST /auth/logout`. | sign out |  |
| **Session** | A logged-in User's server-side record, keyed by the `session_id` cookie, lasting 1 hour from Log In. Code: `sessions` dict in `src/app/core/deps.py`. | login, token |  |
| **Demo User** | The User `demo@example.com` seeded at startup with two Lists. Code: `seed_demo_data` in `src/app/main.py`. | demo account |  |

## Lists

| Term | Definition | Avoid (synonyms) | Bounded Context |
|------|-----------|-------------------|-----------------|
| **List** | A named, ordered container of Tasks belonging to one Owner. Code: `TodoList` (`todo_lists` table). | todo list (in prose), project, folder |  |
| **List Description** | Optional text on a List saying what it is for. Code: `TodoList.description`. | note |  |
| **List Color** | A hex color that marks a List in the sidebar and its header. Code: `TodoList.color`. | label, tag |  |
| **Active List** | The List open in the main area, whose Tasks are shown. Code: `active_list`, `current_list` in templates. | current list, selected list |  |
| **Incomplete Count** | The number of a List's Incomplete Tasks, shown as the List's sidebar badge. Code: `_get_list_todo_count`, `#list-{id}-count`. | todo count, count |  |
| **List Privacy** | The rule that only a List's Owner and its Recipients can see it, and only the Owner can change it. See `docs/specs/let-people-share-their-lists/prd.md`. | visibility |  |
| **Share** | A grant letting one Recipient view one List; also the Owner's act of creating it by the Recipient's email. See `docs/specs/let-people-share-their-lists/prd.md`. | invite, permission, access |  |
| **Recipient** | A User a List is Shared with; views the List and its Tasks, changes nothing. | viewer, collaborator, member, guest |  |
| **Revoke** | The Owner ends one Recipient's Share. | unshare, remove access |  |
| **Leave** | A Recipient ends their own Share of a List. | unsubscribe, hide |  |

## Tasks

| Term | Definition | Avoid (synonyms) | Bounded Context |
|------|-----------|-------------------|-----------------|
| **Task** | One thing to do, belonging to exactly one List. Code: `Todo` (`todos` table), routes under `/api/todos`. | todo, item, todo item |  |
| **Title** | The required text naming a Task, at most 200 characters. Code: `Todo.title`. | name |  |
| **Note** | Optional free text on a Task. Code: `Todo.note`. | notes, description |  |
| **Due Date** | The calendar day a Task is due, without a time of day. Code: `Todo.due_date`. | deadline, due |  |
| **Priority** | A Task's importance: Low, Medium or High. Code: `Todo.priority`. | importance, severity |  |
| **Quick Add** | Create a Task from its Title alone, with Priority Low, at the end of the Active List. Code: `POST /api/todos`, `.quick-add-form`. | add todo |  |
| **Completed** | The state of a Task marked done; it records Completed At. Code: `Todo.is_completed`. | done, finished, closed |  |
| **Incomplete** | The state of a Task not yet Completed. Code: `is_completed == False`. | open, pending, active |  |
| **Completed At** | The time a Task became Completed; cleared when it becomes Incomplete again. Code: `Todo.completed_at`. | done date |  |
| **Toggle Completion** | Switch a Task between Completed and Incomplete with its checkbox. Code: `PATCH /api/todos/{id}/toggle`. | check off, finish |  |
| **Overdue** | An Incomplete Task whose Due Date is before today's date on the server. Code: `is_overdue` in `src/app/utils.py`. | late, past due |  |
| **Due Today** | A Task whose Due Date is today's date on the server, Completed or not. Code: `is_due_today` in `src/app/utils.py`. | today |  |
| **Search** | Narrow the Active List's Tasks to those whose Title contains the query, ignoring case. Code: `GET /api/todos/search`. | filter, find |  |

## Ordering

| Term | Definition | Avoid (synonyms) | Bounded Context |
|------|-----------|-------------------|-----------------|
| **Position** | The user-defined place of a List among its Owner's Lists, or of a Task within its List. Code: `position` columns on `todo_lists` and `todos`. | order, index, rank |  |
| **Reorder** | Change Positions by dragging a List or Task to a new place. Code: `POST /api/lists/reorder`, `POST /api/todos/{id}/reorder`. | sort, move up/down |  |

## Overloaded Terms

| Term | Context A | Meaning A | Context B | Meaning B | Resolution |
|------|-----------|-----------|-----------|-----------|------------|
| **Item** | Tasks | a Task (delete dialog "delete this item?", README "Todo items"). | Lists | a List's entry in the sidebar (`todo_list_item.html`, `.list-item`). | Say Task or sidebar entry; never "item" alone. |
| **Active** | Lists | the Active List, the one open in the main area. | Tasks | colloquially an Incomplete Task. | Active means Active List only; a Task not done is Incomplete. |
| **Todo** | Tasks | the code name of a Task (`Todo`, `/api/todos`). | Product name | also the product name "Todo App". | In domain prose and UI copy say Task; "Todo App" stays the product name; code keeps `Todo`. |
| **Description** | Lists | the List Description. | Tasks | used loosely for a Task's Note. | Description belongs to a List; a Task has a Note. |
| **Session** | Identity and Access | a logged-in User's Session. | Outside the domain | the SQLAlchemy database session (`db: Session` in every route). | Session in domain language means the login Session; call the other the database session. |
| **Position** | Ordering | a stored Position value. | Outside the domain | the drag widget's DOM index (`evt.newIndex`) that the client sends as a Position (GAP-D02). | Position means the stored value; the drag index is not a Position. |
