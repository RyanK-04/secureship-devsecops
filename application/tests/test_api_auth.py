
from flask_jwt_extended import decode_token


def test_api_login_success(client, app, api_user):
    """Valid credentials should return access and refresh tokens."""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": "apiuser",
            "password": "SecurePass123"
        }
    )

    assert response.status_code == 200

    data = response.get_json()

    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "Bearer"
    assert data["expires_in"] == 900

    with app.app_context():
        access_claims = decode_token(data["access_token"])
        refresh_claims = decode_token(data["refresh_token"])

        assert access_claims["type"] == "access"
        assert refresh_claims["type"] == "refresh"
        assert access_claims["sub"] == str(api_user)
        assert refresh_claims["sub"] == str(api_user)


def test_api_login_invalid_password(client):
    """Invalid passwords should not authenticate."""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": "apiuser",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401
    assert response.get_json()["error"] == "Invalid username or password"


def test_api_login_unknown_user(client):
    """Unknown usernames should not authenticate."""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": "unknownuser",
            "password": "SecurePass123"
        }
    )

    assert response.status_code == 401


def test_api_login_missing_content_type(client):
    """Requests without JSON content type should be rejected."""
    response = client.post(
        "/api/v1/auth/login",
        data='{"username":"apiuser","password":"SecurePass123"}'
    )

    assert response.status_code == 415


def test_api_login_malformed_json(client):
    """Malformed JSON should return a client error."""
    response = client.post(
        "/api/v1/auth/login",
        data="{invalid-json",
        content_type="application/json"
    )

    assert response.status_code == 400


def test_api_login_missing_fields(client):
    """Requests missing required fields should be rejected."""
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "apiuser"}
    )

    assert response.status_code == 400


def test_api_login_extra_fields(client):
    """Unexpected fields should be rejected."""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": "apiuser",
            "password": "SecurePass123",
            "admin": True
        }
    )

    assert response.status_code == 400


def test_api_login_empty_credentials(client):
    """Empty credentials should be rejected."""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": " ",
            "password": ""
        }
    )

    assert response.status_code == 400


def test_protected_endpoint_requires_access_token(client):
    """Protected endpoints must reject requests without a JWT."""
    response = client.get("/_test/protected")

    assert response.status_code == 401


def test_protected_endpoint_accepts_access_token(client, api_user):
    """A valid access token should authenticate its owner."""
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "username": "apiuser",
            "password": "SecurePass123"
        }
    )

    access_token = login_response.get_json()["access_token"]

    response = client.get(
        "/_test/protected",
        headers={
            "Authorization": f"Bearer {access_token}"
        }
    )

    assert response.status_code == 200
    assert response.get_json()["identity"] == str(api_user)


def test_refresh_rotates_tokens(client, api_user):
    """Refreshing should revoke the old refresh token."""
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "username": "apiuser",
            "password": "SecurePass123"
        }
    )

    assert login_response.status_code == 200

    old_refresh_token = login_response.get_json()["refresh_token"]

    refresh_response = client.post(
        "/api/v1/auth/refresh",
        headers={
            "Authorization": f"Bearer {old_refresh_token}"
        }
    )

    assert refresh_response.status_code == 200

    refreshed_data = refresh_response.get_json()

    assert "access_token" in refreshed_data
    assert "refresh_token" in refreshed_data
    assert refreshed_data["refresh_token"] != old_refresh_token

    # The old refresh token must no longer work.
    reuse_response = client.post(
        "/api/v1/auth/refresh",
        headers={
            "Authorization": f"Bearer {old_refresh_token}"
        }
    )

    assert reuse_response.status_code == 401


def test_logout_revokes_access_and_refresh_tokens(client, api_user):
    """Logout should revoke both supplied tokens."""
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "username": "apiuser",
            "password": "SecurePass123"
        }
    )

    assert login_response.status_code == 200

    tokens = login_response.get_json()
    access_token = tokens["access_token"]
    refresh_token = tokens["refresh_token"]

    logout_response = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": refresh_token},
        headers={
            "Authorization": f"Bearer {access_token}"
        }
    )

    assert logout_response.status_code == 200
    assert logout_response.get_json()["message"] == "Successfully logged out"

    # The access token must no longer authenticate.
    access_response = client.get(
        "/_test/protected",
        headers={
            "Authorization": f"Bearer {access_token}"
        }
    )

    assert access_response.status_code == 401

    # The refresh token must no longer refresh.
    refresh_response = client.post(
        "/api/v1/auth/refresh",
        headers={
            "Authorization": f"Bearer {refresh_token}"
        }
    )

    assert refresh_response.status_code == 401
