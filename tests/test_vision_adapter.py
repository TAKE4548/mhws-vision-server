import pytest
from src.services.vision_adapter import VisionService
from src.core.schemas import ValidationStatus

def test_map_to_talisman_out():
    # Mock data as returned by inference_engine.pipeline.process
    mock_pipeline_output = {
        "id": "talisman_1234",
        "extracted": {
            "rarity": {"value": 8, "confidence": 0.95},
            "slots": [
                {"level": 3, "confidence": 0.9},
                {"level": 2, "confidence": 0.8},
                {"level": 1, "confidence": 0.85}
            ],
            "skills": [
                {
                    "name": "攻撃",
                    "level": 2,
                    "confidence": 0.99,
                    "candidates": []
                },
                {
                    "name": "見切り",
                    "level": 1,
                    "confidence": 0.88,
                    "candidates": [{"name": "見切り", "confidence": 0.88}]
                }
            ]
        },
        "overall_confidence": 0.92,
        "validation": {
            "skill": {"status": "valid", "match_level": "exact", "candidates": []},
            "slot": {"status": "valid", "original": [3, 2, 1], "corrected": [3, 2, 1]}
        },
        "review_status": "confirmed"
    }

    # Initialize VisionService (avoiding model init for tests by mocking if needed, 
    # but we only test the mapping which has no dependencies)
    from unittest.mock import patch
    with patch('src.services.vision_adapter.InferenceEngine'):
        service = VisionService()

    talisman = service._map_to_talisman_out(mock_pipeline_output)

    # Verify Rarity
    assert talisman.rarity.value == 8

    # Verify Slots
    assert talisman.slots.value == [3, 2, 1]

    # Verify Skills
    assert len(talisman.skills) == 2
    assert talisman.skills[0].name == "攻撃"
    assert talisman.skills[0].level == 2
    assert talisman.skills[0].confidence == 0.99
    
    assert talisman.skills[1].name == "見切り"
    assert talisman.skills[1].level == 1
    assert talisman.skills[1].confidence == 0.88

    # Verify Global Confidence
    assert talisman.confidence == 0.92

    # Verify Status
    assert talisman.validation_status == ValidationStatus.VALID

def test_map_to_talisman_out_auto_corrected():
    mock_pipeline_output = {
        "extracted": {
            "rarity": {"value": 7},
            "slots": [],
            "skills": [
                {
                    "name": "匠",
                    "level": 1,
                    "confidence": 0.75
                }
            ]
        },
        "overall_confidence": 0.75,
        "validation": {
            "skill": {"status": "auto_corrected"}
        },
        "review_status": "pending"
    }

    from unittest.mock import patch
    with patch('src.services.vision_adapter.InferenceEngine'):
        service = VisionService()

    talisman = service._map_to_talisman_out(mock_pipeline_output)

    assert talisman.validation_status == ValidationStatus.NEEDS_SELECTION
