from fastapi import APIRouter, Depends, HTTPException, Response
from typing import Optional, Any
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.database import get_db
from src.services.task_queue import TaskManager
from src.vision.image_processor import ImageProcessor
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/preview")
async def get_roi_preview(
    x: int,
    y: int,
    w: int,
    h: int,
    job_id: Optional[str] = None,
    timestamp_ms: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """
    Returns a cropped WebP image of the ROI for a given job and timestamp.
    """
    if job_id:
        # 1. Get job from DB to find video_path
        job = await TaskManager.get_job_status(db, job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        
        if not job.video_path:
            raise HTTPException(status_code=400, detail="Video path not available for this job")
        
        # 2. Extract frame
        frame = ImageProcessor.extract_frame(job.video_path, timestamp_ms)
        if frame is None:
            raise HTTPException(status_code=500, detail="Failed to extract frame from video")
    else:
        # Use default sample frame
        sample_path = "src/data/sample.webp"
        import cv2
        frame = cv2.imread(sample_path)
        if frame is None:
            logger.warning(f"Default sample frame not found at {sample_path}")
            # Try to return a dummy black frame if sample is missing
            import numpy as np
            frame = np.zeros((1080, 1920, 3), dtype=np.uint8)
    
    # 3. Crop and encode to WebP
    webp_bytes = ImageProcessor.crop_and_encode_webp(frame, x, y, w, h)
    if not webp_bytes:
        raise HTTPException(status_code=500, detail="Failed to crop or encode image")
    
    return Response(content=webp_bytes, media_type="image/webp")
