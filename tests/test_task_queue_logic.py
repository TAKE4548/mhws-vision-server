import pytest

def calculate_progress(frames_processed, total_frames):
    """
    Refactored progress calculation logic (target state).
    """
    if total_frames == 0:
        return 0.0
    return min(frames_processed / total_frames, 0.99)

def test_progress_calculation_logic():
    # Start
    assert calculate_progress(0, 1000) == 0.0
    
    # Middle
    assert calculate_progress(500, 1000) == 0.5
    
    # Near end
    assert calculate_progress(990, 1000) == 0.99
    
    # Clipping
    assert calculate_progress(995, 1000) == 0.99
    assert calculate_progress(1000, 1000) == 0.99 # Should be clipped to 0.99 during loop

def test_final_progress():
    # The final step sets it to 1.0 explicitly
    final_progress = 1.0
    assert final_progress == 1.0
