"""Shared pytest fixtures for isolated Kanban application testing"""

import inspect
import os
import sys
import pytest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import main  # noqa: E402
from database import db  # noqa: E402


@pytest.fixture
def app(tmp_path, monkeypatch):
    """Create a fresh Flask app instance backed by an isolated SQLite database"""
    sig = inspect.signature(main.create_app)

    if 'test_config' in sig.parameters:
        flask_app = main.create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        })
    else:
        orig_flask = main.Flask
        monkeypatch.setattr(
            main,
            'Flask',
            lambda name, **kwargs: orig_flask(
                name, instance_path=str(tmp_path), **kwargs
            ),
        )
        flask_app = main.create_app()
        flask_app.config['TESTING'] = True

    yield flask_app

    with flask_app.app_context():
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture
def client(app):
    """Return a Flask test client"""
    return app.test_client()
