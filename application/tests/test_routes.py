def test_home_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json["application"] == "SecureShip"
    assert response.json["status"] == "running"


def test_health_endpoint(client):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"


def test_version_endpoint(client):
    response = client.get("/api/v1/version")

    assert response.status_code == 200
    assert response.json["version"] == "0.1.0"
