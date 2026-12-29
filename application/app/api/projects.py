from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import Project


api_projects = Blueprint(
    "api_projects",
    __name__,
    url_prefix="/api/v1/projects"
)


def get_owned_project(project_id, user_id):
    """Return a project only if it belongs to the authenticated user."""
    return db.session.execute(
        select(Project).where(
            Project.id == project_id,
            Project.user_id == user_id
        )
    ).scalar_one_or_none()


def serialize_project(project):
    """Convert a project into a JSON-compatible dictionary."""
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "user_id": project.user_id,
        "created_at": (
            project.created_at.isoformat()
            if project.created_at
            else None
        )
    }


@api_projects.route("", methods=["GET"])
@jwt_required()
def list_projects():
    """List projects belonging to the authenticated user."""
    user_id = int(get_jwt_identity())

    projects = db.session.execute(
        select(Project)
        .where(Project.user_id == user_id)
        .order_by(Project.id)
    ).scalars().all()

    return jsonify(
        projects=[serialize_project(project) for project in projects]
    ), 200


@api_projects.route("", methods=["POST"])
@jwt_required()
def create_project():
    """Create a project for the authenticated user."""
    if not request.is_json:
        return jsonify(
            error="Content-Type must be application/json"
        ), 415

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="Invalid JSON request body"), 400

    if set(data) != {"name", "description"}:
        return jsonify(
            error="Provide exactly name and description"
        ), 400

    name = data["name"]
    description = data["description"]

    if (
        not isinstance(name, str)
        or not name.strip()
        or len(name.strip()) > 120
    ):
        return jsonify(error="Invalid project name"), 400

    if (
        description is not None
        and (
            not isinstance(description, str)
            or len(description) > 10000
        )
    ):
        return jsonify(error="Invalid project description"), 400

    project = Project(
        name=name.strip(),
        description=description,
        user_id=int(get_jwt_identity())
    )

    try:
        db.session.add(project)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(error="Could not create project"), 500

    return jsonify(
        message="Project created successfully",
        project=serialize_project(project)
    ), 201


@api_projects.route("/<int:project_id>", methods=["GET"])
@jwt_required()
def get_project(project_id):
    """Retrieve an owned project."""
    user_id = int(get_jwt_identity())

    project = get_owned_project(project_id, user_id)

    if project is None:
        return jsonify(error="Project not found"), 404

    return jsonify(
        project=serialize_project(project)
    ), 200


@api_projects.route("/<int:project_id>", methods=["PUT"])
@jwt_required()
def update_project(project_id):
    """Update an owned project."""
    user_id = int(get_jwt_identity())

    project = get_owned_project(project_id, user_id)

    if project is None:
        return jsonify(error="Project not found"), 404

    if not request.is_json:
        return jsonify(
            error="Content-Type must be application/json"
        ), 415

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="Invalid JSON request body"), 400

    if not data or not set(data).issubset({"name", "description"}):
        return jsonify(error="Invalid project fields"), 400

    if "name" in data:
        name = data["name"]

        if (
            not isinstance(name, str)
            or not name.strip()
            or len(name.strip()) > 120
        ):
            return jsonify(error="Invalid project name"), 400

        project.name = name.strip()

    if "description" in data:
        description = data["description"]

        if (
            description is not None
            and (
                not isinstance(description, str)
                or len(description) > 10000
            )
        ):
            return jsonify(error="Invalid project description"), 400

        project.description = description

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(error="Could not update project"), 500

    return jsonify(
        message="Project updated successfully",
        project=serialize_project(project)
    ), 200


@api_projects.route("/<int:project_id>", methods=["DELETE"])
@jwt_required()
def delete_project(project_id):
    """Delete an owned project."""
    user_id = int(get_jwt_identity())

    project = get_owned_project(project_id, user_id)

    if project is None:
        return jsonify(error="Project not found"), 404

    try:
        db.session.delete(project)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(error="Could not delete project"), 500

    return jsonify(
        message="Project deleted successfully"
    ), 200
