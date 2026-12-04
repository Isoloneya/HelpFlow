import pytest

from app import create_app
from app.extensions import db as _db


@pytest.fixture()
def app():
    application = create_app(
        {
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "TESTING": True,
            "JWT_SECRET_KEY": "test-only-secret-key-not-for-production",
            "STORAGE_BACKEND": "local",
            "ALLOW_DEMO_ROLE_REGISTRATION": False,
            "CRON_SECRET": None,
            "VERCEL": False,
        }
    )

    with application.app_context():
        _db.create_all()
        yield application
        _db.session.remove()
        _db.drop_all()


@pytest.fixture()
def db(app):
    return _db
