"""List access checks: every List and Task route resolves its List here (ADR-002)."""

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import ListShare, TodoList


def get_viewable_list(db: Session, list_id: str, user_id: str) -> TodoList | None:
    """Return the List when the User owns it or holds a Share of it, else None."""
    has_share = (
        db.query(ListShare.id)
        .filter(ListShare.list_id == TodoList.id, ListShare.user_id == user_id)
        .exists()
    )
    return (
        db.query(TodoList)
        .filter(TodoList.id == list_id, or_(TodoList.user_id == user_id, has_share))
        .first()
    )


def get_owned_list(db: Session, list_id: str, user_id: str) -> TodoList | None:
    """Return the List only to its Owner, else None."""
    return (
        db.query(TodoList)
        .filter(TodoList.id == list_id, TodoList.user_id == user_id)
        .first()
    )


def get_shared_lists(db: Session, user_id: str) -> list[TodoList]:
    """Return the Lists shared with the User, oldest Share first."""
    return (
        db.query(TodoList)
        .join(ListShare, ListShare.list_id == TodoList.id)
        .filter(ListShare.user_id == user_id)
        .order_by(ListShare.created_at)
        .all()
    )
