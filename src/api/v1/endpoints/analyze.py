from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.schemas import AnalysisJobResponse, VideoAnalysisRequest, CommonResponse
from src.db.database import get_db
from src.services.task_queue import TaskManager, run_analysis_task

router = APIRouter()

@router.post("/analyze/video", response_model=CommonResponse[AnalysisJobResponse])
async def create_analysis_job(
    request: VideoAnalysisRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new video analysis job.
    """
    job_id = await TaskManager.create_job(db, request.video_path)
    
    # Run task in background
    background_tasks.add_task(run_analysis_task, job_id, request.video_path)
    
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
