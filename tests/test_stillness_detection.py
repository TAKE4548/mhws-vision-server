import pytest
from unittest.mock import MagicMock, patch, AsyncMock
import numpy as np
import cv2
from src.services.task_queue import run_analysis_task
from src.core.schemas import AnalysisConfig, ROIProfile, RelativeRect, ValidationStatus, TalismanOut, ConfidenceValueInt, ConfidenceValueListInt

@pytest.mark.asyncio
async def test_stillness_detection_logic():
    """
    Test that run_analysis_task correctly detects stillness and triggers analysis.
    """
    job_id = "test-job"
    video_path = "dummy.mp4"
    
    # Mocking ROI Profile
    roi = MagicMock()
    roi.rarity = MagicMock()
    roi.rarity.x_rel = 10
    roi.rarity.y_rel = 10
    roi.rarity.w = 50
    roi.rarity.h = 50
    
    # Config
    config = AnalysisConfig(scroll_pace_seconds=0.1, stillness_threshold=0.01) # min_still_frames = 3
    
    # Create mock frames
    frame_still = np.zeros((100, 100, 3), dtype=np.uint8)
    frame_moving = np.ones((100, 100, 3), dtype=np.uint8) * 255
    
    # Mock cv2.VideoCapture
    mock_cap = MagicMock()
    mock_cap.isOpened.return_value = True
    mock_cap.get.side_effect = lambda prop: {
        cv2.CAP_PROP_FRAME_COUNT: 15,
        cv2.CAP_PROP_FPS: 30
    }.get(prop, 0)
    
    # Sequence of frames: 5 still, 2 moving, 6 still
    # Sequence 1: F1(none), F2(S1), F3(S2), F4(S3) -> TRIGGER
    # Sequence 2: F6(none), F7(S1), F8(S2), F9(S3) -> TRIGGER
    frames = [frame_still] * 5 + [frame_moving] * 2 + [frame_still] * 8
    def read_side_effect():
        if not frames:
            return False, np.zeros((100, 100, 3), dtype=np.uint8)
        return True, frames.pop(0)
    
    mock_cap.read.side_effect = read_side_effect

    # Mock DB Result
    mock_result = MagicMock()
    mock_job = MagicMock()
    mock_job.status = "processing"
    mock_result.scalar_one_or_none.return_value = mock_job
    
    # Mock DB
    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    
    # Mock AsyncSessionLocal to return our mock_db
    mock_db_context = MagicMock()
    mock_db_context.__aenter__.return_value = mock_db
    mock_db_context.__aexit__ = AsyncMock()

    # Mock Vision Result
    mock_ocr_result = TalismanOut(
        capture_id="test-id",
        rarity=ConfidenceValueInt(value=12),
        slots=ConfidenceValueListInt(value=[4, 4, 4]),
        skills=[],
        confidence=0.9,
        validation_status=ValidationStatus.VALID
    )

    with patch("cv2.VideoCapture", return_value=mock_cap), \
         patch("src.services.task_queue.AsyncSessionLocal", return_value=mock_db_context), \
         patch("src.services.task_queue.get_vision_service") as mock_get_vision, \
         patch("src.services.events.event_manager.publish", new_callable=AsyncMock) as mock_publish, \
         patch("pathlib.Path.exists", return_value=True), \
         patch("pathlib.Path.unlink", return_value=None):
        
        mock_vision = MagicMock()
        mock_get_vision.return_value = mock_vision
        mock_vision.analyze_frame = AsyncMock(return_value=mock_ocr_result)
        
        # Run the task
        await run_analysis_task(
            job_id=job_id,
            video_path=video_path,
            custom_roi=roi,
            analysis_config=config
        )
        
        assert mock_vision.analyze_frame.call_count == 2
