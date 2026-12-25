"""Error envelope, 404 mapping and request-size guard."""


def test_unknown_route_returns_envelope(client):
    resp = client.get("/api/v1/does-not-exist")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"]["code"] == "NOT_FOUND"
    assert "request_id" in body["error"]


def test_method_not_allowed_envelope(client):
    resp = client.post("/api/v1/health")
    assert resp.status_code == 405
    assert resp.json()["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_request_too_large_rejected(client, settings):
    original = settings.max_request_bytes
    settings.max_request_bytes = 100
    try:
        resp = client.post(
            "/api/v1/health",
            content=b"x" * 500,
            headers={"Content-Type": "application/octet-stream"},
        )
        assert resp.status_code == 413
        assert resp.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"
    finally:
        settings.max_request_bytes = original


def test_request_id_in_error_envelope(client):
    resp = client.get("/api/v1/nope", headers={"X-Request-ID": "err-rid"})
    assert resp.json()["error"]["request_id"] == "err-rid"
