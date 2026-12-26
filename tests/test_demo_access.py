def test_auth_status_is_required_on_render(client, monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.delenv("DEMO_ACCESS_KEY", raising=False)

    response = client.get("/auth/status")

    assert response.status_code == 200
    assert response.json() == {"required": True}


def test_health_remains_public_when_access_key_is_missing_on_render(client, monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.delenv("DEMO_ACCESS_KEY", raising=False)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_protected_route_fails_closed_when_render_key_is_missing(client, monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.delenv("DEMO_ACCESS_KEY", raising=False)

    response = client.get("/auth/verify")

    assert response.status_code == 503


def test_protected_route_rejects_missing_or_wrong_demo_code(client, monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("DEMO_ACCESS_KEY", "test-demo-key-long-enough")

    missing = client.get("/auth/verify")
    wrong = client.get(
        "/auth/verify",
        headers={"Authorization": "Bearer wrong-key"},
    )

    assert missing.status_code == 401
    assert wrong.status_code == 401


def test_protected_route_accepts_valid_demo_code(client, monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("DEMO_ACCESS_KEY", "test-demo-key-long-enough")

    response = client.get(
        "/auth/verify",
        headers={"Authorization": "Bearer test-demo-key-long-enough"},
    )

    assert response.status_code == 200
    assert response.json() == {"valid": True}
