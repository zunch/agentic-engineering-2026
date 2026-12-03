"""Tests for sharing a List by email, the share dialog, Shared with me, Revoke and Leave."""

import re
import time
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from app.core.deps import create_session
from app.database import ListShare, Todo, TodoList, User

LIST_NOT_FOUND = b"List not found"


def _user(db_session, email: str) -> User:
    """Create a registered User."""
    user = User(email=email, password="password123")
    db_session.add(user)
    db_session.commit()
    return user


def _list(db_session, owner: User, name: str, position: int = 0, color: str = "#3b82f6"):
    """Create a List owned by the given User."""
    list_obj = TodoList(user_id=owner.id, name=name, color=color, position=position)
    db_session.add(list_obj)
    db_session.commit()
    return list_obj


def _share(db_session, list_obj: TodoList, recipient: User, created_at: datetime | None = None):
    """Share the List with the Recipient, optionally at a given time."""
    share = ListShare(list_id=list_obj.id, user_id=recipient.id)
    if created_at:
        share.created_at = created_at
    db_session.add(share)
    db_session.commit()
    return share


def _log_in(client, user: User) -> None:
    """Switch the client's session to the given User."""
    client.cookies.set("session_id", create_session(user.id))


def _share_count(db_session, list_id: str) -> int:
    """Count the Shares of a List as stored."""
    db_session.expire_all()
    return db_session.query(ListShare).filter(ListShare.list_id == list_id).count()


def _tag(content: bytes, marker: bytes) -> bytes:
    """Return the opening tag that contains the given marker."""
    match = re.search(rb"<[^<>]*" + re.escape(marker) + rb"[^<>]*>", content)
    assert match, f"{marker!r} not rendered"
    return match.group(0)


def _section(content: bytes) -> bytes:
    """Return the Shared with me section of a page."""
    start = content.index(b'id="shared-lists"')
    return content[start : content.index(b"</section>", start)]


@pytest.fixture
def owner(db_session):
    """The Owner of Groceries."""
    return _user(db_session, "owner@example.com")


@pytest.fixture
def partner(db_session):
    """A registered household member."""
    return _user(db_session, "partner@example.com")


@pytest.fixture
def groceries(db_session, owner):
    """The Owner's List Groceries."""
    return _list(db_session, owner, "Groceries", color="#10b981")


@pytest.fixture
def shared_groceries(db_session, groceries, partner):
    """Groceries, shared with the partner."""
    _share(db_session, groceries, partner)
    return groceries


class TestShareRecipients:
    """Tests for GET /api/lists/{id}/shares, the share dialog's Recipient list."""

    def test_dialog_lists_every_recipient_of_the_list(
        self, client, db_session, owner, partner, groceries
    ):
        """The Groceries dialog lists its Recipients only; an unshared List lists none."""
        kid = _user(db_session, "kid@example.com")
        neighbour = _user(db_session, "neighbour@example.com")
        chores = _list(db_session, owner, "Chores", position=1)
        unshared = _list(db_session, owner, "Unshared", position=2)
        _share(db_session, groceries, partner, datetime(2026, 1, 1))
        _share(db_session, groceries, kid, datetime(2026, 1, 2))
        _share(db_session, chores, neighbour)
        _log_in(client, owner)

        response = client.get(f"/api/lists/{groceries.id}/shares")

        assert response.status_code == 200
        body = response.content
        assert body.index(b"partner@example.com") < body.index(b"kid@example.com")
        assert b"owner@example.com" not in body
        assert b"neighbour@example.com" not in body

        response = client.get(f"/api/lists/{unshared.id}/shares")

        assert response.status_code == 200
        assert b"@" not in response.content

    def test_non_owners_answered_as_missing_list(
        self, client, db_session, partner, shared_groceries
    ):
        """The Recipient and a stranger get the missing-List answer, without the Recipients."""
        stranger = _user(db_session, "stranger@example.com")
        for user in (partner, stranger):
            _log_in(client, user)
            missing = client.get("/api/lists/no-such-list/shares")

            response = client.get(f"/api/lists/{shared_groceries.id}/shares")

            assert response.status_code == 404
            assert missing.status_code == 404
            assert response.content == missing.content
            assert LIST_NOT_FOUND in response.content
            assert b"partner@example.com" not in response.content


class TestShareCreate:
    """Tests for POST /api/lists/{id}/shares."""

    def test_share_creates_share_and_lists_recipient(
        self, client, db_session, owner, partner, groceries
    ):
        """Sharing with a registered User creates one Share and lists their email."""
        _log_in(client, owner)

        response = client.post(
            f"/api/lists/{groceries.id}/shares", data={"email": "partner@example.com"}
        )

        assert response.status_code == 200
        assert b"partner@example.com" in response.content
        assert b"sl-alert" not in response.content
        db_session.expire_all()
        shares = db_session.query(ListShare).filter(ListShare.list_id == groceries.id).all()
        assert [(s.user_id, s.created_at is not None) for s in shares] == [(partner.id, True)]

    @pytest.mark.parametrize(
        "email,message",
        [
            ("nobody@example.com", b"No user with that email"),
            ("Partner@example.com", b"No user with that email"),
            ("owner@example.com", b"You already own this list"),
            ("partner@example.com", b"Already shared with partner@example.com"),
            ("", b"Invalid email format"),
            ("not-an-email", b"Invalid email format"),
        ],
    )
    def test_input_that_cannot_share_says_why(
        self, client, db_session, owner, partner, shared_groceries, email, message
    ):
        """Each input that cannot create a new Share answers 200 with its notice."""
        _log_in(client, owner)

        response = client.post(
            f"/api/lists/{shared_groceries.id}/shares", data={"email": email}
        )

        assert response.status_code == 200
        assert b'variant="danger"' in response.content
        assert message in response.content
        db_session.expire_all()
        shares = (
            db_session.query(ListShare).filter(ListShare.list_id == shared_groceries.id).all()
        )
        assert [s.user_id for s in shares] == [partner.id]

    def test_non_owners_refused_as_missing_list(
        self, client, db_session, partner, shared_groceries
    ):
        """The Recipient and a stranger cannot share; they get the missing-List answer."""
        stranger = _user(db_session, "stranger@example.com")
        _user(db_session, "kid@example.com")
        for user in (partner, stranger):
            _log_in(client, user)
            missing = client.post(
                "/api/lists/no-such-list/shares", data={"email": "kid@example.com"}
            )

            response = client.post(
                f"/api/lists/{shared_groceries.id}/shares", data={"email": "kid@example.com"}
            )

            assert response.status_code == 404
            assert missing.status_code == 404
            assert response.content == missing.content
            assert LIST_NOT_FOUND in response.content
            assert b"partner@example.com" not in response.content
        assert _share_count(db_session, shared_groceries.id) == 1


class TestShareDialog:
    """Tests for the List header's Share control and the share dialog."""

    def test_owner_header_offers_share_control(self, client, owner, groceries):
        """The Owner's List page and fragment carry the Share control without onclick."""
        _log_in(client, owner)

        for url in (f"/app/lists/{groceries.id}", f"/api/lists/{groceries.id}"):
            response = client.get(url)

            assert response.status_code == 200
            tag = _tag(response.content, b"share-list-btn")
            assert b"onclick" not in tag
            assert f'hx-get="/api/lists/{groceries.id}/shares"'.encode() in tag

    def test_page_holds_share_dialog_with_email_form(self, client, owner, groceries):
        """The page holds the share dialog with a required email input inside a form."""
        _log_in(client, owner)

        response = client.get(f"/app/lists/{groceries.id}")

        body = response.content
        dialog = body[body.index(b'id="share-list-dialog"') :]
        form = dialog[dialog.index(b"<form") : dialog.index(b"</form>")]
        email_input = _tag(form, b'name="email"')
        assert b'type="email"' in email_input
        assert b"required" in email_input

    def test_recipient_header_offers_no_share_control(
        self, client, partner, shared_groceries
    ):
        """The Recipient's List page and fragment of Groceries carry no Share control."""
        _log_in(client, partner)

        for url in (f"/app/lists/{shared_groceries.id}", f"/api/lists/{shared_groceries.id}"):
            response = client.get(url)

            assert response.status_code == 200
            assert b"share-list-btn" not in response.content


class TestSharedWithMe:
    """Tests for the Shared with me sidebar section."""

    def test_section_lists_shared_lists_with_owner_and_count(
        self, client, db_session, owner, partner, groceries
    ):
        """Shared with me follows the own Lists, oldest Share first, with color, Owner, count."""
        aunt = _user(db_session, "aunt@example.com")
        recipes = _list(db_session, aunt, "Recipes")
        own_groceries = _list(db_session, partner, "Groceries")
        db_session.add_all(
            [
                Todo(list_id=groceries.id, title="Milk", position=0),
                Todo(list_id=groceries.id, title="Bread", position=1),
                Todo(list_id=groceries.id, title="Eggs", is_completed=True, position=2),
            ]
        )
        db_session.commit()
        _share(db_session, groceries, partner, datetime(2026, 1, 1))
        _share(db_session, recipes, partner, datetime(2026, 1, 2))
        _log_in(client, partner)

        response = client.get(f"/app/lists/{own_groceries.id}")

        assert response.status_code == 200
        body = response.content
        sidebar_form_end = body.index(b"</form>", body.index(b'id="sidebar-lists"'))
        assert body.index(b"Shared with me") > sidebar_form_end
        section = _section(body)
        groceries_at = section.index(f"shared-list-{groceries.id}".encode())
        recipes_at = section.index(f"shared-list-{recipes.id}".encode())
        assert groceries_at < recipes_at
        groceries_entry = section[groceries_at:recipes_at]
        assert b"#10b981" in groceries_entry
        assert b"Groceries" in groceries_entry
        assert b"owner@example.com" in groceries_entry
        assert b'<span class="list-count">2</span>' in groceries_entry
        assert b"aunt@example.com" in section
        assert f'hx-get="/api/lists/{groceries.id}"'.encode() in section
        assert f'hx-push-url="/app/lists/{groceries.id}"'.encode() in section
        assert b'hx-target="#main-content"' in section
        assert b"onclick" not in section
        own_lists = body[body.index(b'id="sidebar-lists"') : sidebar_form_end]
        assert f'id="list-{own_groceries.id}"'.encode() in own_lists
        assert b"@example.com" not in own_lists

        opened = client.get(f"/api/lists/{groceries.id}")

        assert opened.status_code == 200
        assert b"Shared by owner@example.com" in opened.content

    def test_user_with_no_shares_sees_no_section(self, client, owner, groceries):
        """A User with no Shares sees no Shared with me heading."""
        _log_in(client, owner)

        response = client.get(f"/app/lists/{groceries.id}")

        assert response.status_code == 200
        assert b"Shared with me" not in response.content

    def test_recipient_without_own_lists_reaches_shared_lists_from_app(
        self, client, partner, shared_groceries
    ):
        """A Recipient who owns no List gets /app without a redirect, with the section."""
        _log_in(client, partner)

        response = client.get("/app", follow_redirects=False)

        assert response.status_code == 200
        assert "location" not in response.headers
        section = _section(response.content)
        assert b"Shared with me" in section
        assert b"Groceries" in section
        assert b"owner@example.com" in section

    def test_reorder_leaves_shared_lists_out(
        self, client, db_session, partner, shared_groceries
    ):
        """Shared entries sit outside the Reorder form and survive a Reorder of own Lists."""
        list_a = _list(db_session, partner, "A", position=0)
        list_b = _list(db_session, partner, "B", position=1)
        _log_in(client, partner)

        page = client.get(f"/app/lists/{list_a.id}").content
        start = page.index(b'id="sidebar-lists"')
        form = page[start : page.index(b"</form>", start)]
        assert shared_groceries.id.encode() not in form

        response = client.post("/api/lists/reorder", data={"list_id": [list_b.id, list_a.id]})

        assert response.status_code == 200
        assert response.content.index(b">B<") < response.content.index(b">A<")
        assert b"Groceries" not in response.content
        assert shared_groceries.id.encode() not in response.content
        db_session.expire_all()
        assert (list_b.position, list_a.position) == (0, 1)
        assert b"Groceries" in _section(client.get(f"/app/lists/{list_a.id}").content)

    def test_ended_share_and_deleted_list_gone_on_next_load(
        self, client, db_session, owner, partner, groceries
    ):
        """A deleted Share and a deleted List leave Shared with me on the next load."""
        aunt = _user(db_session, "aunt@example.com")
        recipes = _list(db_session, owner, "Recipes", position=1)
        chores = _list(db_session, aunt, "Chores")
        groceries_share = _share(db_session, groceries, partner)
        _share(db_session, recipes, partner)
        _share(db_session, chores, partner)
        db_session.delete(groceries_share)
        db_session.commit()
        _log_in(client, owner)
        assert client.delete(f"/api/lists/{recipes.id}").status_code == 200
        _log_in(client, partner)

        response = client.get("/app")

        section = _section(response.content)
        assert b"Chores" in section
        assert b"Groceries" not in section
        assert b"Recipes" not in section

    def test_app_page_with_ten_shared_lists_is_fast(self, client, db_session, owner, partner):
        """The List page with 10 own and 10 shared Lists answers within 300 ms."""
        own = [_list(db_session, partner, f"Own {i}", position=i) for i in range(10)]
        shared = [_list(db_session, owner, f"Shared {i}", position=i) for i in range(10)]
        start = datetime(2026, 1, 1)
        for i, list_obj in enumerate(shared):
            _share(db_session, list_obj, partner, start + timedelta(minutes=i))
        db_session.add_all(
            Todo(list_id=list_obj.id, title=f"Task {t}", position=t)
            for list_obj in own + shared
            for t in range(5)
        )
        db_session.commit()
        _log_in(client, partner)
        client.get(f"/app/lists/{own[0].id}")

        began = time.perf_counter()
        response = client.get(f"/app/lists/{own[0].id}")
        elapsed = time.perf_counter() - began

        assert response.status_code == 200
        assert response.content.count(b'id="shared-list-') == 10
        assert elapsed < 0.3


LEAVE_CONFIRM = b"hx-confirm="
SHARE_WARNING = b"they will lose access"


def _share_exists(db_session, share: ListShare) -> bool:
    """Tell whether the Share is still stored."""
    db_session.expire_all()
    return db_session.query(ListShare).filter(ListShare.id == share.id).count() == 1


def _list_header(content: bytes) -> bytes:
    """Return the List header of a List page or fragment."""
    start = content.index(b'class="list-header"')
    return content[start : content.index(b'class="search-bar"', start)]


@pytest.fixture
def r1(db_session):
    """A Recipient of the household."""
    return _user(db_session, "r1@example.com")


@pytest.fixture
def r2(db_session):
    """A second Recipient of the household."""
    return _user(db_session, "r2@example.com")


@pytest.fixture
def stranger(db_session):
    """A registered User with no Share."""
    return _user(db_session, "stranger@example.com")


@pytest.fixture
def household(db_session, test_user, r1, r2):
    """test_user's Groceries shared with r1 and r2, and Chores shared with r2."""
    groceries = _list(db_session, test_user, "Groceries")
    chores = _list(db_session, test_user, "Chores", position=1)
    db_session.add(Todo(list_id=groceries.id, title="Milk", position=0))
    db_session.commit()
    return SimpleNamespace(
        groceries=groceries,
        chores=chores,
        r1_share=_share(db_session, groceries, r1, datetime(2026, 1, 1)),
        r2_share=_share(db_session, groceries, r2, datetime(2026, 1, 2)),
        chores_share=_share(db_session, chores, r2, datetime(2026, 1, 3)),
    )


class TestRevoke:
    """Tests for DELETE /api/lists/{id}/shares/{share_id}."""

    def test_owner_revokes_one_recipient(self, client, db_session, test_user, household):
        """Revoking r1 answers the Recipient list without r1, and only r1's Share goes."""
        _log_in(client, test_user)

        response = client.delete(
            f"/api/lists/{household.groceries.id}/shares/{household.r1_share.id}"
        )

        assert response.status_code == 200
        assert b"r2@example.com" in response.content
        assert b"r1@example.com" not in response.content
        assert not _share_exists(db_session, household.r1_share)
        assert _share_exists(db_session, household.r2_share)

    def test_revoked_recipient_loses_list_on_next_load(
        self, client, test_user, r1, household
    ):
        """After the Revoke, r1's /app omits Groceries, its page redirects, its fragment 404s."""
        groceries = household.groceries
        _log_in(client, r1)
        assert f"shared-list-{groceries.id}".encode() in client.get("/app").content
        _log_in(client, test_user)
        client.delete(f"/api/lists/{groceries.id}/shares/{household.r1_share.id}")
        _log_in(client, r1)

        app = client.get("/app")
        page = client.get(f"/app/lists/{groceries.id}", follow_redirects=False)
        fragment = client.get(f"/api/lists/{groceries.id}")

        assert app.status_code == 200
        assert b"Groceries" not in app.content
        assert page.status_code == 302
        assert page.headers["location"] == "/app"
        assert fragment.status_code == 404
        assert LIST_NOT_FOUND in fragment.content

    def test_revoking_gone_share_refreshes_dialog(
        self, client, db_session, test_user, household
    ):
        """A second Revoke, and another List's Share id, answer Groceries' Recipients."""
        groceries = household.groceries
        _log_in(client, test_user)
        client.delete(f"/api/lists/{groceries.id}/shares/{household.r1_share.id}")

        again = client.delete(f"/api/lists/{groceries.id}/shares/{household.r1_share.id}")
        foreign = client.delete(f"/api/lists/{groceries.id}/shares/{household.chores_share.id}")

        for response in (again, foreign):
            assert response.status_code == 200
            assert household.r2_share.id.encode() in response.content
            assert household.chores_share.id.encode() not in response.content
            assert b"r1@example.com" not in response.content
        assert _share_exists(db_session, household.chores_share)
        assert _share_exists(db_session, household.r2_share)

    def test_non_owners_cannot_revoke(self, client, db_session, r1, r2, stranger, household):
        """r2, r1 on their own Share, and a stranger each get an empty 404; Shares stay."""
        url = f"/api/lists/{household.groceries.id}/shares/{household.r1_share.id}"
        for user in (r2, r1, stranger):
            _log_in(client, user)

            response = client.delete(url)

            assert response.status_code == 404
            assert response.content == b""
        assert _share_exists(db_session, household.r1_share)
        assert _share_exists(db_session, household.r2_share)


class TestLeave:
    """Tests for POST /api/lists/{id}/leave."""

    def test_recipient_leaves_open_list(self, client, db_session, r1, household):
        """r1's Leave refreshes the page, ends only r1's Share, and the List page redirects."""
        groceries = household.groceries
        _log_in(client, r1)

        response = client.post(f"/api/lists/{groceries.id}/leave")

        assert response.status_code == 200
        assert response.headers["HX-Refresh"] == "true"
        assert "HX-Redirect" not in response.headers
        assert not _share_exists(db_session, household.r1_share)
        assert _share_exists(db_session, household.r2_share)
        list_obj = db_session.get(TodoList, groceries.id)
        assert list_obj.name == "Groceries"
        assert [todo.title for todo in list_obj.todos] == ["Milk"]
        page = client.get(f"/app/lists/{groceries.id}", follow_redirects=False)
        assert page.status_code == 302
        assert page.headers["location"] == "/app"
        assert b"Groceries" not in client.get("/app").content

    def test_leaving_gone_share_ends_without_error(
        self, client, db_session, r1, stranger, household
    ):
        """Leave after a Revoke, twice, of an unknown id, and by a stranger each answer 200."""
        groceries = household.groceries
        db_session.delete(household.r1_share)
        db_session.commit()
        requests = [
            (r1, groceries.id),
            (r1, groceries.id),
            (r1, "no-such-list"),
            (stranger, groceries.id),
        ]
        for user, list_id in requests:
            _log_in(client, user)

            response = client.post(f"/api/lists/{list_id}/leave")

            assert response.status_code == 200
            assert response.headers["HX-Refresh"] == "true"
        assert _share_exists(db_session, household.r2_share)
        assert _share_count(db_session, groceries.id) == 1
        assert db_session.get(TodoList, groceries.id).name == "Groceries"

    def test_leave_ends_only_that_lists_share(self, client, db_session, r2, household):
        """r2's Leave of an unknown id keeps both Shares; Leaving Chores keeps Groceries."""
        _log_in(client, r2)

        client.post("/api/lists/no-such-list/leave")

        assert _share_exists(db_session, household.r2_share)
        assert _share_exists(db_session, household.chores_share)

        client.post(f"/api/lists/{household.chores.id}/leave")

        assert _share_exists(db_session, household.r2_share)
        assert not _share_exists(db_session, household.chores_share)

    def test_owner_cannot_leave(self, client, db_session, test_user, household):
        """The Owner's Leave answers an empty 404 and changes nothing."""
        _log_in(client, test_user)

        response = client.post(f"/api/lists/{household.groceries.id}/leave")

        assert response.status_code == 404
        assert response.content == b""
        assert "HX-Refresh" not in response.headers
        assert _share_exists(db_session, household.r1_share)
        assert _share_count(db_session, household.groceries.id) == 2


class TestDeleteWarning:
    """Tests for the Share warning on the Owner's sidebar entry, read by the delete dialog."""

    def test_owner_entries_carry_share_warning(self, client, db_session, test_user, r1, r2):
        """Each own entry carries its List's Share count; a deleted List takes its Shares."""
        groceries = _list(db_session, test_user, "Groceries")
        chores = _list(db_session, test_user, "Chores", position=1)
        notes = _list(db_session, test_user, "Notes", position=2)
        _share(db_session, groceries, r1)
        _share(db_session, groceries, r2)
        _share(db_session, chores, r1)
        _log_in(client, test_user)

        page = client.get("/app").content

        assert (
            b'data-list-share-warning="This list is shared with 2 people; they will lose access"'
            in _tag(page, f'id="list-{groceries.id}"'.encode())
        )
        assert (
            b'data-list-share-warning="This list is shared with 1 person; they will lose access"'
            in _tag(page, f'id="list-{chores.id}"'.encode())
        )
        assert b"data-list-share-warning" not in _tag(page, f'id="list-{notes.id}"'.encode())

        updated = client.put(
            f"/api/lists/{groceries.id}", data={"name": "Groceries", "color": "#3b82f6"}
        )

        assert updated.status_code == 200
        assert b"This list is shared with 2 people; they will lose access" in updated.content

        _log_in(client, r1)
        assert SHARE_WARNING not in client.get("/app").content

        _log_in(client, test_user)
        assert client.delete(f"/api/lists/{groceries.id}").status_code == 200
        assert _share_count(db_session, groceries.id) == 0
        _log_in(client, r1)
        assert f"shared-list-{groceries.id}".encode() not in client.get("/app").content


class TestEndShareControls:
    """Tests for the Revoke and Leave controls in the share dialog, sidebar and List header."""

    def test_recipient_rows_offer_revoke(self, client, test_user, household):
        """Each Recipient row carries its Revoke request, with no inline handler."""
        groceries = household.groceries
        _log_in(client, test_user)

        dialog = client.get(f"/api/lists/{groceries.id}/shares")

        assert dialog.status_code == 200
        for share in (household.r1_share, household.r2_share):
            url = f"/api/lists/{groceries.id}/shares/{share.id}".encode()
            assert url in _tag(dialog.content, url)
        assert b"onclick" not in dialog.content

        revoked = client.delete(f"/api/lists/{groceries.id}/shares/{household.r1_share.id}")

        assert household.r1_share.id.encode() not in revoked.content

    def test_leave_controls(self, client, test_user, r1, household):
        """r1 sees Leave in the shared entry and the header; the Owner sees no Leave."""
        groceries = household.groceries
        leave_url = f"/api/lists/{groceries.id}/leave".encode()
        _log_in(client, r1)

        page = client.get(f"/app/lists/{groceries.id}").content

        entry = _section(page)
        entry = entry[entry.index(f'id="shared-list-{groceries.id}"'.encode()) :]
        entry_control = _tag(entry, leave_url)
        assert LEAVE_CONFIRM in entry_control
        assert re.search(rb'hx-trigger="[^"]*\bconsume\b', entry_control)
        assert b'hx-push-url="false"' in entry_control
        assert b"hx-target=" in entry_control
        assert b"onclick" not in entry_control
        assert LEAVE_CONFIRM in _tag(_list_header(page), leave_url)

        fragment = client.get(f"/api/lists/{groceries.id}").content

        assert LEAVE_CONFIRM in _tag(_list_header(fragment), leave_url)
        assert b"onclick" not in fragment

        _log_in(client, test_user)
        for url in (f"/app/lists/{groceries.id}", f"/api/lists/{groceries.id}"):
            response = client.get(url)

            assert response.status_code == 200
            assert b"/leave" not in response.content
