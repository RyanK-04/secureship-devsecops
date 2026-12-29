
import re
from datetime import date, datetime, timezone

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


def create_project(user, name="Test Project"):
    project = Project(
        name=name,
        user_id=user.id
    )
    db.session.add(project)
    db.session.commit()
    return project


def create_task(project, title="Test Task"):
    task = Task(
        title=title,
        project_id=project.id
    )
    db.session.add(task)
    db.session.commit()
    return task


def test_unauthenticated_user_cannot_access_tasks(client):
    protected_urls = [
        "/projects/1/tasks",
        "/projects/1/tasks/create",
        "/tasks/1/edit"
    ]

    for url in protected_urls:
        response = client.get(url)
        assert response.status_code == 302
        assert "/auth/login" in response.location


def test_user_can_list_own_project_tasks(client):
    user = create_user("taskuser1", "taskuser1@example.com")
    project = create_project(user)
    task = create_task(project, "Build authentication")

    login_user(client, user.username)

    response = client.get(
        f"/projects/{project.id}/tasks"
    )

    assert response.status_code == 200
    assert b"Build authentication" in response.data


def test_user_can_create_task(client):
    user = create_user("taskuser2", "taskuser2@example.com")
    project = create_project(user)

    login_user(client, user.username)

    token = get_csrf_token(
        client,
        f"/projects/{project.id}/tasks/create"
    )

    response = client.post(
        f"/projects/{project.id}/tasks/create",
        data={
            "title": "Implement security tests",
            "description": "Test task security",
            "status": "todo",
            "due_date": "2027-01-15",
            "csrf_token": token
        }
    )

    assert response.status_code == 302

    task = db.session.execute(
        db.select(Task).where(
            Task.title == "Implement security tests"
        )
    ).scalar_one()

    assert task.project_id == project.id
    assert task.status == "todo"
    assert task.due_date.date() == date(2027, 1, 15)


def test_user_can_edit_own_task(client):
    user = create_user("taskuser3", "taskuser3@example.com")
    project = create_project(user)
    task = create_task(project)

    login_user(client, user.username)

    token = get_csrf_token(
        client,
        f"/tasks/{task.id}/edit"
    )

    response = client.post(
        f"/tasks/{task.id}/edit",
        data={
            "title": "Updated Task",
            "description": "Updated description",
            "status": "in_progress",
            "due_date": "2027-02-10",
            "csrf_token": token
        }
    )

    assert response.status_code == 302

    db.session.refresh(task)

    assert task.title == "Updated Task"
    assert task.description == "Updated description"
    assert task.status == "in_progress"
    assert task.due_date.date() == date(2027, 2, 10)


def test_user_can_delete_own_task(client):
    user = create_user("taskuser4", "taskuser4@example.com")
    project = create_project(user)
    task = create_task(project)

    task_id = task.id

    login_user(client, user.username)

    token = get_csrf_token(
        client,
        f"/projects/{project.id}/tasks"
    )

    response = client.post(
        f"/tasks/{task_id}/delete",
        data={"csrf_token": token}
    )

    assert response.status_code == 302
    assert db.session.get(Task, task_id) is None


def test_user_cannot_view_another_users_tasks(client):
    owner = create_user("taskowner1", "taskowner1@example.com")
    attacker = create_user("taskattacker1", "taskattacker1@example.com")

    project = create_project(owner)
    create_task(project, "Private task")

    login_user(client, attacker.username)

    response = client.get(
        f"/projects/{project.id}/tasks"
    )

    assert response.status_code == 404


def test_user_cannot_create_task_in_another_users_project(client):
    owner = create_user("taskowner2", "taskowner2@example.com")
    attacker = create_user("taskattacker2", "taskattacker2@example.com")

    project = create_project(owner)

    login_user(client, attacker.username)

    response = client.get(
        f"/projects/{project.id}/tasks/create"
    )

    assert response.status_code == 404

    assert db.session.execute(
        db.select(Task).where(Task.project_id == project.id)
    ).scalars().all() == []


def test_user_cannot_edit_another_users_task(client):
    owner = create_user("taskowner3", "taskowner3@example.com")
    attacker = create_user("taskattacker3", "taskattacker3@example.com")

    project = create_project(owner)
    task = create_task(project, "Original task")

    login_user(client, attacker.username)

    response = client.get(f"/tasks/{task.id}/edit")
    assert response.status_code == 404

    db.session.refresh(task)
    assert task.title == "Original task"


def test_user_cannot_delete_another_users_task(client):
    owner = create_user("taskowner4", "taskowner4@example.com")
    attacker = create_user("taskattacker4", "taskattacker4@example.com")

    project = create_project(owner)
    task = create_task(project)

    task_id = task.id

    login_user(client, attacker.username)

    token = get_csrf_token(client, "/projects")

    response = client.post(
        f"/tasks/{task_id}/delete",
        data={"csrf_token": token}
    )

    assert response.status_code == 404
    assert db.session.get(Task, task_id) is not None


def test_invalid_task_title_is_rejected(client):
    user = create_user("taskuser5", "taskuser5@example.com")
    project = create_project(user)

    login_user(client, user.username)

    token = get_csrf_token(
        client,
        f"/projects/{project.id}/tasks/create"
    )

    response = client.post(
        f"/projects/{project.id}/tasks/create",
        data={
            "title": "AB",
            "description": "Invalid task",
            "status": "todo",
            "csrf_token": token
        }
    )

    assert response.status_code == 200

    assert db.session.execute(
        db.select(Task).where(Task.project_id == project.id)
    ).scalar_one_or_none() is None


def test_invalid_task_status_is_rejected(client):
    user = create_user("taskuser6", "taskuser6@example.com")
    project = create_project(user)

    login_user(client, user.username)

    token = get_csrf_token(
        client,
        f"/projects/{project.id}/tasks/create"
    )

    response = client.post(
        f"/projects/{project.id}/tasks/create",
        data={
            "title": "Invalid status task",
            "status": "completed",
            "csrf_token": token
        }
    )

    assert response.status_code == 200

    assert db.session.execute(
        db.select(Task).where(Task.project_id == project.id)
    ).scalar_one_or_none() is None


def test_invalid_due_date_is_rejected(client):
    user = create_user("taskuser7", "taskuser7@example.com")
    project = create_project(user)

    login_user(client, user.username)

    token = get_csrf_token(
        client,
        f"/projects/{project.id}/tasks/create"
    )

    response = client.post(
        f"/projects/{project.id}/tasks/create",
        data={
            "title": "Invalid date task",
            "status": "todo",
            "due_date": "not-a-date",
            "csrf_token": token
        }
    )

    assert response.status_code == 200

    assert db.session.execute(
        db.select(Task).where(Task.project_id == project.id)
    ).scalar_one_or_none() is None


def test_task_creation_requires_csrf(client):
    user = create_user("taskuser8", "taskuser8@example.com")
    project = create_project(user)

    login_user(client, user.username)

    response = client.post(
        f"/projects/{project.id}/tasks/create",
        data={
            "title": "CSRF test task",
            "status": "todo"
        }
    )

    assert response.status_code == 400


def test_task_deletion_requires_csrf(client):
    user = create_user("taskuser9", "taskuser9@example.com")
    project = create_project(user)
    task = create_task(project)

    login_user(client, user.username)

    response = client.post(
        f"/tasks/{task.id}/delete"
    )

    assert response.status_code == 400
    assert db.session.get(Task, task.id) is not None
