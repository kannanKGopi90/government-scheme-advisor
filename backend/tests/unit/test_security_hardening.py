import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.schemas import SchemeCreateRequest
from app.core.config import Settings
from app.main import app
from app.services.admin_service import _sanitize_filename
from app.services.storage_service import StorageService


def test_storage_path_traversal_rejected(tmp_path) -> None:
    svc = StorageService()
    svc.settings = Settings(LOCAL_STORAGE_DIR=str(tmp_path))
    with pytest.raises(ValueError, match="path traversal"):
        svc._safe_local_path("../../etc/passwd")


def test_sanitize_filename_strips_traversal() -> None:
    assert _sanitize_filename("../../evil/scheme guide.pdf") == "scheme_guide.pdf"
    assert _sanitize_filename("noext") == "noext.pdf"


def test_production_rejects_default_secret_key() -> None:
    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(ENVIRONMENT="production")


def test_scheme_url_rejects_javascript_scheme() -> None:
    with pytest.raises(ValidationError):
        SchemeCreateRequest(title="Test Scheme", official_url="javascript:alert(1)")


def test_security_headers_present_on_response() -> None:
    client = TestClient(app)
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"
    assert res.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
