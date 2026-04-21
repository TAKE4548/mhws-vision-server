import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.core.schemas import ValidationStatus

@pytest.fixture
def client():
    return TestClient(app)

def test_roi_profile_strict_item_count(client):
    """
    ROIProfile の slots/skills が要素数3であることを強制するかテスト。
    """
    valid_profile = {
        "name": "Valid Profile",
        "resolution": {"width": 1920, "height": 1080},
        "parent_window": {"x": 0, "y": 0, "w": 100, "h": 100},
        "rarity": {"x_rel": 0, "y_rel": 0, "w": 10, "h": 10},
        "slots": [
            {"id": 1, "icon": {"x_rel": 0, "y_rel": 0, "w": 1, "h": 1}, "level": {"x_rel": 0, "y_rel": 0, "w": 1, "h": 1}},
            {"id": 2, "icon": {"x_rel": 0, "y_rel": 0, "w": 1, "h": 1}, "level": {"x_rel": 0, "y_rel": 0, "w": 1, "h": 1}},
            {"id": 3, "icon": {"x_rel": 0, "y_rel": 0, "w": 1, "h": 1}, "level": {"x_rel": 0, "y_rel": 0, "w": 1, "h": 1}}
        ],
        "skills": [
            {"id": 1, "name": {"x_rel": 0, "y_rel": 0, "w": 1, "h": 1}, "level": {"x_rel": 0, "y_rel": 0, "w": 1, "h": 1}},
            {"id": 2, "name": {"x_rel": 0, "y_rel": 0, "w": 1, "h": 1}, "level": {"x_rel": 0, "y_rel": 0, "w": 1, "h": 1}},
            {"id": 3, "name": {"x_rel": 0, "y_rel": 0, "w": 1, "h": 1}, "level": {"x_rel": 0, "y_rel": 0, "w": 1, "h": 1}}
        ]
    }
    
    # 正常系 (3要素)
    response = client.post("/api/v1/config/roi/profiles", json=valid_profile)
    assert response.status_code == 201
    
    # 異常系 (2要素)
    invalid_profile_2 = valid_profile.copy()
    invalid_profile_2["slots"] = valid_profile["slots"][:2]
    response = client.post("/api/v1/config/roi/profiles", json=invalid_profile_2)
    assert response.status_code == 422
    
    # 異常系 (4要素)
    invalid_profile_4 = valid_profile.copy()
    invalid_profile_4["slots"] = valid_profile["slots"] + [valid_profile["slots"][0]]
    response = client.post("/api/v1/config/roi/profiles", json=invalid_profile_4)
    assert response.status_code == 422

def test_validation_status_processing(client):
    """
    ValidationStatus.PROCESSING が正常に扱えるかテスト。
    """
    assert ValidationStatus.PROCESSING == "processing"
    # スキーマとして定義されているので、モデル作成時にエラーにならないこと
    from src.core.schemas import TalismanOut, ConfidenceValueInt, ConfidenceValueListInt
    
    t = TalismanOut(
        capture_id="test",
        rarity=ConfidenceValueInt(value=5, confidence=1.0),
        slots=ConfidenceValueListInt(value=[1,1,1], confidence=1.0),
        skills=[],
        confidence=1.0,
        validation_status=ValidationStatus.PROCESSING
    )
    assert t.validation_status == "processing"
