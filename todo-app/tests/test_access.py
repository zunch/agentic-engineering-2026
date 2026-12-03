"""Tests for Shares, the List access helpers, and view-only reading."""

import re
from datetime import datetime, timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from app.core.access import get_owned_list, get_shared_lists, get_viewable_list
from app.core.deps import create_session
from app.database import ListShare, Todo, TodoList, User
from app.utils import format_date

CHANGE_CONTROLS = [
    b"quick-add-form",
    b"/toggle",
    b"edit-todo-btn",
    b"delete-todo-btn",
    b"todo-drag-handle",
    b"edit-list-header-btn",
    b"delete-list-header-btn",
    b"openEdit",
    b"confirmDelete",
]
TASK_CONTROLS = [b"/toggle", b"edit-todo-btn", b"delete-todo-btn", b"todo-drag-handle"]
LIST_CONTROLS = [b"quick-add-form", b"edit-list-header-btn", b"delete-list-header-btn"]


@pytest.fixture
def groceries(db_session, test_list):
    """Turn test_list into the shared List "Groceries" with Milk, Bread and Eggs."""
    test_list.name = "Groceries"
    test_list.description = "Weekly shop"
    test_list.color = "#10b981"
    today = datetime.combine(datetime.now().date(), datetime.min.time())
    milk = Todo(
        list_id=test_list.id,
        title="Milk",
        note="2 litres",
        priority="high",
        due_date=today - timedelta(days=1),
        position=0,
    )
    bread = Todo(
        list_id=test_list.id, title="Bread", priority="low", due_date=today, position=1
    )
    eggs = Todo(list_id=test_list.id, title="Eggs", priority="low", is_completed=True, position=2)
    db_session.add_all([milk, bread, eggs])
    db_session.commit()
    return {"list": test_list, "milk": milk, "bread": bread, "eggs": eggs}


def _log_in(client, user: User) -> None:
    """Switch the client's session to the given User."""
    client.cookies.set("session_id", create_session(user.id))


def _task_classes(content: bytes, todo_id: str) -> list[str]:
    """Return the CSS classes of the rendered Task with the given id."""
    match = re.search(rb'class="([^"]*)"\s+id="todo-' + todo_id.encode() + rb'"', content)
    assert match, f"Task {todo_id} not rendered"
    return match.group(1).decode().split()


def _snapshot(db_session, list_id: str) -> tuple:
    """Capture the List and its Tasks as stored, to prove a refused request changed nothing."""
    db_session.expire_all()
    list_obj = db_session.query(TodoList).filter(TodoList.id == list_id).first()
    todos = db_session.query(Todo).filter(Todo.list_id == list_id).order_by(Todo.id).all()
    return (
        (list_obj.name, list_obj.description, list_obj.color, list_obj.position),
        [(t.id, t.title, t.is_completed, t.position) for t in todos],
    )


class TestShareStorage:
    """Tests for the list_shares table and its cascades."""

    def test_duplicate_share_rejected(self, db_session, test_list, recipient_user):
        """A second Share for the same List and User is rejected by the database."""
        db_session.add(ListShare(list_id=test_list.id, user_id=recipient_user.id))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    def test_share_records_created_at(self, db_session, test_list, recipient_user):
        """A new Share records its creation time."""
        share = db_session.query(ListShare).filter(ListShare.list_id == test_list.id).one()
        assert share.created_at is not None

    def test_delete_list_route_removes_shares(
        self, authenticated_client, db_session, test_list, recipient_user
    ):
        """Deleting the List through its route removes its Shares."""
        list_id = test_list.id
        response = authenticated_client.delete(f"/api/lists/{list_id}")
        assert response.status_code == 200
        assert db_session.query(ListShare).filter(ListShare.list_id == list_id).count() == 0

    def test_delete_owner_removes_shares(self, db_session, test_user, test_list, recipient_user):
        """Deleting the Owner User removes the Shares of their Lists."""
        list_id = test_list.id
        db_session.delete(test_user)
        db_session.commit()
        assert db_session.query(ListShare).filter(ListShare.list_id == list_id).count() == 0

    def test_delete_recipient_removes_shares(self, db_session, test_list, recipient_user):
        """Deleting the Recipient User removes the Shares they hold."""
        list_id = test_list.id
        db_session.delete(recipient_user)
        db_session.commit()
        assert db_session.query(ListShare).filter(ListShare.list_id == list_id).count() == 0
        assert db_session.query(TodoList).filter(TodoList.id == list_id).count() == 1


class TestAccessHelpers:
    """Tests for get_viewable_list and get_owned_list."""

    def test_owner_gets_list_from_both(self, db_session, test_user, test_list):
        """The Owner gets the List from both helpers."""
        assert get_viewable_list(db_session, test_list.id, test_user.id) is test_list
        assert get_owned_list(db_session, test_list.id, test_user.id) is test_list

    def test_recipient_views_but_does_not_own(self, db_session, test_list, recipient_user):
        """A Recipient gets the List from get_viewable_list only."""
        assert get_viewable_list(db_session, test_list.id, recipient_user.id) is test_list
        assert get_owned_list(db_session, test_list.id, recipient_user.id) is None

    def test_stranger_and_unknown_id_get_none(self, db_session, test_user, test_list):
        """A stranger and an unknown id get None from both helpers."""
        stranger = User(email="stranger@example.com", password="strangerpass")
        db_session.add(stranger)
        db_session.commit()
        assert get_viewable_list(db_session, test_list.id, stranger.id) is None
        assert get_owned_list(db_session, test_list.id, stranger.id) is None
        assert get_viewable_list(db_session, "no-such-list", test_user.id) is None
        assert get_owned_list(db_session, "no-such-list", test_user.id) is None

    def test_share_grants_only_its_own_list(
        self, db_session, test_user, test_list, recipient_user
    ):
        """A Recipient of one List gets None for the Owner's other List."""
        other = TodoList(user_id=test_user.id, name="Other", color="#3b82f6", position=1)
        db_session.add(other)
        db_session.commit()
        assert get_viewable_list(db_session, other.id, recipient_user.id) is None


class TestSharedLists:
    """Tests for get_shared_lists, which feeds Shared with me."""

    def test_recipient_gets_shared_lists_oldest_share_first(
        self, db_session, test_user, test_list, recipient_user
    ):
        """A Recipient gets only the Lists shared with them, oldest Share first."""
        other = User(email="other@example.com", password="otherpass")
        db_session.add(other)
        db_session.commit()
        newer = TodoList(user_id=test_user.id, name="Newer", position=1)
        own = TodoList(user_id=recipient_user.id, name="Own", position=0)
        not_mine = TodoList(user_id=test_user.id, name="Not mine", position=2)
        db_session.add_all([newer, own, not_mine])
        db_session.commit()
        first_share = (
            db_session.query(ListShare).filter(ListShare.list_id == test_list.id).one()
        )
        first_share.created_at = datetime(2026, 1, 1)
        jan = [datetime(2026, 1, day) for day in (2, 3)]
        db_session.add_all(
            [
                ListShare(list_id=newer.id, user_id=recipient_user.id, created_at=jan[1]),
                ListShare(list_id=not_mine.id, user_id=other.id, created_at=jan[0]),
                # SQLite does not enforce the foreign key, so a Share can outlive its List row.
                ListShare(list_id="gone-list", user_id=recipient_user.id, created_at=jan[0]),
            ]
        )
        db_session.commit()

        shared = get_shared_lists(db_session, recipient_user.id)

        assert [list_obj.name for list_obj in shared] == ["Test List", "Newer"]

    def test_user_with_no_shares_gets_empty_list(self, db_session, test_user, test_list):
        """A User with no Shares gets an empty list, even for their own Lists."""
        assert get_shared_lists(db_session, test_user.id) == []


class TestRecipientReading:
    """Tests for a Recipient reading a shared List without change controls."""

    @pytest.mark.parametrize("url", ["/app/lists/{id}", "/api/lists/{id}"])
    def test_recipient_reads_list_without_controls(
        self, recipient_client, groceries, test_user, url
    ):
        """The List page and fragment show the List as stored, labelled, without controls."""
        response = recipient_client.get(url.format(id=groceries["list"].id))
        assert response.status_code == 200
        content = response.content
        assert b"Groceries" in content
        assert b"Weekly shop" in content
        assert b"2 litres" in content
        assert "priority-high" in _task_classes(content, groceries["milk"].id)
        assert format_date(groceries["milk"].due_date).encode() in content
        positions = [
            content.index(f'id="todo-{groceries[k].id}"'.encode())
            for k in ("milk", "bread", "eggs")
        ]
        assert positions == sorted(positions)
        assert "overdue" in _task_classes(content, groceries["milk"].id)
        assert "due-today" in _task_classes(content, groceries["bread"].id)
        assert "completed" in _task_classes(content, groceries["eggs"].id)
        assert f"Shared by {test_user.email}".encode() in content
        for control in CHANGE_CONTROLS:
            assert control not in content, control

    def test_recipient_search_matches_owner_search(
        self, client, db_session, test_user, recipient_user, groceries
    ):
        """A Recipient's Search returns the Tasks an Owner's Search returns, without controls."""
        oat_milk = Todo(list_id=groceries["list"].id, title="Oat milk", position=3)
        db_session.add(oat_milk)
        db_session.commit()
        url = f"/api/todos/search?list_id={groceries['list'].id}&q=milk"

        _log_in(client, test_user)
        owner_ids = re.findall(rb'id="todo-([^"]+)"', client.get(url).content)
        _log_in(client, recipient_user)
        response = client.get(url)

        assert response.status_code == 200
        assert b"Milk" in response.content
        assert b"Oat milk" in response.content
        assert b"Bread" not in response.content
        assert re.findall(rb'id="todo-([^"]+)"', response.content) == owner_ids
        assert sorted(owner_ids) == sorted([groceries["milk"].id.encode(), oat_milk.id.encode()])
        for control in CHANGE_CONTROLS:
            assert control not in response.content, control


class TestRecipientRefused:
    """Tests that every change a Recipient sends is refused and changes nothing."""

    @pytest.mark.parametrize(
        "method, url, data, alert",
        [
            ("put", "/api/lists/{list}", {"name": "Hacked", "color": "#000000"}, b"List not found"),
            ("delete", "/api/lists/{list}", None, None),
            ("post", "/api/todos", {"list_id": "{list}", "title": "Hacked"}, b"List not found"),
            ("put", "/api/todos/{milk}", {"title": "Hacked"}, b"Task not found"),
            ("patch", "/api/todos/{milk}/toggle", None, b"Task not found"),
            ("delete", "/api/todos/{milk}", None, None),
            ("post", "/api/todos/{milk}/reorder", {"position": "2"}, None),
            ("get", "/api/todos/{milk}", None, b"Task not found"),
        ],
    )
    def test_recipient_change_refused(
        self, recipient_client, db_session, groceries, method, url, data, alert
    ):
        """Each change request answers 404 and leaves the List and its Tasks unchanged."""
        ids = {"list": groceries["list"].id, "milk": groceries["milk"].id}
        before = _snapshot(db_session, ids["list"])
        kwargs = {}
        if data is not None:
            kwargs["data"] = {k: v.format(**ids) for k, v in data.items()}

        response = getattr(recipient_client, method)(url.format(**ids), **kwargs)

        assert response.status_code == 404
        if alert is None:
            assert response.content == b""
        else:
            assert alert in response.content
            assert b"Milk" not in response.content
        assert _snapshot(db_session, ids["list"]) == before

    def test_recipient_reorder_skips_shared_list(
        self, recipient_client, db_session, recipient_user, groceries
    ):
        """Reordering the Recipient's own Lists skips the shared List's id."""
        list_a = TodoList(user_id=recipient_user.id, name="A", position=0)
        list_b = TodoList(user_id=recipient_user.id, name="B", position=1)
        db_session.add_all([list_a, list_b])
        db_session.commit()

        response = recipient_client.post(
            "/api/lists/reorder",
            data={"list_id": [list_b.id, groceries["list"].id, list_a.id]},
        )

        assert response.status_code == 200
        db_session.expire_all()
        assert (list_b.position, list_a.position) == (0, 2)
        assert groceries["list"].position == 0


class TestNoAccess:
    """Tests that a User without ownership or a Share learns nothing."""

    @pytest.fixture(params=["stranger", "revoked", "other-list-recipient"])
    def outsider(self, request, client, db_session, test_user, test_list):
        """Log in a stranger, a former Recipient, or a Recipient of another List only."""
        user = User(email=f"{request.param}@example.com", password="outsiderpass")
        db_session.add(user)
        db_session.commit()
        if request.param == "other-list-recipient":
            other = TodoList(user_id=test_user.id, name="Other", color="#3b82f6", position=1)
            db_session.add(other)
            db_session.commit()
            db_session.add(ListShare(list_id=other.id, user_id=user.id))
            db_session.commit()
        if request.param == "revoked":
            share = ListShare(list_id=test_list.id, user_id=user.id)
            db_session.add(share)
            db_session.commit()
            db_session.delete(share)
            db_session.commit()
        _log_in(client, user)
        return client

    @pytest.mark.parametrize(
        "method, url, data",
        [
            ("get", "/api/lists/{list}", None),
            ("get", "/api/todos/search?list_id={list}&q=", None),
            ("get", "/api/todos/{todo}", None),
            ("put", "/api/todos/{todo}", {"title": "Hacked!"}),
        ],
    )
    def test_answer_matches_missing_id(
        self, outsider, db_session, test_todo, method, url, data
    ):
        """Each request answers exactly as for a nonexistent id, and changes nothing."""
        real = {"list": test_todo.list_id, "todo": test_todo.id}
        missing = {"list": "no-such-list", "todo": "no-such-todo"}
        kwargs = {} if data is None else {"data": data}

        response = getattr(outsider, method)(url.format(**real), **kwargs)
        missing_response = getattr(outsider, method)(url.format(**missing), **kwargs)

        assert response.status_code == missing_response.status_code == 404
        assert response.content == missing_response.content
        assert b"Test Todo" not in response.content
        db_session.expire_all()
        assert db_session.query(Todo).filter(Todo.id == test_todo.id).one().title == "Test Todo"

    def test_list_page_redirects_to_app(self, outsider, test_list):
        """The List page redirects to /app."""
        response = outsider.get(f"/app/lists/{test_list.id}", follow_redirects=False)
        assert response.status_code == 302
        assert response.headers["location"] == "/app"


class TestOwnerViews:
    """Tests that the Owner keeps every change control on every render site."""

    def _assert_task_controls(self, content: bytes) -> None:
        """Assert the rendered Task carries every Task change control."""
        for control in TASK_CONTROLS:
            assert control in content, control

    @pytest.mark.parametrize("url", ["/app/lists/{id}", "/api/lists/{id}"])
    def test_list_views_keep_controls(self, authenticated_client, test_user, test_todo, url):
        """The List page and fragment show the Task and List controls and no Owner label."""
        response = authenticated_client.get(url.format(id=test_todo.list_id))
        assert response.status_code == 200
        self._assert_task_controls(response.content)
        for control in LIST_CONTROLS:
            assert control in response.content, control
        assert b"Shared by" not in response.content

    def test_list_fragment_omits_owner_email(self, authenticated_client, test_user, test_list):
        """The List fragment does not show the Owner's own email."""
        response = authenticated_client.get(f"/api/lists/{test_list.id}")
        assert test_user.email.encode() not in response.content

    def test_task_responses_keep_controls(self, authenticated_client, test_todo):
        """Search, Quick Add, update, Toggle Completion and get each render Task controls."""
        list_id, todo_id = test_todo.list_id, test_todo.id
        responses = [
            authenticated_client.get(f"/api/todos/search?list_id={list_id}&q=test"),
            authenticated_client.post("/api/todos", data={"list_id": list_id, "title": "Butter"}),
            authenticated_client.put(f"/api/todos/{todo_id}", data={"title": "Test Todo"}),
            authenticated_client.patch(f"/api/todos/{todo_id}/toggle"),
            authenticated_client.get(f"/api/todos/{todo_id}"),
        ]
        for response in responses:
            assert response.status_code == 200
            self._assert_task_controls(response.content)
