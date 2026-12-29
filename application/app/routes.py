
from datetime import datetime, time, timezone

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
from app.forms import ProjectForm, TaskForm
from app.models import Project, Task

main = Blueprint("main", __name__)


def get_owned_project(project_id):
    return db.session.execute(
        db.select(Project).where(
            Project.id == project_id,
            Project.user_id == current_user.id
        )
    ).scalar_one_or_none()


def get_owned_task(task_id):
    return db.session.execute(
        db.select(Task)
        .join(Project)
        .where(
            Task.id == task_id,
            Project.user_id == current_user.id
        )
    ).scalar_one_or_none()


def task_due_datetime(due_date):
    if due_date is None:
        return None

    return datetime.combine(
        due_date,
        time.min,
        tzinfo=timezone.utc
    )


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
    project = get_owned_project(project_id)

    if project is None:
        return jsonify({"error": "Project not found"}), 404

    return render_template(
        "projects/detail.html",
        project=project
    )


@main.route("/projects/<int:project_id>/edit", methods=["GET", "POST"])
@login_required
def edit_project(project_id):
    project = get_owned_project(project_id)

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
    project = get_owned_project(project_id)

    if project is None:
        return jsonify({"error": "Project not found"}), 404

    db.session.delete(project)
    db.session.commit()

    flash("Project deleted successfully.", "success")
    return redirect(url_for("main.list_projects"))


@main.route("/projects/<int:project_id>/tasks", methods=["GET"])
@login_required
def list_tasks(project_id):
    project = get_owned_project(project_id)

    if project is None:
        return jsonify({"error": "Project not found"}), 404

    tasks = db.session.execute(
        db.select(Task)
        .where(Task.project_id == project.id)
        .order_by(Task.created_at.desc())
    ).scalars().all()

    return render_template(
        "tasks/list.html",
        project=project,
        tasks=tasks
    )


@main.route(
    "/projects/<int:project_id>/tasks/create",
    methods=["GET", "POST"]
)
@login_required
def create_task(project_id):
    project = get_owned_project(project_id)

    if project is None:
        return jsonify({"error": "Project not found"}), 404

    form = TaskForm()

    if form.validate_on_submit():
        task = Task(
            title=form.title.data.strip(),
            description=(form.description.data or "").strip() or None,
            status=form.status.data,
            due_date=task_due_datetime(form.due_date.data),
            project_id=project.id
        )

        db.session.add(task)
        db.session.commit()

        flash("Task created successfully.", "success")
        return redirect(
            url_for("main.list_tasks", project_id=project.id)
        )

    return render_template(
        "tasks/create.html",
        form=form,
        project=project
    )


@main.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
@login_required
def edit_task(task_id):
    task = get_owned_task(task_id)

    if task is None:
        return jsonify({"error": "Task not found"}), 404

    form = TaskForm(obj=task)

    if task.due_date and not form.is_submitted():
        form.due_date.data = task.due_date.date()

    if form.validate_on_submit():
        task.title = form.title.data.strip()
        task.description = (
            (form.description.data or "").strip() or None
        )
        task.status = form.status.data
        task.due_date = task_due_datetime(form.due_date.data)

        db.session.commit()

        flash("Task updated successfully.", "success")
        return redirect(
            url_for(
                "main.list_tasks",
                project_id=task.project_id
            )
        )

    return render_template(
        "tasks/edit.html",
        form=form,
        task=task
    )


@main.route("/tasks/<int:task_id>/delete", methods=["POST"])
@login_required
def delete_task(task_id):
    task = get_owned_task(task_id)

    if task is None:
        return jsonify({"error": "Task not found"}), 404

    project_id = task.project_id

    db.session.delete(task)
    db.session.commit()

    flash("Task deleted successfully.", "success")
    return redirect(
        url_for("main.list_tasks", project_id=project_id)
    )
