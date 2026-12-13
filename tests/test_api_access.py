"""Offline tests for request authentication, limits, and CORS."""
import importlib
import sys
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from core.api_access import ApiAccess, csv_values


def test_csv_config_and_invalid_limit():
    assert csv_values(" first , ,second,first ") == ("first", "second")
    with pytest.raises(ValueError):
        ApiAccess(("example",), limit=0)


def test_disabled_access_preserves_local_use():
    access = ApiAccess()
    assert not access.enabled
    access.authorize(None)
    access.authorize("unused")


def test_keys_and_rolling_minute():
    now = [100.0]
    access = ApiAccess(("synthetic-a", "synthetic-b"), limit=2, clock=lambda: now[0])
    for invalid in (None, "", "invalid", "synthetic"):
        with pytest.raises(HTTPException) as exc:
            access.authorize(invalid)
        assert exc.value.status_code == 401
    access.authorize("synthetic-a")
    now[0] = 101.0
    access.authorize("synthetic-a")
    access.authorize("synthetic-b")
    with pytest.raises(HTTPException) as exc:
        access.authorize("synthetic-a")
    assert exc.value.status_code == 429
    assert exc.value.headers == {"Retry-After": "59"}
    now[0] = 160.0
    access.authorize("synthetic-a")
    with pytest.raises(HTTPException) as exc:
        access.authorize("synthetic-a")
    assert exc.value.status_code == 429
    now[0] = 161.0
    access.authorize("synthetic-a")


@pytest.fixture
def configured_server(monkeypatch, tmp_path):
    # Isolate generated keys and forbid calls to live providers.
    monkeypatch.chdir(tmp_path)
    for name in ("GROQ_API_KEY", "OPENROUTER_API_KEY", "GEMINI_API_KEY", "OLLAMA_BASE_URL"):
        monkeypatch.delenv(name, raising=False)
    for stage in ("CONTEXT", "RESPONSE", "REVIEW"):
        monkeypatch.setenv(f"{stage}_PROVIDER", "groq")
    monkeypatch.setenv("RAZIEL_API_KEYS", "synthetic-a,synthetic-b")
    monkeypatch.setenv("RAZIEL_RATE_LIMIT_PER_MINUTE", "2")
    monkeypatch.setenv("RAZIEL_CORS_ORIGINS", "https://example.invalid")
    import core.security as security

    monkeypatch.setattr(security.RazielSecurity, "load_keys", lambda self: True)
    original = sys.modules.pop("core.server", None)
    server = importlib.import_module("core.server")
    try:
        yield server
    finally:
        sys.modules.pop("core.server", None)
        if original is not None:
            sys.modules["core.server"] = original


def test_protected_routes_public_health_and_per_key_limit(configured_server, monkeypatch):
    server = configured_server

    def unexpected(*args, **kwargs):
        pytest.fail("unauthorized or invalid request reached provider routing")

    monkeypatch.setattr(server, "route_query", unexpected)
    with TestClient(server.app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/").status_code == 200
        assert client.get("/status").status_code == 401
        assert client.post("/ask", json={"message": "test"}).status_code == 401
        assert client.post("/ask", headers={"X-API-Key": "wrong"}, json={"message": "test"}).status_code == 401
        a = {"X-API-Key": "synthetic-a"}
        assert client.get("/status", headers=a).status_code == 200
        assert client.post("/ask", headers=a, json={"message": "test", "tier": "invalid"}).status_code == 400
        limited = client.get("/status", headers=a)
        assert limited.status_code == 429
        assert int(limited.headers["Retry-After"]) > 0
        assert client.get("/status", headers={"X-API-Key": "synthetic-b"}).status_code == 200
        assert client.get("/health").status_code == 200


def test_cors_preflight(configured_server):
    with TestClient(configured_server.app) as client:
        headers = {
            "Origin": "https://example.invalid",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "X-API-Key,Content-Type",
        }
        allowed = client.options("/ask", headers=headers)
        assert allowed.status_code == 200
        assert allowed.headers["access-control-allow-origin"] == "https://example.invalid"
        denied = client.options("/ask", headers={**headers, "Origin": "https://other.invalid"})
        assert denied.status_code == 400
        assert "access-control-allow-origin" not in denied.headers


def test_legacy_local_mode(configured_server, monkeypatch):
    monkeypatch.setattr(configured_server, "api_access", ApiAccess())
    with TestClient(configured_server.app) as client:
        assert client.get("/status").status_code == 200
        assert client.post("/ask", json={"message": "test", "tier": "invalid"}).status_code == 400


def test_authorized_query_preserves_pipeline(configured_server, monkeypatch):
    server = configured_server
    calls = []
    monkeypatch.setattr(server, "route_query", lambda message, tier: SimpleNamespace(
        complexity=SimpleNamespace(value="simple"),
        use_gemini=False, use_gpt4o=True, use_claude=False, tier="free",
    ))

    def process(message, **kwargs):
        calls.append((message, kwargs))
        return {
            "response": "synthetic answer", "sefer_context": "", "mandate_check": "ok",
            "timestamp": "2026-01-01T00:00:00", "status": "success",
        }

    monkeypatch.setattr(server.raziel_logic, "process", process)
    monkeypatch.setattr(server.raziel_security, "sign_message", lambda text: "synthetic")
    monkeypatch.setattr(server.raziel_security, "verify_signature", lambda text, sig: True)
    with TestClient(server.app) as client:
        result = client.post("/ask", headers={"X-API-Key": "synthetic-a"},
                             json={"message": "offline request"})
        assert result.status_code == 200, result.text
        assert result.json()["response"] == "synthetic answer"
        assert calls == [("offline request", {
            "skip_gemini": True, "skip_gpt4o": False, "skip_claude": True,
        })]
