from datetime import timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.api.deps import SESSION_COOKIE, get_current_session, verify_csrf
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import generate_token, hash_password, hash_token, rate_limiter, verify_password
from app.models.schema import AuthToken, SessionRecord, User, UserSettings, UsageRecord, utcnow
from app.services.email_service import EmailDeliveryError, send_email

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def _set_cookie(response: Response, raw_token: str) -> None:
    s = get_settings()
    response.set_cookie(
        key=SESSION_COOKIE,
        value=raw_token,
        httponly=True,
        secure=s.session_cookie_secure,
        samesite=s.session_cookie_samesite,
        max_age=s.session_ttl_days * 86400,
        path="/",
    )


class RegisterReq(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginReq(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenReq(BaseModel):
    token: str = Field(min_length=8)


class ResetRequestReq(BaseModel):
    email: EmailStr


class ResetConfirmReq(BaseModel):
    token: str = Field(min_length=8)
    new_password: str = Field(min_length=8, max_length=128)


def _user_dict(user: User) -> dict:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "email_verified": user.email_verified,
        "is_admin": get_settings().is_admin_email(user.email),
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterReq, request: Request, response: Response, db: Session = Depends(get_db)):
    s = get_settings()
    ip = request.client.host if request.client else "unknown"
    rate_limiter.check(f"register:ip:{ip}", s.rate_limit_auth_max, s.rate_limit_auth_window_seconds)
    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email is already registered.")
    user = User(full_name=payload.full_name.strip(), email=email, password_hash=hash_password(payload.password))
    db.add(user)
    db.flush()
    db.add(UserSettings(user_id=user.id, theme="system"))
    db.add(UsageRecord(user_id=user.id))
    raw_verify = generate_token()
    db.add(AuthToken(user_id=user.id, purpose="email_verify", token_hash=hash_token(raw_verify), expires_at=utcnow() + timedelta(hours=24)))

    raw = generate_token()
    csrf = generate_token(24)
    db.add(SessionRecord(user_id=user.id, token_hash=hash_token(raw), csrf_token=csrf, expires_at=utcnow() + timedelta(days=get_settings().session_ttl_days)))
    db.commit()
    try:
        send_email(user.email, "Verify your N.O.V.A. email", f"Verification token: {raw_verify}")
    except EmailDeliveryError:
        pass
    _set_cookie(response, raw)
    return {"user": _user_dict(user), "csrf_token": csrf}


@router.post("/login")
def login(payload: LoginReq, request: Request, response: Response, db: Session = Depends(get_db)):
    s = get_settings()
    ip = request.client.host if request.client else "unknown"
    email = payload.email.strip().lower()
    rate_limiter.check(f"login:ip:{ip}", s.rate_limit_auth_max, s.rate_limit_auth_window_seconds)
    rate_limiter.check(f"login:acct:{email}", s.rate_limit_auth_max, s.rate_limit_auth_window_seconds)
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    raw = generate_token()
    csrf = generate_token(24)
    db.add(SessionRecord(user_id=user.id, token_hash=hash_token(raw), csrf_token=csrf, expires_at=utcnow() + timedelta(days=get_settings().session_ttl_days)))
    db.commit()
    _set_cookie(response, raw)
    return {"user": _user_dict(user), "csrf_token": csrf}


@router.post("/logout")
def logout(response: Response, pair: tuple[User, SessionRecord] = Depends(verify_csrf), db: Session = Depends(get_db)):
    _, sess = pair
    sess.revoked_at = utcnow()
    db.commit()
    response.delete_cookie(SESSION_COOKIE, path="/")
    return {"ok": True}


@router.get("/session")
def get_session(pair: tuple[User, SessionRecord] = Depends(get_current_session), db: Session = Depends(get_db)):
    user, sess = pair
    us = db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
    return {
        "user": _user_dict(user),
        "theme": us.theme if us else "system",
        "csrf_token": sess.csrf_token,
    }


@router.post("/verify-email")
def verify_email(payload: TokenReq, request: Request, db: Session = Depends(get_db)):
    s = get_settings()
    ip = request.client.host if request.client else "unknown"
    rate_limiter.check(f"verify:ip:{ip}", s.rate_limit_auth_max, s.rate_limit_auth_window_seconds)
    rec = db.query(AuthToken).filter(AuthToken.token_hash == hash_token(payload.token), AuthToken.purpose == "email_verify", AuthToken.used_at.is_(None)).first()
    if not rec:
        raise HTTPException(status_code=400, detail="Invalid or used verification token.")
    exp = rec.expires_at.replace(tzinfo=timezone.utc) if rec.expires_at.tzinfo is None else rec.expires_at
    if exp < utcnow():
        raise HTTPException(status_code=400, detail="Verification token expired.")
    user = db.query(User).filter(User.id == rec.user_id).first()
    if user:
        user.email_verified = True
    rec.used_at = utcnow()
    db.commit()
    return {"ok": True}


@router.post("/resend-verification")
def resend_verification(request: Request, pair: tuple[User, SessionRecord] = Depends(verify_csrf), db: Session = Depends(get_db)):
    user, _ = pair
    s = get_settings()
    ip = request.client.host if request.client else "unknown"
    rate_limiter.check(f"resend_verify:user:{user.id}", s.rate_limit_auth_max, s.rate_limit_auth_window_seconds)
    rate_limiter.check(f"resend_verify:ip:{ip}", s.rate_limit_auth_max, s.rate_limit_auth_window_seconds)
    if user.email_verified:
        return {"message": "Email is already verified."}
    raw_verify = generate_token()
    db.add(AuthToken(user_id=user.id, purpose="email_verify", token_hash=hash_token(raw_verify), expires_at=utcnow() + timedelta(hours=24)))
    db.commit()
    sent = send_email(user.email, "Verify your N.O.V.A. email", f"Verification token: {raw_verify}")
    return {"message": "Verification email sent." if sent else "SMTP not configured (development mode)."}


@router.post("/password-reset/request")
def password_reset_request(payload: ResetRequestReq, request: Request, db: Session = Depends(get_db)):
    s = get_settings()
    ip = request.client.host if request.client else "unknown"
    email = payload.email.strip().lower()
    rate_limiter.check(f"pwreset:ip:{ip}", s.rate_limit_auth_max, s.rate_limit_auth_window_seconds)
    rate_limiter.check(f"pwreset:acct:{email}", s.rate_limit_auth_max, s.rate_limit_auth_window_seconds)
    user = db.query(User).filter(User.email == email).first()
    if user:
        raw_reset = generate_token()
        db.add(AuthToken(user_id=user.id, purpose="password_reset", token_hash=hash_token(raw_reset), expires_at=utcnow() + timedelta(hours=1)))
        db.commit()
        try:
            send_email(user.email, "Reset your N.O.V.A. password", f"Reset token: {raw_reset}")
        except EmailDeliveryError:
            pass
    return {"message": "If an account exists for that email, a reset instruction has been sent."}


@router.post("/password-reset/confirm")
def password_reset_confirm(payload: ResetConfirmReq, request: Request, db: Session = Depends(get_db)):
    s = get_settings()
    ip = request.client.host if request.client else "unknown"
    rate_limiter.check(f"pwconfirm:ip:{ip}", s.rate_limit_auth_max, s.rate_limit_auth_window_seconds)
    rec = db.query(AuthToken).filter(AuthToken.token_hash == hash_token(payload.token), AuthToken.purpose == "password_reset", AuthToken.used_at.is_(None)).first()
    if not rec:
        raise HTTPException(status_code=400, detail="Invalid or used reset token.")
    exp = rec.expires_at.replace(tzinfo=timezone.utc) if rec.expires_at.tzinfo is None else rec.expires_at
    if exp < utcnow():
        raise HTTPException(status_code=400, detail="Reset token expired.")
    user = db.query(User).filter(User.id == rec.user_id).first()
    if not user:
        raise HTTPException(status_code=400, detail="Account not found.")
    user.password_hash = hash_password(payload.new_password)
    rec.used_at = utcnow()
    db.query(SessionRecord).filter(SessionRecord.user_id == user.id, SessionRecord.revoked_at.is_(None)).update({"revoked_at": utcnow()})
    db.commit()
    return {"ok": True}
