"""Health endpoint and request-ID behaviour."""

import re


def test_health_ok(client):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["db"] == "unconfigured"  # no DATABASE_URL in tests
    assert body["env"] == "test"
    assert body["version"]


def test_health_is_public(client):
    # No Authorization header — must still succeed.
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200


def test_request_id_generated(client):
    resp = client.get("/api/v1/health")
    rid = resp.headers.get("x-request-id")
    assert rid and re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", rid
    )


def test_request_id_echoed(client):
    resp = client.get("/api/v1/health", headers={"X-Request-ID": "test-rid-123"})
    assert resp.headers["x-request-id"] == "test-rid-123"


def test_security_headers_present(client):
    resp = client.get("/api/v1/health")
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["x-frame-options"] == "DENY"
