import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.core.schemas import ROIProfile, Rect, RelativeRect, SlotROI, SkillROI
from typing import List, Optional
import uuid

@pytest.fixture
def client():
    return TestClient(app)

def test_roi_profile_save_and_list(client):
    """
    正常系: ROIプロファイルの保存と取得をテスト。
    """
    profile_data = {
        "name": "Test Profile",
        "resolution": {"width": 1920, "height": 1080},
        "parent_window": {"x": 100, "y": 100, "w": 500, "h": 500},
        "rarity": {"x_rel": 10, "y_rel": 10, "w": 50, "h": 20},
        "slots": [
            {"id": 0, "icon": {"x_rel": 0, "y_rel": 0, "w": 10, "h": 10}, "level": {"x_rel": 10, "y_rel": 0, "w": 5, "h": 5}},
            {"id": 1, "icon": {"x_rel": 0, "y_rel": 0, "w": 10, "h": 10}, "level": {"x_rel": 10, "y_rel": 0, "w": 5, "h": 5}},
            {"id": 2, "icon": {"x_rel": 0, "y_rel": 0, "w": 10, "h": 10}, "level": {"x_rel": 10, "y_rel": 0, "w": 5, "h": 5}}
        ],
        "skills": [
            {"id": 0, "name": {"x_rel": 0, "y_rel": 0, "w": 10, "h": 10}, "level": {"x_rel": 10, "y_rel": 0, "w": 5, "h": 5}},
            {"id": 1, "name": {"x_rel": 0, "y_rel": 0, "w": 10, "h": 10}, "level": {"x_rel": 10, "y_rel": 0, "w": 5, "h": 5}},
            {"id": 2, "name": {"x_rel": 0, "y_rel": 0, "w": 10, "h": 10}, "level": {"x_rel": 10, "y_rel": 0, "w": 5, "h": 5}}
        ]
    }
    
    # 1. Save profile
    response = client.post("/api/v1/config/roi/profiles", json=profile_data)
    assert response.status_code == 201
    data = response.json()["data"]
    assert "profile_id" in data
    assert data["name"] == "Test Profile"
    
    # 2. List profiles
    response = client.get("/api/v1/config/roi/profiles")
    assert response.status_code == 200
    data = response.json()["data"]
    assert len(data) >= 1
    assert any(p["name"] == "Test Profile" for p in data)

def test_get_master_data(client):
    """
    正常系: マスターデータの取得をテスト。
    """
    response = client.get("/api/v1/config/master-data")
    assert response.status_code == 200
    data = response.json()["data"]
    assert "skills" in data
    assert isinstance(data["skills"], list)
    assert len(data["skills"]) > 0

def test_get_roi_preview_no_job(client):
    """
    正常系: job_id を指定しない場合にサンプル画像が返ることをテスト（モックなし）。
    このテストが通るためには src/data/sample.webp が存在する必要がある。
    """
    response = client.get(
        "/api/v1/vision/preview",
        params={"x": 0, "y": 0, "w": 100, "h": 100}
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/webp"
