import uuid
import aiofiles
import os
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, UploadFile, File, Form
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.schemas import AnalysisJobResponse, CommonResponse, AnalysisJobStatus
from src.db.database import get_db
from src.services.task_queue import TaskManager, run_analysis_task

router = APIRouter()

ALLOWED_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv"}
UPLOAD_DIR = Path("src/data/uploads")


@router.post("/video", response_model=CommonResponse[AnalysisJobResponse], status_code=202)
async def create_analysis_job(
    video: UploadFile = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: AsyncSession = Depends(get_db)
):
    """
    Standard file upload endpoint.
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
    background_tasks.add_task(run_analysis_task, job_id, final_video_path)
    
    return CommonResponse(data=AnalysisJobResponse(job_id=job_id, status=AnalysisJobStatus.PENDING))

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
