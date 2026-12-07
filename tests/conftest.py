import os
import tempfile
from pathlib import Path

import pytest

_test_root = tempfile.TemporaryDirectory(prefix="talentbridge-tests-")
_test_root_path = Path(_test_root.name)
os.environ["DATABASE_PATH"] = str(_test_root_path / "import.sqlite")
os.environ["APP_STORAGE_DIR"] = str(_test_root_path / "storage")
os.environ["JWT_SECRET_KEY"] = "test-only-signing-key-with-at-least-32-characters"
os.environ["GOOGLE_API_KEY"] = "test-only-key-not-used-by-unit-tests"

import api
import database


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "recruitment.sqlite")
    storage_dir = tmp_path / "storage"
    monkeypatch.setattr(api, "STORAGE_DIR", storage_dir)
    monkeypatch.setattr(api, "CV_DIR", storage_dir / "cvs")
    monkeypatch.setattr(api, "DOCUMENT_DIR", storage_dir / "documents")
    api.CV_DIR.mkdir(parents=True)
    api.DOCUMENT_DIR.mkdir(parents=True)
    database.init_db()


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    with TestClient(api.app) as test_client:
        yield test_client


@pytest.fixture
def candidate_token():
    user_id = database.create_user(
        "Candidate Example",
        "candidate@example.test",
        "unused-test-password-hash",
        role="candidate",
    )
    return user_id, api.create_access_token(user_id, "candidate")


@pytest.fixture
def admin_token():
    user_id = database.create_user(
        "Recruiter Example",
        "recruiter@example.test",
        "unused-test-password-hash",
        role="admin",
    )
    return user_id, api.create_access_token(user_id, "admin")
