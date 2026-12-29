
from flask import (
    Blueprint,
    jsonify,
    flash,
    redirect,
    render_template,
    url_for
)
from flask_login import login_required, current_user

from app.extensions import db
from app.forms import ProjectForm
from app.models import Project

main = Blueprint("main", __name__)


@main.route("/", methods=["GET"])
def home():
    return jsonify({
        "application": "SecureShip",
        "message": "Welcome to SecureShip",
        "status": "running"
    }), 200


@main.route("/api/v1/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy"
    }), 200


@main.route("/api/v1/version", methods=["GET"])
def version():
    return jsonify({
        "application": "SecureShip",
        "version": "0.1.0"
    }), 200


@main.route("/projects", methods=["GET"])
@login_required
def list_projects():
    projects = db.session.execute(
        db.select(Project)
        .where(Project.user_id == current_user.id)
        .order_by(Project.created_at.desc())
    ).scalars().all()

    return render_template(
        "projects/list.html",
        projects=projects
    )


@main.route("/projects/create", methods=["GET", "POST"])
@login_required
def create_project():
    form = ProjectForm()

    if form.validate_on_submit():
        project = Project(
            name=form.name.data.strip(),
            description=(form.description.data or "").strip() or None,
            user_id=current_user.id
        )

        db.session.add(project)
        db.session.commit()

        flash("Project created successfully.", "success")
        return redirect(url_for("main.list_projects"))

    return render_template(
        "projects/create.html",
        form=form
    )


@main.route("/projects/<int:project_id>", methods=["GET"])
@login_required
def view_project(project_id):
    project = db.session.execute(
        db.select(Project).where(
            Project.id == project_id,
            Project.user_id == current_user.id
        )
    ).scalar_one_or_none()

    if project is None:
        return jsonify({"error": "Project not found"}), 404

    return render_template(
        "projects/detail.html",
        project=project
    )


@main.route("/projects/<int:project_id>/edit", methods=["GET", "POST"])
@login_required
def edit_project(project_id):
    project = db.session.execute(
        db.select(Project).where(
            Project.id == project_id,
            Project.user_id == current_user.id
        )
    ).scalar_one_or_none()

    if project is None:
        return jsonify({"error": "Project not found"}), 404

    form = ProjectForm(obj=project)

    if form.validate_on_submit():
        project.name = form.name.data.strip()
        project.description = (
            (form.description.data or "").strip() or None
        )

        db.session.commit()

        flash("Project updated successfully.", "success")
        return redirect(
            url_for("main.view_project", project_id=project.id)
        )

    return render_template(
        "projects/edit.html",
        form=form,
        project=project
    )


@main.route("/projects/<int:project_id>/delete", methods=["POST"])
@login_required
def delete_project(project_id):
    project = db.session.execute(
        db.select(Project).where(
            Project.id == project_id,
            Project.user_id == current_user.id
        )
    ).scalar_one_or_none()

    if project is None:
        return jsonify({"error": "Project not found"}), 404

    db.session.delete(project)
    db.session.commit()

    flash("Project deleted successfully.", "success")
    return redirect(url_for("main.list_projects"))
