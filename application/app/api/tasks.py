from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import Project, Task


api_tasks = Blueprint(
    "api_tasks",
    __name__,
    url_prefix="/api/v1/tasks"
)


VALID_STATUSES = {"todo", "in_progress", "done"}


def get_owned_task(task_id, user_id):
    """Return a task only if its project belongs to the user."""
    return db.session.execute(
        select(Task)
        .join(Project, Task.project_id == Project.id)
        .where(
            Task.id == task_id,
            Project.user_id == user_id
        )
    ).scalar_one_or_none()



def serialize_task(task):
    """Convert a task into a JSON-compatible dictionary."""
    due_date = task.due_date

    if due_date is not None:
        if due_date.tzinfo is None:
            due_date = due_date.replace(tzinfo=timezone.utc)

        due_date = due_date.astimezone(timezone.utc)

    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "status": task.status,
        "due_date": (
            due_date.isoformat()
            if due_date
            else None
        ),
        "project_id": task.project_id,
        "created_at": (
            task.created_at.isoformat()
            if task.created_at
            else None
        )
    }


def parse_due_date(value):
    """Validate and parse an ISO 8601 due date."""
    if value is None:
        return None

    if not isinstance(value, str) or not value.strip():
        raise ValueError("Invalid due date")

    try:
        parsed_date = datetime.fromisoformat(
            value.strip().replace("Z", "+00:00")
        )
    except ValueError:
        raise ValueError("Invalid due date")

    if parsed_date.tzinfo is None:
        parsed_date = parsed_date.replace(tzinfo=timezone.utc)

    return parsed_date


@api_tasks.route("", methods=["GET"])
@jwt_required()
def list_tasks():
    """List tasks belonging to the authenticated user."""
    user_id = int(get_jwt_identity())

    tasks = db.session.execute(
        select(Task)
        .join(Project, Task.project_id == Project.id)
        .where(Project.user_id == user_id)
        .order_by(Task.id)
    ).scalars().all()

    return jsonify(
        tasks=[serialize_task(task) for task in tasks]
    ), 200


@api_tasks.route("", methods=["POST"])
@jwt_required()
def create_task():
    """Create a task inside a project owned by the user."""
    if not request.is_json:
        return jsonify(
            error="Content-Type must be application/json"
        ), 415

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="Invalid JSON request body"), 400

    required_fields = {"title", "project_id"}
    allowed_fields = {
        "title",
        "description",
        "status",
        "due_date",
        "project_id"
    }

    if not required_fields.issubset(data):
        return jsonify(
            error="Provide title and project_id"
        ), 400

    if not set(data).issubset(allowed_fields):
        return jsonify(error="Unexpected task fields"), 400

    title = data["title"]
    description = data.get("description")
    status = data.get("status", "todo")
    project_id = data["project_id"]

    if (
        not isinstance(title, str)
        or not title.strip()
        or len(title.strip()) > 150
    ):
        return jsonify(error="Invalid task title"), 400

    if (
        description is not None
        and (
            not isinstance(description, str)
            or len(description) > 10000
        )
    ):
        return jsonify(error="Invalid task description"), 400

    if not isinstance(status, str) or status not in VALID_STATUSES:
        return jsonify(error="Invalid task status"), 400

    if (
        isinstance(project_id, bool)
        or not isinstance(project_id, int)
        or project_id <= 0
    ):
        return jsonify(error="Invalid project ID"), 400

    user_id = int(get_jwt_identity())

    project = db.session.execute(
        select(Project).where(
            Project.id == project_id,
            Project.user_id == user_id
        )
    ).scalar_one_or_none()

    if project is None:
        return jsonify(error="Project not found"), 404

    try:
        due_date = parse_due_date(data.get("due_date"))
    except ValueError:
        return jsonify(error="Invalid due date"), 400

    task = Task(
        title=title.strip(),
        description=description,
        status=status,
        due_date=due_date,
        project_id=project.id
    )

    try:
        db.session.add(task)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(error="Could not create task"), 500

    return jsonify(
        message="Task created successfully",
        task=serialize_task(task)
    ), 201


@api_tasks.route("/<int:task_id>", methods=["GET"])
@jwt_required()
def get_task(task_id):
    """Retrieve a task belonging to the authenticated user."""
    user_id = int(get_jwt_identity())

    task = get_owned_task(task_id, user_id)

    if task is None:
        return jsonify(error="Task not found"), 404

    return jsonify(
        task=serialize_task(task)
    ), 200


@api_tasks.route("/<int:task_id>", methods=["PUT"])
@jwt_required()
def update_task(task_id):
    """Update a task belonging to the authenticated user."""
    user_id = int(get_jwt_identity())

    task = get_owned_task(task_id, user_id)

    if task is None:
        return jsonify(error="Task not found"), 404

    if not request.is_json:
        return jsonify(
            error="Content-Type must be application/json"
        ), 415

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="Invalid JSON request body"), 400

    allowed_fields = {
        "title",
        "description",
        "status",
        "due_date"
    }

    if not data or not set(data).issubset(allowed_fields):
        return jsonify(error="Invalid task fields"), 400

    if "title" in data:
        title = data["title"]

        if (
            not isinstance(title, str)
            or not title.strip()
            or len(title.strip()) > 150
        ):
            return jsonify(error="Invalid task title"), 400

        task.title = title.strip()

    if "description" in data:
        description = data["description"]

        if (
            description is not None
            and (
                not isinstance(description, str)
                or len(description) > 10000
            )
        ):
            return jsonify(error="Invalid task description"), 400

        task.description = description

    if "status" in data:
        status = data["status"]

        if not isinstance(status, str) or status not in VALID_STATUSES:
            return jsonify(error="Invalid task status"), 400

        task.status = status

    if "due_date" in data:
        try:
            task.due_date = parse_due_date(data["due_date"])
        except ValueError:
            return jsonify(error="Invalid due date"), 400

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(error="Could not update task"), 500

    return jsonify(
        message="Task updated successfully",
        task=serialize_task(task)
    ), 200


@api_tasks.route("/<int:task_id>", methods=["DELETE"])
@jwt_required()
def delete_task(task_id):
    """Delete a task belonging to the authenticated user."""
    user_id = int(get_jwt_identity())

    task = get_owned_task(task_id, user_id)

    if task is None:
        return jsonify(error="Task not found"), 404

    try:
        db.session.delete(task)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(error="Could not delete task"), 500

    return jsonify(
        message="Task deleted successfully"
    ), 200
