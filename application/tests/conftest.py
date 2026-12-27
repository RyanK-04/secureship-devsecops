import pytest

from sqlalchemy.engine import make_url

from app import create_app
from app.config import Config
from app.extensions import db


class TestConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = True
    WTF_CSRF_CHECK_DEFAULT = True
    WTF_CSRF_TIME_LIMIT = None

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

    with application.app_context():
        db.create_all()

        yield application

        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()
