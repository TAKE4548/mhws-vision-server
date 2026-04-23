from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile, File, Form
from typing import Optional, Any
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.database import get_db, JobModel
from src.services.task_queue import TaskManager
from src.vision.image_processor import ImageProcessor
import logging
import uuid
import os
from pathlib import Path

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/prepare")
async def prepare_calibration(
    file: UploadFile = File(...),
    timestamp_ms: int = Form(0),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload a video or image to extract a sample frame for ROI calibration.
    Creates a temporary context (job_id) for the preview loop.
    """
    try:
        # Create uploads directory if not exists
        upload_dir = Path("uploads/temp")
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        # Save the uploaded file
        file_ext = Path(file.filename).suffix
        temp_filename = f"prep_{uuid.uuid4().hex}{file_ext}"
        file_path = upload_dir / temp_filename
        
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Extract sample frame info
        sample_info = await TaskManager.prepare_calibration_sample(str(file_path), timestamp_ms)
        
        # Create a temporary job entry so /preview can find it
        # Note: We use a special status or just assume any job_id works
        temp_job_id = sample_info["temp_id"]
        job = JobModel(
            job_id=temp_job_id,
            video_path=str(file_path), # Store the path to the temp video
            status="preparing",
            message="Temporary context for ROI calibration"
        )
        db.add(job)
        await db.commit()
        
        return {
            "status": "success",
            "data": {
                "job_id": temp_job_id,
                "reference_image_url": f"/assets/temp/{sample_info['filename']}",
                "resolution": {
                    "width": sample_info["width"],
                    "height": sample_info["height"]
                }
            }
        }
    except Exception as e:
        logger.error(f"Failed to prepare calibration: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to prepare calibration: {str(e)}")

@router.get("/preview")
async def get_roi_preview(
    x: int,
    y: int,
    w: int,
    h: int,
    job_id: Optional[str] = None,
    profile_id: Optional[str] = None,
    timestamp_ms: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """
    Returns a cropped WebP image of the ROI.
    Supports either job_id (extract from video) or profile_id (from saved reference image).
    """
    import cv2
    frame = None

    if profile_id:
        # Path A: Extract from saved reference image
        profile = await TaskManager.get_roi_profile_by_id(db, profile_id)
        if not profile or not profile.reference_image_path:
             raise HTTPException(status_code=404, detail="Profile or reference image not found")
        
        frame = cv2.imread(profile.reference_image_path)
        if frame is None:
             raise HTTPException(status_code=500, detail="Failed to load reference image")

    elif job_id:
        # Path B/C: Extract from video frame
        job = await TaskManager.get_job_status(db, job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        
        if not job.video_path:
            raise HTTPException(status_code=400, detail="Video path not available for this job")
        
        frame = ImageProcessor.extract_frame(job.video_path, timestamp_ms)
        if frame is None:
            raise HTTPException(status_code=500, detail="Failed to extract frame from video")
    else:
        # Fallback to default sample frame
        sample_path = "src/data/sample.webp"
        frame = cv2.imread(sample_path)
        if frame is None:
            logger.warning(f"Default sample frame not found at {sample_path}")
            import numpy as np
            frame = np.zeros((1080, 1920, 3), dtype=np.uint8)
    
    logger.info(f"[Vision] Preview Request - Params: x={x}, y={y}, w={w}, h={h}, job_id={job_id}, profile_id={profile_id}")
    
    # 3. Crop and encode to WebP
    webp_bytes = ImageProcessor.crop_and_encode_webp(frame, x, y, w, h)
    if not webp_bytes:
        logger.error(f"[Vision] Failed to crop or encode image: frame_shape={frame.shape if frame is not None else 'None'}")
        raise HTTPException(status_code=500, detail="Failed to crop or encode image")
    
    return Response(content=webp_bytes, media_type="image/webp")
