
import pytest

from app.extensions import db
from app.models import Project, User


@pytest.fixture
def second_api_user(app):
    """Create a second user to test project ownership."""
    with app.app_context():
        user = User(
            username="seconduser",
            email="second@example.com"
        )
        user.set_password("SecurePass456")

        db.session.add(user)
        db.session.commit()

        return user.id


def get_access_token(client, username, password):
    """Authenticate a user and return their access token."""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": username,
            "password": password
        }
    )

    assert response.status_code == 200

    return response.get_json()["access_token"]


def test_create_project(client, api_user):
    token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    response = client.post(
        "/api/v1/projects",
        json={
            "name": "SecureShip API Project",
            "description": "Testing project creation"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 201

    data = response.get_json()["project"]

    assert data["name"] == "SecureShip API Project"
    assert data["description"] == "Testing project creation"
    assert data["user_id"] == api_user


def test_list_projects(client, api_user):
    token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    response = client.post(
        "/api/v1/projects",
        json={
            "name": "Project One",
            "description": "First project"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 201

    response = client.get(
        "/api/v1/projects",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200

    projects = response.get_json()["projects"]

    assert len(projects) == 1
    assert projects[0]["name"] == "Project One"
    assert projects[0]["user_id"] == api_user


def test_get_project(client, api_user):
    token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    create_response = client.post(
        "/api/v1/projects",
        json={
            "name": "Project Details",
            "description": "Project retrieval test"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    project_id = create_response.get_json()["project"]["id"]

    response = client.get(
        f"/api/v1/projects/{project_id}",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert response.get_json()["project"]["name"] == "Project Details"


def test_update_project(client, api_user):
    token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    create_response = client.post(
        "/api/v1/projects",
        json={
            "name": "Original Name",
            "description": "Original description"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    project_id = create_response.get_json()["project"]["id"]

    response = client.put(
        f"/api/v1/projects/{project_id}",
        json={
            "name": "Updated Name",
            "description": "Updated description"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200

    updated_project = response.get_json()["project"]

    assert updated_project["name"] == "Updated Name"
    assert updated_project["description"] == "Updated description"


def test_delete_project(client, api_user):
    token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    create_response = client.post(
        "/api/v1/projects",
        json={
            "name": "Project to Delete",
            "description": "Deletion test"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    project_id = create_response.get_json()["project"]["id"]

    response = client.delete(
        f"/api/v1/projects/{project_id}",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200

    get_response = client.get(
        f"/api/v1/projects/{project_id}",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert get_response.status_code == 404


def test_user_cannot_access_another_users_project(
    client, api_user, second_api_user
):
    first_token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    second_token = get_access_token(
        client, "seconduser", "SecurePass456"
    )

    create_response = client.post(
        "/api/v1/projects",
        json={
            "name": "Private Project",
            "description": "Owned by first user"
        },
        headers={
            "Authorization": f"Bearer {first_token}"
        }
    )

    project_id = create_response.get_json()["project"]["id"]

    response = client.get(
        f"/api/v1/projects/{project_id}",
        headers={
            "Authorization": f"Bearer {second_token}"
        }
    )

    assert response.status_code == 404


def test_user_cannot_update_another_users_project(
    client, api_user, second_api_user
):
    first_token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    second_token = get_access_token(
        client, "seconduser", "SecurePass456"
    )

    create_response = client.post(
        "/api/v1/projects",
        json={
            "name": "Protected Project",
            "description": "Original description"
        },
        headers={
            "Authorization": f"Bearer {first_token}"
        }
    )

    project_id = create_response.get_json()["project"]["id"]

    response = client.put(
        f"/api/v1/projects/{project_id}",
        json={"name": "Unauthorized Modification"},
        headers={
            "Authorization": f"Bearer {second_token}"
        }
    )

    assert response.status_code == 404


def test_user_cannot_delete_another_users_project(
    client, api_user, second_api_user
):
    first_token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    second_token = get_access_token(
        client, "seconduser", "SecurePass456"
    )

    create_response = client.post(
        "/api/v1/projects",
        json={
            "name": "Protected Project",
            "description": "Deletion protection test"
        },
        headers={
            "Authorization": f"Bearer {first_token}"
        }
    )

    project_id = create_response.get_json()["project"]["id"]

    response = client.delete(
        f"/api/v1/projects/{project_id}",
        headers={
            "Authorization": f"Bearer {second_token}"
        }
    )

    assert response.status_code == 404


def test_user_only_sees_their_own_projects(
    client, api_user, second_api_user
):
    first_token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    second_token = get_access_token(
        client, "seconduser", "SecurePass456"
    )

    client.post(
        "/api/v1/projects",
        json={
            "name": "First User Project",
            "description": "Private"
        },
        headers={
            "Authorization": f"Bearer {first_token}"
        }
    )

    client.post(
        "/api/v1/projects",
        json={
            "name": "Second User Project",
            "description": "Private"
        },
        headers={
            "Authorization": f"Bearer {second_token}"
        }
    )

    response = client.get(
        "/api/v1/projects",
        headers={
            "Authorization": f"Bearer {first_token}"
        }
    )

    assert response.status_code == 200

    projects = response.get_json()["projects"]

    assert len(projects) == 1
    assert projects[0]["name"] == "First User Project"
    assert projects[0]["user_id"] == api_user
