def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_upload_rejects_unknown_log_type(client):
    response = client.post(
        "/logs/upload?log_type=unknown",
        files={"file": ("sample.log", b"not important", "text/plain")},
    )
    assert response.status_code == 400
    assert "log_type" in response.json()["detail"]


def test_upload_rejects_unsupported_extension(client):
    response = client.post(
        "/logs/upload?log_type=application",
        files={"file": ("sample.csv", b"a,b,c", "text/csv")},
    )
    assert response.status_code == 400
    assert ".log" in response.json()["detail"]


def test_upload_rejects_files_over_one_megabyte(client):
    response = client.post(
        "/logs/upload?log_type=application",
        files={"file": ("large.log", b"x" * (1024 * 1024 + 1), "text/plain")},
    )
    assert response.status_code == 413


def test_upload_requires_file(client):
    response = client.post("/logs/upload?log_type=application")
    assert response.status_code == 422


def test_unknown_incident_returns_404(client):
    response = client.get("/incidents/INC-ABCDEF12")
    assert response.status_code == 404


def test_incident_list_rejects_invalid_limit(client):
    response = client.get("/incidents?limit=0")
    assert response.status_code == 422
