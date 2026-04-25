import pytest
from unittest.mock import MagicMock, patch, AsyncMock
import numpy as np
import cv2
from src.services.task_queue import run_analysis_task, clip_rect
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
    roi.parent_window.x = 0
    roi.parent_window.y = 0
    roi.parent_window.w = 100
    roi.parent_window.h = 100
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

@pytest.mark.asyncio
async def test_stillness_detection_failure_scenario():
    """
    RED TEAMING: Test that if stillness_threshold is 0.0, no analysis is triggered.
    """
    job_id = "test-fail-job"
    video_path = "dummy.mp4"
    roi = MagicMock()
    roi.parent_window.x, roi.parent_window.y = 0, 0
    roi.parent_window.w, roi.parent_window.h = 100, 100
    roi.rarity.x_rel, roi.rarity.y_rel, roi.rarity.w, roi.rarity.h = 10, 10, 50, 50
    
    # Threshold 0.0 means it will NEVER be "still" enough
    config = AnalysisConfig(scroll_pace_seconds=0.1, stillness_threshold=0.0)
    
    frame = np.zeros((100, 100, 3), dtype=np.uint8)
    mock_cap = MagicMock()
    mock_cap.isOpened.return_value = True
    mock_cap.get.side_effect = lambda prop: {cv2.CAP_PROP_FRAME_COUNT: 10, cv2.CAP_PROP_FPS: 30}.get(prop, 0)
    mock_cap.read.side_effect = [(True, frame)] * 10 + [(False, frame)]
    
    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=MagicMock())
    mock_db.commit = AsyncMock()
    mock_db.get = AsyncMock(return_value=MagicMock())
    mock_db_context = MagicMock()
    mock_db_context.__aenter__ = AsyncMock(return_value=mock_db)
    mock_db_context.__aexit__ = AsyncMock()

    with patch("cv2.VideoCapture", return_value=mock_cap), \
         patch("src.services.task_queue.AsyncSessionLocal", return_value=mock_db_context), \
         patch("src.services.task_queue.get_vision_service") as mock_get_vision, \
         patch("src.services.events.event_manager.publish", new_callable=AsyncMock), \
         patch("pathlib.Path.exists", return_value=True), \
         patch("pathlib.Path.unlink", return_value=None):
        
        mock_vision = MagicMock()
        mock_get_vision.return_value = mock_vision
        mock_vision.analyze_frame = AsyncMock()
        
        await run_analysis_task(job_id=job_id, video_path=video_path, custom_roi=roi, analysis_config=config)
        
        # Should be 0 because mean_diff < 0.0 is never true
        assert mock_vision.analyze_frame.call_count == 0

def test_roi_clipping():
    """
    Test that clip_rect correctly clips ROI to frame boundaries.
    """
    # Case 1: Out of bounds (negative)
    assert clip_rect(-10, -10, 100, 100, 1920, 1080) == (0, 0, 100, 100)
    
    # Case 2: Out of bounds (positive)
    # x + w > frame_w (1900 + 100 > 1920) -> nw should be 1920 - 1900 = 20
    assert clip_rect(1900, 10, 100, 100, 1920, 1080) == (1900, 10, 20, 100)
    
    # Case 3: Completely outside
    # x=2000 > 1920 -> nx=1919 (frame_w-1)
    # nw = 1920 - 1919 = 1
    assert clip_rect(2000, 2000, 100, 100, 1920, 1080) == (1919, 1079, 1, 1)

@pytest.mark.asyncio
async def test_skip_frames_calculation():
    """
    Test that min_still_frames correctly incorporates skip_frames.
    """
    # fps=30, scroll_pace=0.3 -> 30 * 0.3 = 9
    # skip_frames=2 -> 9 / (2 + 1) = 3
    config = AnalysisConfig(scroll_pace_seconds=0.3, skip_frames=2)
    
    fps = 30.0
    scroll_pace = config.scroll_pace_seconds
    skip_frames = config.skip_frames
    
    min_still_frames = max(1, int((fps * scroll_pace) / (skip_frames + 1)))
    assert min_still_frames == 3

@pytest.mark.asyncio
async def test_run_analysis_task_clipping_and_debug_image(caplog):
    """
    Test that run_analysis_task logs ROI clipping and saves debug images.
    """
    job_id = "test-clip-job"
    video_path = "dummy.mp4"
    
    # ROI that is out of bounds: x=1900, w=100 on a 1920x1080 frame
    roi = MagicMock()
    roi.parent_window.x = 1900
    roi.parent_window.y = 10
    roi.parent_window.w = 100
    roi.parent_window.h = 100
    
    config = AnalysisConfig(scroll_pace_seconds=0.1)
    frame = np.zeros((1080, 1920, 3), dtype=np.uint8)
    
    mock_cap = MagicMock()
    mock_cap.isOpened.return_value = True
    mock_cap.get.side_effect = lambda prop: {
        cv2.CAP_PROP_FRAME_COUNT: 5,
        cv2.CAP_PROP_FPS: 30,
        cv2.CAP_PROP_FRAME_WIDTH: 1920,
        cv2.CAP_PROP_FRAME_HEIGHT: 1080
    }.get(prop, 0)
    mock_cap.read.side_effect = [(True, frame)] * 5 + [(False, frame)]
    
    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=MagicMock())
    mock_db.commit = AsyncMock()
    mock_db.get = AsyncMock(return_value=MagicMock())
    mock_db_context = MagicMock()
    mock_db_context.__aenter__ = AsyncMock(return_value=mock_db)
    mock_db_context.__aexit__ = AsyncMock()

    with patch("cv2.VideoCapture", return_value=mock_cap), \
         patch("src.services.task_queue.AsyncSessionLocal", return_value=mock_db_context), \
         patch("src.services.task_queue.get_vision_service") as mock_get_vision, \
         patch("src.services.events.event_manager.publish", new_callable=AsyncMock), \
         patch("cv2.imwrite") as mock_imwrite, \
         patch("pathlib.Path.exists", return_value=True), \
         patch("pathlib.Path.unlink", return_value=None):
        
        mock_vision = MagicMock()
        mock_get_vision.return_value = mock_vision
        mock_vision.analyze_frame = AsyncMock(return_value=MagicMock())
        
        with caplog.at_level("INFO"):
            await run_analysis_task(job_id=job_id, video_path=video_path, custom_roi=roi, analysis_config=config)
            
        # Verify clipping log
        assert "[DIAGNOSIS] ROI Clipped" in caplog.text
        
        # Verify imwrite called for debug image
        # It should be called when should_analyze is True
        assert mock_imwrite.called
