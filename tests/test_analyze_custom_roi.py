import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from src.api.v1.endpoints.analyze import router
from src.core.schemas import AnalysisStartRequest, ROIProfile, Resolution

@pytest.fixture
def client():
    from fastapi import FastAPI
    app = FastAPI()
    app.include_router(router, prefix="/analyze")
    return TestClient(app)

def test_start_analysis_with_custom_roi(client):
    """Test starting analysis with custom_roi instead of profile_id."""
    job_id = "test-job-id"
    
    # Mock ROI definition matching ROIProfile schema
    custom_roi = {
        "name": "Test Profile",
        "resolution": {"width": 1920, "height": 1080},
        "parent_window": {"x": 0, "y": 0, "w": 1920, "h": 1080},
        "rarity": {"x_rel": 100, "y_rel": 100, "w": 50, "h": 50},
        "slots": [
            {"id": 1, "icon": {"x_rel": 10, "y_rel": 10, "w": 5, "h": 5}, "level": {"x_rel": 15, "y_rel": 10, "w": 5, "h": 5}},
            {"id": 2, "icon": {"x_rel": 20, "y_rel": 10, "w": 5, "h": 5}, "level": {"x_rel": 25, "y_rel": 10, "w": 5, "h": 5}},
            {"id": 3, "icon": {"x_rel": 30, "y_rel": 10, "w": 5, "h": 5}, "level": {"x_rel": 35, "y_rel": 10, "w": 5, "h": 5}}
        ],
        "skills": [
            {
                "id": 1,
                "name": {"x_rel": 50, "y_rel": 50, "w": 100, "h": 20},
                "level": {"x_rel": 150, "y_rel": 50, "w": 50, "h": 20}
            },
            {
                "id": 2,
                "name": {"x_rel": 50, "y_rel": 80, "w": 100, "h": 20},
                "level": {"x_rel": 150, "y_rel": 80, "w": 50, "h": 20}
            },
            {
                "id": 3,
                "name": {"x_rel": 50, "y_rel": 110, "w": 100, "h": 20},
                "level": {"x_rel": 150, "y_rel": 110, "w": 50, "h": 20}
            }
        ]
    }
    
    payload = {
        "profile_id": None,
        "custom_roi": custom_roi
    }
    
    with patch("src.api.v1.endpoints.analyze.TaskManager.get_job_status") as mock_get_job:
        mock_job = MagicMock()
        mock_job.status = "pending"
        mock_job.video_path = "path/to/video.mp4"
        mock_get_job.return_value = mock_job
        
        with patch("src.api.v1.endpoints.analyze.run_analysis_task") as mock_run_task:
            response = client.post(f"/analyze/start/{job_id}", json=payload)
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            assert data["message"] == "Analysis started"
            
            # Verify background task was called with custom_roi
            mock_run_task.assert_called_once()
            args = mock_run_task.call_args[0]
            # args: job_id, video_path, profile_id, custom_roi
            assert args[0] == job_id
            assert args[1] == "path/to/video.mp4"
            assert args[2] is None
            assert args[3].model_dump(exclude_none=True) == custom_roi
