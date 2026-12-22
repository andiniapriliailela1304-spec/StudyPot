import pytest
from fastapi import HTTPException
from starlette.testclient import TestClient
from fastapi import FastAPI

from core.login_rate_limit import LoginRateLimiter, enforce_login_rate_limit


def test_allows_attempts_until_limit_then_blocks():
    limiter = LoginRateLimiter(max_attempts=2, window_seconds=60)
    assert limiter.check("127.0.0.1", now=100) is None
    assert limiter.check("127.0.0.1", now=101) is None
    assert limiter.check("127.0.0.1", now=102) == 58


def test_attempts_are_allowed_again_after_window_expires():
    limiter = LoginRateLimiter(max_attempts=1, window_seconds=60)
    assert limiter.check("127.0.0.1", now=100) is None
    assert limiter.check("127.0.0.1", now=161) is None


def test_limits_are_separated_by_client():
    limiter = LoginRateLimiter(max_attempts=1, window_seconds=60)
    assert limiter.check("192.0.2.1", now=100) is None
    assert limiter.check("192.0.2.2", now=100) is None


def test_login_dependency_returns_429_after_five_attempts():
    app = FastAPI()
    app.add_api_route("/login-check", lambda: {"ok": True}, dependencies=[__import__("fastapi").Depends(enforce_login_rate_limit)])
    client = TestClient(app)
    for _ in range(5):
        assert client.get("/login-check").status_code == 200
    response = client.get("/login-check")
    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0
    assert "15 menit" in response.json()["detail"]
