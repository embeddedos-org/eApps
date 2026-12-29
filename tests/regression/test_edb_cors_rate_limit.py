"""A rate-limited eDB response must still carry the CORS headers.

The middleware added last runs first. CORS was added first, so the rate limiter
answered 429 without its headers and counted preflight requests as well.
"""

import pytest
from edb_loader import edb_modules


def test_cors_wraps_the_rate_limiter():
    with edb_modules() as load:
        app_module = load("edb.api.app")
        app = app_module.create_app()
        names = [cls.__name__ for cls in app.middleware]
    assert sorted(names) == ["CORSMiddleware", "RateLimitMiddleware", "RequestLoggingMiddleware"]
    assert names[-1] == "CORSMiddleware"


def test_429_and_preflight_through_fastapi():
    """Through real FastAPI; skipped where eDB's packages are not installed."""
    for package in ("fastapi", "pydantic_settings", "httpx", "bcrypt", "jwt", "cryptography"):
        pytest.importorskip(package)
    from fastapi.testclient import TestClient

    origin = {"Origin": "https://app.example"}
    preflight = {**origin, "Access-Control-Request-Method": "GET"}
    with edb_modules(real_packages=True) as load:
        app_module = load("edb.api.app")
        client = TestClient(app_module.create_app(app_module.EDBConfig(rate_limit_requests=1)))
        assert client.options("/health", headers=preflight).status_code == 200
        assert client.get("/health", headers=origin).status_code == 200
        limited = client.get("/health", headers=origin)
    assert limited.status_code == 429
    assert "access-control-allow-origin" in limited.headers
