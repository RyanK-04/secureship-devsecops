import re

from app.extensions import db
from app.models import User


def get_csrf_token(client, url):
    response = client.get(url)

    assert response.status_code == 200

    html = response.data.decode()

    match = re.search(
        r'name="csrf_token".*?value="([^"]+)"',
        html
    )

    assert match is not None

    return match.group(1)


def test_user_registration(client):
    token = get_csrf_token(client, "/auth/register")

    response = client.post(
        "/auth/register",
        data={
            "username": "testuser",
            "email": "test@example.com",
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
            "csrf_token": token
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    user = db.session.execute(
        db.select(User).where(User.username == "testuser")
    ).scalar_one_or_none()

    assert user is not None
    assert user.email == "test@example.com"
    assert user.check_password("SecurePass123")


def test_duplicate_username_registration(client):
    token = get_csrf_token(client, "/auth/register")

    client.post(
        "/auth/register",
        data={
            "username": "testuser",
            "email": "test@example.com",
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
            "csrf_token": token
        }
    )

    response = client.post(
        "/auth/register",
        data={
            "username": "testuser",
            "email": "another@example.com",
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
            "csrf_token": token
        }
    )

    assert response.status_code == 200

    assert b"Username or email is already registered." in response.data


def test_successful_login(client):
    token = get_csrf_token(client, "/auth/register")

    client.post(
        "/auth/register",
        data={
            "username": "testuser",
            "email": "test@example.com",
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
            "csrf_token": token
        }
    )

    token = get_csrf_token(client, "/auth/login")

    response = client.post(
        "/auth/login",
        data={
            "username": "testuser",
            "password": "SecurePass123",
            "csrf_token": token
        }
    )

    assert response.status_code == 302
    assert response.location.endswith("/")

    with client.session_transaction() as session:
        assert session.get("_user_id") is not None


def test_invalid_login(client):
    token = get_csrf_token(client, "/auth/login")

    response = client.post(
        "/auth/login",
        data={
            "username": "nonexistent",
            "password": "WrongPassword123",
            "csrf_token": token
        }
    )

    assert response.status_code == 200
    assert b"Invalid username or password." in response.data


def test_logout(client):
    token = get_csrf_token(client, "/auth/register")

    client.post(
        "/auth/register",
        data={
            "username": "testuser",
            "email": "test@example.com",
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
            "csrf_token": token
        }
    )

    token = get_csrf_token(client, "/auth/login")

    client.post(
        "/auth/login",
        data={
            "username": "testuser",
            "password": "SecurePass123",
            "csrf_token": token
        }
    )

    with client.session_transaction() as session:
        assert session.get("_user_id") is not None

    response = client.post(
        "/auth/logout",
        data={"csrf_token": token}
    )

    assert response.status_code == 302

    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_csrf_protection(client):
    response = client.post(
        "/auth/login",
        data={
            "username": "testuser",
            "password": "SecurePass123"
        }
    )

    assert response.status_code == 400
