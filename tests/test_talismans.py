import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from src.api.v1.endpoints.talismans import router
from src.core.schemas import TalismanOut, ValidationStatus

@pytest.fixture
def client():
    from fastapi import FastAPI
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)

def test_update_talisman_success(client):
    """正常系: 護石データの部分更新ができること"""
    mock_talisman = MagicMock()
    mock_talisman.capture_id = "test-uuid"
    mock_talisman.rarity = 12
    mock_talisman.slots = [4, 4, 4]
    mock_talisman.skills = [{"name": "Attack Boost", "level": 7, "confidence": 1.0}]
    mock_talisman.confidence = 0.95
    mock_talisman.validation_status = "valid"
    mock_talisman.slots_crop_b64 = None
    mock_talisman.image_url = None

    with patch("src.api.v1.endpoints.talismans.get_db", return_value=MagicMock()):
        with patch("src.api.v1.endpoints.talismans.TaskManager.update_talisman") as mock_update:
            mock_update.return_value = mock_talisman
            
            payload = {
                "rarity": 12,
                "slots": [4, 4, 4],
                "skills": [{"name": "Attack Boost", "level": 7}],
                "validation_status": "valid"
            }
            response = client.patch("/talismans/test-uuid", json=payload)
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            assert data["data"]["rarity"]["value"] == 12
            assert data["data"]["slots"]["value"] == [4, 4, 4]
            assert data["data"]["skills"][0]["name"] == "Attack Boost"
            assert data["data"]["validation_status"] == "valid"

def test_update_talisman_not_found(client):
    """異常系: 存在しない capture_id の場合に 404 を返すこと"""
    with patch("src.api.v1.endpoints.talismans.get_db", return_value=MagicMock()):
        with patch("src.api.v1.endpoints.talismans.TaskManager.update_talisman") as mock_update:
            mock_update.return_value = None
            
            payload = {"rarity": 10}
            response = client.patch("/talismans/not-found", json=payload)
            
            assert response.status_code == 404
            assert response.json()["detail"] == "Talisman not found"
