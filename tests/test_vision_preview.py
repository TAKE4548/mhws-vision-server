import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
import numpy as np
from src.api.main import app
from src.db.database import JobModel

@pytest.fixture
def client():
    return TestClient(app)

def test_get_roi_preview_success(client):
    """
    正常系: 有効なジョブIDと座標を指定した場合、モックされたWebPデータが返却されること。
    """
    mock_job = MagicMock(spec=JobModel)
    mock_job.job_id = "test-job-id"
    mock_job.video_path = "test/path.mp4"
    
    # TaskManager.get_job_status のモック
    with patch("src.services.task_queue.TaskManager.get_job_status", return_value=mock_job):
        # ImageProcessor.extract_frame のモック
        with patch("src.vision.image_processor.ImageProcessor.extract_frame", return_value=np.zeros((100, 100, 3))):
            # ImageProcessor.crop_and_encode_webp のモック
            with patch("src.vision.image_processor.ImageProcessor.crop_and_encode_webp", return_value=b"mock-webp-data"):
                
                response = client.get(
                    "/api/v1/vision/preview",
                    params={
                        "job_id": "test-job-id",
                        "x": 10, "y": 20, "w": 30, "h": 40
                    }
                )
                
                assert response.status_code == 200
                assert response.content == b"mock-webp-data"
                assert response.headers["content-type"] == "image/webp"

def test_get_roi_preview_not_found(client):
    """
    異常系: 存在しないジョブIDを指定した場合、404 Not Found が返却されること。
    """
    with patch("src.services.task_queue.TaskManager.get_job_status", return_value=None):
        response = client.get(
            "/api/v1/vision/preview",
            params={"job_id": "invalid-id", "x": 0, "y": 0, "w": 10, "h": 10}
        )
        
        assert response.status_code == 404
        assert response.json()["detail"] == "Job not found"
