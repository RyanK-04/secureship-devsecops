import pytest

from flask import jsonify
from flask_jwt_extended import get_jwt_identity, jwt_required
from sqlalchemy.engine import make_url

from app import create_app
from app.config import Config
from app.extensions import db
from app.models import User


class TestConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = True
    WTF_CSRF_CHECK_DEFAULT = True
    WTF_CSRF_TIME_LIMIT = None
    JWT_SECRET_KEY = "test-only-jwt-signing-key-not-for-production"

    SQLALCHEMY_DATABASE_URI = (
        make_url(Config.SQLALCHEMY_DATABASE_URI)
        .set(database="secureship_test_db")
        .render_as_string(hide_password=False)
    )


@pytest.fixture
def app():
    test_url = make_url(TestConfig.SQLALCHEMY_DATABASE_URI)

    if test_url.database != "secureship_test_db":
        raise RuntimeError(
            "Refusing to run tests against a non-test database"
        )

    application = create_app(TestConfig)

    # Test-only endpoint for verifying JWT authentication.
    @jwt_required()
    def protected_test_endpoint():
        return jsonify(
            identity=get_jwt_identity()
        ), 200

    application.add_url_rule(
        "/_test/protected",
        endpoint="protected_test_endpoint",
        view_func=protected_test_endpoint,
        methods=["GET"]
    )

    with application.app_context():
        db.create_all()

        yield application

        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def api_user(app):
    """Create a user for API authentication tests."""
    with app.app_context():
        user = User(
            username="apiuser",
            email="api@example.com"
        )
        user.set_password("SecurePass123")

        db.session.add(user)
        db.session.commit()

        return user.id
