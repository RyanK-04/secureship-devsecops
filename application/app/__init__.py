from dotenv import load_dotenv

load_dotenv()

from flask import Flask

from app.config import Config
from app.extensions import (
    db,
    migrate,
    login_manager,
    csrf,
    limiter
)


def create_app(config_class=Config):
    app = Flask(__name__)

    app.config.from_object(config_class)

    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError("DATABASE_URL environment variable is not configured")

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY environment variable is not configured")

    db.init_app(app)
    migrate.init_app(app, db)

    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "info"

    from app.routes import main
    from app.auth import auth

    app.register_blueprint(main)
    app.register_blueprint(auth)

    from app import models

    return app
