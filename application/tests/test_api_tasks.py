
import pytest

from app.extensions import db
from app.models import Project, Task, User


@pytest.fixture
def second_api_user(app):
    """Create a second user to test task ownership."""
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


def create_project(client, token, name="Task API Project"):
    """Create a project and return its ID."""
    response = client.post(
        "/api/v1/projects",
        json={
            "name": name,
            "description": "Project for task API testing"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 201

    return response.get_json()["project"]["id"]


def create_task(client, token, project_id, title="API Test Task"):
    """Create a task and return its ID."""
    response = client.post(
        "/api/v1/tasks",
        json={
            "title": title,
            "description": "Task API test description",
            "status": "todo",
            "project_id": project_id
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 201

    return response.get_json()["task"]["id"]


def test_create_task(client, api_user):
    token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    project_id = create_project(client, token)

    response = client.post(
        "/api/v1/tasks",
        json={
            "title": "Secure API Task",
            "description": "Testing task creation",
            "status": "todo",
            "project_id": project_id,
            "due_date": "2027-01-15T12:00:00+00:00"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 201

    task = response.get_json()["task"]

    assert task["title"] == "Secure API Task"
    assert task["description"] == "Testing task creation"
    assert task["status"] == "todo"
    assert task["project_id"] == project_id
    assert task["due_date"] == "2027-01-15T12:00:00+00:00"


def test_list_tasks(client, api_user):
    token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    project_id = create_project(client, token)

    create_task(
        client, token, project_id, "First Task"
    )

    create_task(
        client, token, project_id, "Second Task"
    )

    response = client.get(
        "/api/v1/tasks",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200

    tasks = response.get_json()["tasks"]

    assert len(tasks) == 2
    assert tasks[0]["title"] == "First Task"
    assert tasks[1]["title"] == "Second Task"


def test_get_task(client, api_user):
    token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    project_id = create_project(client, token)

    task_id = create_task(
        client, token, project_id, "Task Details"
    )

    response = client.get(
        f"/api/v1/tasks/{task_id}",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert response.get_json()["task"]["title"] == "Task Details"


def test_update_task(client, api_user):
    token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    project_id = create_project(client, token)

    task_id = create_task(
        client, token, project_id, "Original Task"
    )

    response = client.put(
        f"/api/v1/tasks/{task_id}",
        json={
            "title": "Updated Task",
            "description": "Updated description",
            "status": "in_progress"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200

    task = response.get_json()["task"]

    assert task["title"] == "Updated Task"
    assert task["description"] == "Updated description"
    assert task["status"] == "in_progress"


def test_delete_task(client, api_user):
    token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    project_id = create_project(client, token)

    task_id = create_task(
        client, token, project_id, "Task to Delete"
    )

    response = client.delete(
        f"/api/v1/tasks/{task_id}",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200

    get_response = client.get(
        f"/api/v1/tasks/{task_id}",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert get_response.status_code == 404


def test_user_cannot_access_another_users_task(
    client, api_user, second_api_user
):
    first_token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    second_token = get_access_token(
        client, "seconduser", "SecurePass456"
    )

    project_id = create_project(client, first_token)

    task_id = create_task(
        client, first_token, project_id, "Private Task"
    )

    response = client.get(
        f"/api/v1/tasks/{task_id}",
        headers={
            "Authorization": f"Bearer {second_token}"
        }
    )

    assert response.status_code == 404


def test_user_cannot_update_another_users_task(
    client, api_user, second_api_user
):
    first_token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    second_token = get_access_token(
        client, "seconduser", "SecurePass456"
    )

    project_id = create_project(client, first_token)

    task_id = create_task(
        client, first_token, project_id, "Protected Task"
    )

    response = client.put(
        f"/api/v1/tasks/{task_id}",
        json={"title": "Unauthorized Modification"},
        headers={
            "Authorization": f"Bearer {second_token}"
        }
    )

    assert response.status_code == 404


def test_user_cannot_delete_another_users_task(
    client, api_user, second_api_user
):
    first_token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    second_token = get_access_token(
        client, "seconduser", "SecurePass456"
    )

    project_id = create_project(client, first_token)

    task_id = create_task(
        client, first_token, project_id, "Protected Task"
    )

    response = client.delete(
        f"/api/v1/tasks/{task_id}",
        headers={
            "Authorization": f"Bearer {second_token}"
        }
    )

    assert response.status_code == 404


def test_user_cannot_create_task_in_another_users_project(
    client, api_user, second_api_user
):
    first_token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    second_token = get_access_token(
        client, "seconduser", "SecurePass456"
    )

    project_id = create_project(client, first_token)

    response = client.post(
        "/api/v1/tasks",
        json={
            "title": "Unauthorized Task",
            "project_id": project_id
        },
        headers={
            "Authorization": f"Bearer {second_token}"
        }
    )

    assert response.status_code == 404


def test_user_only_sees_their_own_tasks(
    client, api_user, second_api_user
):
    first_token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    second_token = get_access_token(
        client, "seconduser", "SecurePass456"
    )

    first_project_id = create_project(
        client, first_token, "First User Project"
    )

    second_project_id = create_project(
        client, second_token, "Second User Project"
    )

    create_task(
        client, first_token, first_project_id, "First User Task"
    )

    create_task(
        client, second_token, second_project_id, "Second User Task"
    )

    response = client.get(
        "/api/v1/tasks",
        headers={
            "Authorization": f"Bearer {first_token}"
        }
    )

    assert response.status_code == 200

    tasks = response.get_json()["tasks"]

    assert len(tasks) == 1
    assert tasks[0]["title"] == "First User Task"
    assert tasks[0]["project_id"] == first_project_id


def test_create_task_rejects_invalid_status(client, api_user):
    token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    project_id = create_project(client, token)

    response = client.post(
        "/api/v1/tasks",
        json={
            "title": "Invalid Status Task",
            "project_id": project_id,
            "status": "unauthorized_status"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 400


def test_create_task_rejects_invalid_due_date(client, api_user):
    token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    project_id = create_project(client, token)

    response = client.post(
        "/api/v1/tasks",
        json={
            "title": "Invalid Date Task",
            "project_id": project_id,
            "due_date": "not-a-date"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 400


def test_create_task_rejects_missing_title(client, api_user):
    token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    project_id = create_project(client, token)

    response = client.post(
        "/api/v1/tasks",
        json={
            "project_id": project_id
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 400


def test_create_task_rejects_unexpected_fields(client, api_user):
    token = get_access_token(
        client, "apiuser", "SecurePass123"
    )

    project_id = create_project(client, token)

    response = client.post(
        "/api/v1/tasks",
        json={
            "title": "Unexpected Field Task",
            "project_id": project_id,
            "is_admin": True
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 400


def test_task_endpoint_requires_authentication(client):
    response = client.get("/api/v1/tasks")

    assert response.status_code == 401
