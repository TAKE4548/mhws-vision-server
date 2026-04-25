import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from src.api.main import app
from src.core.config import settings
from pathlib import Path

def test_cors_policy():
    client = TestClient(app)
    # Test with an allowed origin
    origin = "http://localhost:3000"
    response = client.options(
        "/",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == origin

    # Test with a disallowed origin
    response = client.options(
        "/",
        headers={
            "Origin": "http://malicious.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    # FastAPI CORS middleware returns 200 for disallowed origins but WITHOUT the header
    assert "access-control-allow-origin" not in response.headers

def test_debug_start_security_disabled_in_prod():
    with patch("src.api.v1.endpoints.analyze.settings") as mock_settings:
        mock_settings.DEBUG = False
        client = TestClient(app)
        response = client.post("/api/v1/analyze/debug_start", json={"path": "some/path"})
        assert response.status_code == 404

def test_debug_start_security_path_traversal():
    with patch("src.api.v1.endpoints.analyze.settings") as mock_settings:
        mock_settings.DEBUG = True
        mock_settings.BASE_DIR = settings.BASE_DIR
        client = TestClient(app)
        
        # Create a dummy file outside debug_outputs
        outside_file = settings.BASE_DIR / "secrets_test.txt"
        outside_file.touch()
        
        try:
            # Traversal attempt
            response = client.post("/api/v1/analyze/debug_start", json={"path": str(outside_file)})
            assert response.status_code == 400
            assert "Security error" in response.json()["detail"]
        finally:
            if outside_file.exists():
                outside_file.unlink()

def test_debug_start_security_valid_path():
    with patch("src.api.v1.endpoints.analyze.settings") as mock_settings:
        mock_settings.DEBUG = True
        mock_settings.BASE_DIR = settings.BASE_DIR
        client = TestClient(app)
        
        debug_dir = settings.BASE_DIR / "debug_outputs"
        debug_dir.mkdir(exist_ok=True)
        valid_file = debug_dir / "test_valid.mp4"
        valid_file.touch()
        
        try:
            with patch("src.api.v1.endpoints.analyze.TaskManager.create_job", return_value="job-123"):
                with patch("src.api.v1.endpoints.analyze.run_analysis_task"):
                    response = client.post("/api/v1/analyze/debug_start", json={"path": str(valid_file)})
                    assert response.status_code == 202
        finally:
            if valid_file.exists():
                valid_file.unlink()
