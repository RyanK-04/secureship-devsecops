from dotenv import load_dotenv

load_dotenv()

from flask import Flask
from app.config import Config
from app.extensions import (
    db,
    migrate,
    login_manager,
    csrf,
    limiter,
    jwt,
)


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError("DATABASE_URL environment variable is not configured")

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY environment variable is not configured")

    if not app.config.get("JWT_SECRET_KEY"):
        raise RuntimeError("JWT_SECRET_KEY environment variable is not configured")

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    jwt.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "info"

    from app.routes import main
    from app.auth import auth
    from app.api.auth import api_auth
    from app.api.projects import api_projects
    from app.api.tasks import api_tasks

    csrf.exempt(api_auth)
    csrf.exempt(api_projects)
    csrf.exempt(api_tasks)

    app.register_blueprint(main)
    app.register_blueprint(auth)
    app.register_blueprint(api_auth)
    app.register_blueprint(api_projects)
    app.register_blueprint(api_tasks)

    from app import models
    from app.api import check_if_token_revoked

    return app
