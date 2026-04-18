import uuid
import aiofiles
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.schemas import AnalysisJobResponse, CommonResponse
from src.db.database import get_db
from src.services.task_queue import TaskManager, run_analysis_task

router = APIRouter()

ALLOWED_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv"}
UPLOAD_DIR = Path("src/data/uploads")

@router.post("/analyze/video", response_model=CommonResponse[AnalysisJobResponse], status_code=202)
async def create_analysis_job(
    video: UploadFile = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new video analysis job by uploading a file.
    """
    # 1. Validate file extension
    suffix = Path(video.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=422, 
            detail=f"Unsupported file extension. Allowed: {list(ALLOWED_EXTENSIONS)}"
        )

    # 2. Ensure upload directory exists
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    # 3. Save file temporarily
    tmp_filename = f"{uuid.uuid4()}{suffix}"
    tmp_path = UPLOAD_DIR / tmp_filename
    
    try:
        async with aiofiles.open(tmp_path, "wb") as f:
            while content := await video.read(1024 * 1024):  # Read in 1MB chunks
                await f.write(content)
    except Exception as e:
        if tmp_path.exists():
            tmp_path.unlink()
        raise HTTPException(status_code=500, detail=f"Failed to save upload: {str(e)}")

    # 4. Register job and start background task
    job_id = await TaskManager.create_job(db, str(tmp_path))
    background_tasks.add_task(run_analysis_task, job_id, str(tmp_path))
    
    return CommonResponse(
        data=AnalysisJobResponse(job_id=job_id, status="pending")
    )

@router.get("/analyze/status/{job_id}", response_model=CommonResponse[AnalysisJobResponse])
async def get_job_status(job_id: str, db: AsyncSession = Depends(get_db)):
    """
    Get the progress and status of an analysis job.
    """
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
