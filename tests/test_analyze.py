import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from pathlib import Path
import os

# Import REAL modules to verify REQ-005 fix
from src.api.v1.endpoints.analyze import router
from src.core.schemas import CommonResponse, AnalysisJobResponse
from src.services.vision_adapter import get_vision_service

# Mock the database and TaskManager
@pytest.fixture
def client():
    from fastapi import FastAPI
    app = FastAPI()
    app.include_router(router, prefix="/analyze")
    return TestClient(app)

def test_upload_video_success(client):
    """Test successful multipart video upload."""
    content = b"fake video content"
    filename = "test.mp4"
    
    with patch("src.api.v1.endpoints.analyze.TaskManager.create_job") as mock_create:
        mock_create.return_value = "job-123"
        with patch("src.api.v1.endpoints.analyze.run_analysis_task") as mock_task:
            files = {"video": (filename, content, "video/mp4")}
            response = client.post("/analyze/video", files=files)
            
            assert response.status_code == 202
            data = response.json()
            assert data["status"] == "success"
            assert data["data"]["job_id"] == "job-123"
            
            # Check if file was saved
            # The filename in analyze.py is uuid4 + suffix
            # So we check the directory
            upload_dir = Path("src/data/uploads")
            files_in_dir = list(upload_dir.glob("*.mp4"))
            assert len(files_in_dir) > 0
            
            # Cleanup for test
            for f in files_in_dir:
                f.unlink()

def test_upload_invalid_extension(client):
    """Test upload with invalid file extension."""
    content = b"fake text content"
    filename = "test.txt"
    
    files = {"video": (filename, content, "text/plain")}
    response = client.post("/analyze/video", files=files)
    
    assert response.status_code == 422
    assert "Unsupported extension" in response.json()["detail"]

def test_upload_missing_file(client):
    """Test request without video file."""
    response = client.post("/analyze/video")
    assert response.status_code == 422
