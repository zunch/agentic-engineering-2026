"""Share routes: the Owner shares a List by email and sees its Recipients (ADR-001..003)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import EmailStr
from sqlalchemy.orm import Session

from app.core.access import get_owned_list
from app.core.deps import get_current_user_id
from app.database import ListShare, TodoList, User, get_db

router = APIRouter(prefix="/api/lists", tags=["shares"])
templates = Jinja2Templates(directory="src/app/templates")


def _render_recipients(
    request: Request, db: Session, list_obj: TodoList, error: str | None = None
):
    """Render the List's Recipients, oldest Share first, with an optional notice above them."""
    # User-first join (ADR-001): a Share whose User row is gone stays invisible.
    recipients = (
        db.query(ListShare.id, User.email)
        .select_from(User)
        .join(ListShare, ListShare.user_id == User.id)
        .filter(ListShare.list_id == list_obj.id)
        .order_by(ListShare.created_at)
        .all()
    )
    return templates.TemplateResponse(
        request=request,
        name="partials/share_recipients.html",
        context={"recipients": recipients, "error": error},
    )


def _list_not_found(request: Request):
    """Answer a missing or refused List (ADR-003)."""
    return templates.TemplateResponse(
        request=request,
        name="partials/error.html",
        context={"error": "List not found"},
        status_code=404,
    )


@router.get("/{list_id}/shares", response_class=HTMLResponse)
async def get_shares(
    request: Request,
    list_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    db: Session = Depends(get_db),
):
    """Render the share dialog's Recipient list to the List's Owner."""
    list_obj = get_owned_list(db, list_id, user_id)
    if not list_obj:
        return _list_not_found(request)
    return _render_recipients(request, db, list_obj)


@router.post("/{list_id}/shares", response_class=HTMLResponse)
async def create_share(
    request: Request,
    list_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    email: Annotated[str, Form()],
    db: Session = Depends(get_db),
):
    """Share the List with the User registered under exactly this email."""
    list_obj = get_owned_list(db, list_id, user_id)
    if not list_obj:
        return _list_not_found(request)

    try:
        EmailStr._validate(email)
    except Exception:
        return _render_recipients(request, db, list_obj, "Invalid email format")

    # Exact match, as Log In does (RULE-D06).
    recipient = db.query(User).filter(User.email == email).first()
    if not recipient:
        return _render_recipients(request, db, list_obj, "No user with that email")
    if recipient.id == user_id:
        return _render_recipients(request, db, list_obj, "You already own this list")

    already_shared = (
        db.query(ListShare.id)
        .filter(ListShare.list_id == list_obj.id, ListShare.user_id == recipient.id)
        .first()
    )
    if already_shared:
        return _render_recipients(request, db, list_obj, f"Already shared with {email}")

    db.add(ListShare(list_id=list_obj.id, user_id=recipient.id))
    db.commit()
    return _render_recipients(request, db, list_obj)
