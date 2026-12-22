import secrets
from datetime import timezone
from typing import Optional
from fastapi import Cookie, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import hash_token
from app.models.schema import SessionRecord, User, utcnow

SESSION_COOKIE = "nova_session"


def get_current_session(
    nova_session: Optional[str] = Cookie(default=None),
    db: Session = Depends(get_db),
) -> tuple[User, SessionRecord]:
    if not nova_session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    sess = (
        db.query(SessionRecord)
        .filter(SessionRecord.token_hash == hash_token(nova_session), SessionRecord.revoked_at.is_(None))
        .first()
    )
    if not sess:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session.")
    exp = sess.expires_at.replace(tzinfo=timezone.utc) if sess.expires_at.tzinfo is None else sess.expires_at
    if exp < utcnow():
        sess.revoked_at = utcnow()
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired.")
    user = db.query(User).filter(User.id == sess.user_id, User.status == "active").first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account unavailable.")
    return user, sess


def get_current_user(pair: tuple[User, SessionRecord] = Depends(get_current_session)) -> User:
    return pair[0]


def require_admin(user: User = Depends(get_current_user)) -> User:
    from app.core.config import get_settings
    if not get_settings().is_admin_email(user.email):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator access required.")
    return user


def verify_csrf(
    pair: tuple[User, SessionRecord] = Depends(get_current_session),
    x_csrf_token: Optional[str] = Header(default=None, alias="X-CSRF-Token"),
) -> tuple[User, SessionRecord]:
    user, sess = pair
    if not x_csrf_token or not secrets.compare_digest(x_csrf_token, sess.csrf_token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid or missing CSRF token.")
    return user, sess
