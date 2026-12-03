"""Share routes: Share a List, list and Revoke its Recipients, and Leave it (ADR-001..003)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, Response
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
) -> Response:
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
        context={"list_id": list_obj.id, "recipients": recipients, "error": error},
    )


def _list_not_found(request: Request) -> Response:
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


@router.delete("/{list_id}/shares/{share_id}", response_class=HTMLResponse)
async def revoke_share(
    request: Request,
    list_id: str,
    share_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    db: Session = Depends(get_db),
):
    """Revoke one Recipient's Share and answer the List's current Recipients."""
    list_obj = get_owned_list(db, list_id, user_id)
    if not list_obj:
        return Response(status_code=404)

    # Filtered on the List too, so an Owner cannot end another List's Share (ADR-002).
    # A Share already gone still answers 200, so a second tab shows no error (ADR-003).
    share = (
        db.query(ListShare)
        .filter(ListShare.id == share_id, ListShare.list_id == list_obj.id)
        .first()
    )
    if share:
        db.delete(share)
        db.commit()
    return _render_recipients(request, db, list_obj)


@router.post("/{list_id}/leave")
async def leave_list(
    list_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    db: Session = Depends(get_db),
):
    """End the caller's own Share of the List; the Owner cannot Leave (ADR-003)."""
    if get_owned_list(db, list_id, user_id):
        return Response(status_code=404)

    share = (
        db.query(ListShare)
        .filter(ListShare.list_id == list_id, ListShare.user_id == user_id)
        .first()
    )
    if share:
        db.delete(share)
        db.commit()

    # A refresh, not HX-Redirect: only a Recipient who had this List open lands on /app,
    # through the List page's redirect once access is gone. Answered whether or not a Share
    # or List existed, so it reveals nothing.
    response = Response(status_code=200)
    response.headers["HX-Refresh"] = "true"
    return response
