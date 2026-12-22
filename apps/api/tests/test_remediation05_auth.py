from datetime import timedelta
from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.core.security import generate_token, hash_token
from app.main import app
from app.models.schema import AuthToken, User, utcnow


def test_email_verification_and_password_reset_flows():
    with TestClient(app) as client:
        reg = client.post("/api/v1/auth/register", json={"full_name": "Verify User", "email": "rem05@nova.dev", "password": "Password123!"})
        assert reg.status_code == 201
        csrf = {"X-CSRF-Token": reg.json()["csrf_token"]}
        uid = reg.json()["user"]["id"]

        # Resend verification (requires CSRF)
        assert client.post("/api/v1/auth/resend-verification").status_code == 403
        assert client.post("/api/v1/auth/resend-verification", headers=csrf).status_code == 200

        # Invalid verification token
        assert client.post("/api/v1/auth/verify-email", json={"token": "invalid-token-123"}).status_code == 400

        # Insert valid + expired verify tokens directly for deterministic testing
        raw_ok = generate_token()
        raw_exp = generate_token()
        db = SessionLocal()
        db.add(AuthToken(user_id=uid, purpose="email_verify", token_hash=hash_token(raw_ok), expires_at=utcnow() + timedelta(hours=1)))
        db.add(AuthToken(user_id=uid, purpose="email_verify", token_hash=hash_token(raw_exp), expires_at=utcnow() - timedelta(minutes=1)))
        db.commit()
        db.close()

        # Expired rejected, valid succeeds, reuse rejected
        assert client.post("/api/v1/auth/verify-email", json={"token": raw_exp}).status_code == 400
        assert client.post("/api/v1/auth/verify-email", json={"token": raw_ok}).status_code == 200
        assert client.post("/api/v1/auth/verify-email", json={"token": raw_ok}).status_code == 400
        assert client.get("/api/v1/auth/session").json()["user"]["email_verified"] is True

        # Password reset request returns identical message for existing & non-existing emails
        m1 = client.post("/api/v1/auth/password-reset/request", json={"email": "rem05@nova.dev"}).json()["message"]
        m2 = client.post("/api/v1/auth/password-reset/request", json={"email": "missing@nova.dev"}).json()["message"]
        assert m1 == m2

        # Insert valid reset token, confirm reset, verify session invalidated & reuse rejected
        raw_reset = generate_token()
        db = SessionLocal()
        db.add(AuthToken(user_id=uid, purpose="password_reset", token_hash=hash_token(raw_reset), expires_at=utcnow() + timedelta(hours=1)))
        db.commit()
        db.close()

        assert client.post("/api/v1/auth/password-reset/confirm", json={"token": raw_reset, "new_password": "NewPassword456!"}).status_code == 200
        assert client.post("/api/v1/auth/password-reset/confirm", json={"token": raw_reset, "new_password": "AnotherPassword789!"}).status_code == 400
        assert client.get("/api/v1/auth/session").status_code == 401
        assert client.post("/api/v1/auth/login", json={"email": "rem05@nova.dev", "password": "NewPassword456!"}).status_code == 200
