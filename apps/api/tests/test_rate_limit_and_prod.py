import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.security import rate_limiter
from app.main import app


@pytest.fixture(autouse=True)
def reset_limiter():
    rate_limiter.reset()
    yield
    rate_limiter.reset()


def test_production_config_validation():
    # Default secret rejected in production
    with pytest.raises(RuntimeError, match="NOVA_SECRET_KEY"):
        Settings(env="production", secret_key="dev-only-change-in-production", session_cookie_secure=True).validate_production()

    # Insecure cookie rejected in production
    with pytest.raises(RuntimeError, match="NOVA_SESSION_COOKIE_SECURE"):
        Settings(env="production", secret_key="a" * 40, session_cookie_secure=False).validate_production()

    # Valid production config passes
    Settings(env="production", secret_key="a" * 40, session_cookie_secure=True).validate_production()

    # Development config allows defaults
    Settings(env="development").validate_production()


def test_auth_and_chat_rate_limiting(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "rate_limit_auth_max", 2)
    monkeypatch.setattr(s, "rate_limit_chat_max", 2)

    with TestClient(app) as client:
        # Login rate limit
        assert client.post("/api/v1/auth/login", json={"email": "rl@nova.dev", "password": "wrong"}).status_code == 401
        assert client.post("/api/v1/auth/login", json={"email": "rl@nova.dev", "password": "wrong"}).status_code == 401
        r_429 = client.post("/api/v1/auth/login", json={"email": "rl@nova.dev", "password": "wrong"})
        assert r_429.status_code == 429
        assert int(r_429.headers["Retry-After"]) >= 1

        # Password reset rate limit
        assert client.post("/api/v1/auth/password-reset/request", json={"email": "rl@nova.dev"}).status_code == 200
        assert client.post("/api/v1/auth/password-reset/request", json={"email": "rl@nova.dev"}).status_code == 200
        assert client.post("/api/v1/auth/password-reset/request", json={"email": "rl@nova.dev"}).status_code == 429

        # Register + chat rate limit
        reg = client.post("/api/v1/auth/register", json={"full_name": "Rate User", "email": "rl_user@nova.dev", "password": "Password123!"})
        assert reg.status_code == 201
        csrf = {"X-CSRF-Token": reg.json()["csrf_token"]}
        cid = client.post("/api/v1/conversations", json={"title": "RL Chat"}, headers=csrf).json()["conversation"]["id"]

        assert client.post("/api/v1/chat/completions", json={"conversation_id": cid, "message": "1"}, headers=csrf).status_code == 200
        assert client.post("/api/v1/chat/completions", json={"conversation_id": cid, "message": "2"}, headers=csrf).status_code == 200
        chat_429 = client.post("/api/v1/chat/completions", json={"conversation_id": cid, "message": "3"}, headers=csrf)
        assert chat_429.status_code == 429
        assert int(chat_429.headers["Retry-After"]) >= 1
