import uuid
import aiofiles
import os
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.config import settings
from src.core.schemas import AnalysisJobResponse, CommonResponse, AnalysisJobStatus, AnalysisStartRequest, AnalysisConfig
from src.db.database import get_db
from src.services.task_queue import TaskManager, run_analysis_task
from src.services.events import event_manager

class DebugStartRequest(BaseModel):
    path: str

router = APIRouter()

ALLOWED_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv"}
UPLOAD_DIR = Path("src/data/uploads")


@router.post("/video", response_model=CommonResponse[AnalysisJobResponse], status_code=202)
async def create_analysis_job(
    video: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """
    Step 1: Upload video and create a pending job.
    Does NOT start analysis automatically.
    """
    suffix = Path(video.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=422, detail="Unsupported extension")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    tmp_filename = f"{uuid.uuid4()}{suffix}"
    tmp_path = UPLOAD_DIR / tmp_filename
    
    try:
        async with aiofiles.open(tmp_path, "wb") as f:
            while content := await video.read(1024 * 1024):
                await f.write(content)
        final_video_path = str(tmp_path)
    except Exception as e:
        if tmp_path.exists(): tmp_path.unlink()
        raise HTTPException(status_code=500, detail=str(e))

    job_id = await TaskManager.create_job(db, final_video_path)
    
    return CommonResponse(data=AnalysisJobResponse(job_id=job_id, status=AnalysisJobStatus.PENDING))

@router.post("/start/{job_id}", response_model=CommonResponse[AnalysisJobResponse])
async def start_analysis(
    job_id: str,
    request: AnalysisStartRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """
    Step 2: Start analysis for a pending job with a specific ROI profile.
    """
    job = await TaskManager.get_job_status(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.status != AnalysisJobStatus.PENDING.value:
        raise HTTPException(status_code=400, detail=f"Job is already in {job.status} status")

    # Start background task
    background_tasks.add_task(
        run_analysis_task, 
        job_id, 
        job.video_path, 
        request.profile_id,
        request.custom_roi,
        request.analysis_config
    )
    
    return CommonResponse(
        data=AnalysisJobResponse(job_id=job_id, status=AnalysisJobStatus.PROCESSING),
        message="Analysis started"
    )

@router.get("/events/{job_id}")
async def get_analysis_events(job_id: str):
    """
    Step 3: Subscribe to real-time analysis events via SSE.
    """
    return StreamingResponse(
        event_manager.subscribe(job_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

@router.post("/cancel/{job_id}", response_model=CommonResponse[AnalysisJobResponse])
async def cancel_analysis(job_id: str, db: AsyncSession = Depends(get_db)):
    """
    Cancel an ongoing analysis job.
    """
    job = await TaskManager.get_job_status(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    from sqlalchemy import update
    from src.db.database import JobModel
    
    await db.execute(
        update(JobModel)
        .where(JobModel.job_id == job_id)
        .values(status=AnalysisJobStatus.CANCELLED.value, message="Cancelled by user")
    )
    await db.commit()
    
    return CommonResponse(
        data=AnalysisJobResponse(job_id=job_id, status=AnalysisJobStatus.CANCELLED),
        message="Cancel request received"
    )

@router.get("/status/{job_id}", response_model=CommonResponse[AnalysisJobResponse])
async def get_job_status(job_id: str, db: AsyncSession = Depends(get_db)):
    job = await TaskManager.get_job_status(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return CommonResponse(
        data=AnalysisJobResponse(
            job_id=job.job_id,
            status=job.status,
            progress=job.progress,
            message=job.message
        )
    )

@router.post("/debug_start", response_model=CommonResponse[AnalysisJobResponse], status_code=202, include_in_schema=False)
async def debug_start_local_analysis(
    request: DebugStartRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """
    Start analysis directly from a local filesystem path (Development only).
    """
    if not settings.DEBUG:
        raise HTTPException(status_code=404, detail="Endpoint disabled in production")

    path_obj = Path(request.path).resolve()
    debug_dir = (settings.BASE_DIR / "debug_outputs").resolve()

    if not path_obj.exists():
        raise HTTPException(status_code=404, detail=f"File not found: {request.path}")

    # Path traversal check: verify resolved path is under debug_outputs
    if not str(path_obj).startswith(str(debug_dir)):
        raise HTTPException(status_code=400, detail="Security error: Path outside allowed debug directory")

    # 1. Create Job with the provided path
    job_id = await TaskManager.create_job(db, str(path_obj))
    
    # 2. Start analysis task immediately
    background_tasks.add_task(run_analysis_task, job_id, str(path_obj), None, None, None)
    
    return CommonResponse(
        data=AnalysisJobResponse(job_id=job_id, status=AnalysisJobStatus.PROCESSING),
        message="Debug local analysis started successfully"
    )


