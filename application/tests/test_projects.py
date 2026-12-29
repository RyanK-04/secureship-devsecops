
import re

import pytest

from app.extensions import db
from app.models import User, Project, Task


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


def create_user(username, email):
    user = User(username=username, email=email)
    user.set_password("SecurePass123")
    db.session.add(user)
    db.session.commit()
    return user


def login_user(client, username):
    token = get_csrf_token(client, "/auth/login")

    response = client.post(
        "/auth/login",
        data={
            "username": username,
            "password": "SecurePass123",
            "csrf_token": token
        }
    )

    assert response.status_code == 302


def test_unauthenticated_user_cannot_access_projects(client):
    protected_urls = [
        "/projects",
        "/projects/create",
        "/projects/1",
        "/projects/1/edit"
    ]

    for url in protected_urls:
        response = client.get(url)
        assert response.status_code == 302
        assert "/auth/login" in response.location


def test_user_can_create_project(app, client):
    user = create_user("projectowner", "owner@example.com")
    login_user(client, user.username)

    token = get_csrf_token(client, "/projects/create")

    response = client.post(
        "/projects/create",
        data={
            "name": "SecureShip Project",
            "description": "My first project",
            "csrf_token": token
        }
    )

    assert response.status_code == 302

    project = db.session.execute(
        db.select(Project).where(
            Project.name == "SecureShip Project"
        )
    ).scalar_one()

    assert project.user_id == user.id
    assert project.description == "My first project"


def test_user_can_list_own_projects(app, client):
    owner = create_user("owner1", "owner1@example.com")
    other_user = create_user("owner2", "owner2@example.com")

    own_project = Project(
        name="My Private Project",
        user_id=owner.id
    )

    other_project = Project(
        name="Someone Else's Project",
        user_id=other_user.id
    )

    db.session.add_all([own_project, other_project])
    db.session.commit()

    login_user(client, owner.username)

    response = client.get("/projects")

    assert response.status_code == 200
    assert b"My Private Project" in response.data
    assert b"Someone Else's Project" not in response.data


def test_user_cannot_view_another_users_project(app, client):
    owner = create_user("owner3", "owner3@example.com")
    attacker = create_user("attacker", "attacker@example.com")

    project = Project(
        name="Private Project",
        user_id=owner.id
    )

    db.session.add(project)
    db.session.commit()

    login_user(client, attacker.username)

    response = client.get(
        f"/projects/{project.id}"
    )

    assert response.status_code == 404


def test_user_cannot_edit_another_users_project(app, client):
    owner = create_user("owner4", "owner4@example.com")
    attacker = create_user("attacker2", "attacker2@example.com")

    project = Project(
        name="Original Project",
        user_id=owner.id
    )

    db.session.add(project)
    db.session.commit()

    login_user(client, attacker.username)

    response = client.get(
        f"/projects/{project.id}/edit"
    )

    assert response.status_code == 404

    token = get_csrf_token(client, "/projects")

    response = client.post(
        f"/projects/{project.id}/edit",
        data={
            "name": "Modified Project",
            "description": "Unauthorized change",
            "csrf_token": token
        }
    )

    assert response.status_code == 404

    db.session.refresh(project)
    assert project.name == "Original Project"


def test_user_cannot_delete_another_users_project(app, client):
    owner = create_user("owner5", "owner5@example.com")
    attacker = create_user("attacker3", "attacker3@example.com")

    project = Project(
        name="Protected Project",
        user_id=owner.id
    )

    db.session.add(project)
    db.session.commit()

    project_id = project.id

    login_user(client, attacker.username)

    token = get_csrf_token(client, "/projects")

    response = client.post(
        f"/projects/{project_id}/delete",
        data={"csrf_token": token}
    )

    assert response.status_code == 404

    remaining_project = db.session.get(Project, project_id)
    assert remaining_project is not None


def test_invalid_project_name_is_rejected(app, client):
    user = create_user("projectuser", "projectuser@example.com")
    login_user(client, user.username)

    token = get_csrf_token(client, "/projects/create")

    response = client.post(
        "/projects/create",
        data={
            "name": "AB",
            "description": "Invalid short name",
            "csrf_token": token
        }
    )

    assert response.status_code == 200

    project = db.session.execute(
        db.select(Project).where(
            Project.user_id == user.id
        )
    ).scalar_one_or_none()

    assert project is None


def test_deleting_project_also_deletes_its_tasks(app, client):
    user = create_user("taskowner", "taskowner@example.com")

    project = Project(
        name="Project With Tasks",
        user_id=user.id
    )

    db.session.add(project)
    db.session.commit()

    task = Task(
        title="Test Task",
        project_id=project.id
    )

    db.session.add(task)
    db.session.commit()

    project_id = project.id
    task_id = task.id

    login_user(client, user.username)

    token = get_csrf_token(
        client,
        f"/projects/{project_id}"
    )

    response = client.post(
        f"/projects/{project_id}/delete",
        data={"csrf_token": token}
    )

    assert response.status_code == 302

    assert db.session.get(Project, project_id) is None
    assert db.session.get(Task, task_id) is None
