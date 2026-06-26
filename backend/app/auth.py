"""
Authentication / authorization helpers.

This demo uses opaque bearer tokens mapped to seeded users. In production this
would be JWT/OAuth validation against an identity provider, but the dependency
boundary stays the same: resolve a token -> a User with role, permissions and
merchant scope. Authorization is ALWAYS enforced here on the backend.
"""
from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from .database import get_db
from .models import User

REFUND_PERMISSION = "refund:create"


def get_current_user(
    authorization: str = Header(None),
    db: Session = Depends(get_db),
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")

    token = authorization.split(" ", 1)[1].strip()
    user = db.query(User).filter(User.api_token == token).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user


def require_refund_permission(user: User = Depends(get_current_user)) -> User:
    if not user.has_permission(REFUND_PERMISSION):
        raise HTTPException(status_code=403, detail="You do not have refund permission")
    return user
