import asyncio
import logging
import uuid
from typing import Optional, List
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
import cv2

import json
from pathlib import Path
from src.db.database import JobModel, TalismanModel, ROIProfileModel, AsyncSessionLocal
from src.core.schemas import AnalysisJobStatus, TalismanOut, ROIProfile
from src.services.vision_adapter import get_vision_service

logger = logging.getLogger(__name__)

class TaskManager:
    @staticmethod
    async def create_job(db: AsyncSession, video_path: str) -> str:
        job_id = str(uuid.uuid4())
        job = JobModel(
            job_id=job_id,
            video_path=video_path,
            status=AnalysisJobStatus.PENDING.value,
            progress=0.0,
            message=f"Starting analysis for {video_path}"
        )
        db.add(job)
        await db.commit()
        return job_id

    @staticmethod
    async def get_job_status(db: AsyncSession, job_id: str) -> Optional[JobModel]:
        result = await db.execute(select(JobModel).where(JobModel.job_id == job_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_all_talismans(db: AsyncSession, job_id: Optional[str] = None) -> List[TalismanModel]:
        query = select(TalismanModel).order_by(TalismanModel.created_at.desc())
        if job_id:
            query = query.where(TalismanModel.job_id == job_id)
        result = await db.execute(query)

        return result.scalars().all()

    @staticmethod
    async def update_talisman(db: AsyncSession, capture_id: str, update_data: dict) -> Optional[TalismanModel]:
        """
        Update a talisman by its capture_id.
        """
        result = await db.execute(select(TalismanModel).where(TalismanModel.capture_id == capture_id))
        talisman = result.scalar_one_or_none()
        
        if not talisman:
            return None
            
        for key, value in update_data.items():
            if value is not None:
                if key == "skills" and isinstance(value, list):
                    # Convert SkillInfo objects to dicts if needed
                    talisman.skills = [v.model_dump() if hasattr(v, "model_dump") else v for v in value]
                else:
                    setattr(talisman, key, value)
        
        await db.commit()
        await db.refresh(talisman)
        return talisman

    @staticmethod
    async def save_roi_profile(db: AsyncSession, profile: ROIProfile) -> ROIProfileModel:
        model = ROIProfileModel(
            name=profile.name,
            resolution_w=profile.resolution["width"],
            resolution_h=profile.resolution["height"],
            parent_window=profile.parent_window.model_dump(),
            rarity=profile.rarity.model_dump(),
            slots=[s.model_dump() for s in profile.slots],
            skills=[s.model_dump() for s in profile.skills],
            normalization=profile.normalization.model_dump() if profile.normalization else None
        )
        db.add(model)
        await db.commit()
        await db.refresh(model)
        return model

    @staticmethod
    async def get_all_roi_profiles(db: AsyncSession) -> List[ROIProfileModel]:
        result = await db.execute(select(ROIProfileModel).order_by(ROIProfileModel.created_at.desc()))
        return result.scalars().all()

    @staticmethod
    async def get_default_roi_profiles() -> List[dict]:
        profiles_dir = Path("src/data/roi_profiles")
        if not profiles_dir.exists():
            return []
        
        profiles = []
        for p_file in profiles_dir.glob("*.json"):
            try:
                with open(p_file, "r", encoding="utf-8") as f:
                    profiles.append(json.load(f))
            except Exception as e:
                logger.warning(f"Failed to load default profile {p_file}: {e}")
        return profiles

async def run_analysis_task(job_id: str, video_path: str, profile_id: Optional[str] = None):
    """
    Background task to process video and save results to DB.
    Enhanced with cancellation check and SSE event emission.
    """
    from src.services.events import event_manager
    logger.info(f"Starting background task for job {job_id} with profile {profile_id}")
    vision = get_vision_service()
    
    async with AsyncSessionLocal() as db:
        try:
            # Update status to processing and set profile_id
            await db.execute(
                update(JobModel)
                .where(JobModel.job_id == job_id)
                .values(
                    status=AnalysisJobStatus.PROCESSING.value, 
                    progress=0.0,
                    profile_id=profile_id,
                    message="Initializing Vision Engine..."
                )
            )
            await db.commit()
            
            # Fetch profile if provided
            roi_profile = None
            if profile_id:
                res = await db.execute(select(ROIProfileModel).where(ROIProfileModel.profile_id == profile_id))
                roi_profile = res.scalar_one_or_none()
                if roi_profile:
                    logger.info(f"Loaded ROI profile: {roi_profile.name}")
                    # TODO: Pass this profile to vision.analyze_frame if the engine supports it
            
            cap = cv2.VideoCapture(video_path)
            try:
                if not cap.isOpened():
                    raise Exception(f"Failed to open video: {video_path}")
                
                total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                frames_processed = 0
                found_talismans = 0
                
                # Extract every N frames to simulate finding items
                skip_n = 300 
                
                while True:
                    # 1. CHECK FOR CANCELLATION
                    # We need to refresh the job from DB to check status
                    refresh_res = await db.execute(select(JobModel).where(JobModel.job_id == job_id))
                    current_job = refresh_res.scalar_one_or_none()
                    if current_job and current_job.status == AnalysisJobStatus.CANCELLED.value:
                        logger.info(f"Job {job_id} was cancelled. Stopping task.")
                        await event_manager.publish(job_id, "job_cancelled", {"job_id": job_id, "message": "Analysis cancelled by user"})
                        break

                    ret, frame = cap.read()
                    if not ret:
                        break
                    
                    frames_processed += 1
                    if frames_processed % skip_n == 0:
                        # 2. EMIT EVENT: capture_extracted
                        temp_capture_id = f"{job_id}_{found_talismans}"
                        await event_manager.publish(job_id, "capture_extracted", {"capture_id": temp_capture_id})

                        # Run vision analysis on the frame
                        talisman = await vision.analyze_frame(frame, capture_id=temp_capture_id)
                        
                        # 3. SAVE TO DB
                        new_talisman = TalismanModel(
                            capture_id=temp_capture_id,
                            job_id=job_id,
                            rarity=talisman.rarity.value,
                            slots=talisman.slots.value,
                            skills=[s.model_dump() for s in talisman.skills],
                            slots_crop_b64=talisman.slots_crop_b64,
                            confidence=talisman.confidence,
                            validation_status=talisman.validation_status.value
                        )
                        db.add(new_talisman)
                        found_talismans += 1
                        
                        # 4. EMIT EVENT: talisman_analyzed
                        await event_manager.publish(job_id, "talisman_analyzed", talisman.model_dump())
                        
                        # 5. UPDATE PROGRESS & EMIT EVENT
                        progress = min((frames_processed / total_frames) * 100.0, 99.0)
                        await db.execute(
                            update(JobModel)
                            .where(JobModel.job_id == job_id)
                            .values(
                                progress=progress,
                                result_json=talisman.model_dump_json() if found_talismans == 1 else JobModel.result_json
                            )
                        )
                        await db.commit()
                        await event_manager.publish(job_id, "progress", {"progress": progress})
            finally:
                cap.release()

            # Finalize job if not cancelled
            refresh_res = await db.execute(select(JobModel).where(JobModel.job_id == job_id))
            current_job = refresh_res.scalar_one_or_none()
            
            if current_job and current_job.status != AnalysisJobStatus.CANCELLED.value:
                await db.execute(
                    update(JobModel)
                    .where(JobModel.job_id == job_id)
                    .values(
                        status=AnalysisJobStatus.COMPLETED.value, 
                        progress=100.0,
                        message=f"Completed. Found {found_talismans} talismans."
                    )
                )
                await db.commit()
                await event_manager.publish(job_id, "job_completed", {"job_id": job_id, "total": found_talismans})
                logger.info(f"Job {job_id} completed successfully.")

        except Exception as e:
            logger.error(f"Error in background task {job_id}: {e}")
            await db.execute(
                update(JobModel)
                .where(JobModel.job_id == job_id)
                .values(status=AnalysisJobStatus.FAILED.value, message=str(e))
            )
            await db.commit()
            await event_manager.publish(job_id, "job_failed", {"job_id": job_id, "error": str(e)})
        finally:
            # CLEANUP: Delete the temporary video file
            from pathlib import Path
            p = Path(video_path)
            if p.exists() and "uploads" in video_path:
                try:
                    p.unlink()
                    logger.info(f"Deleted temporary file: {video_path}")
                except Exception as cleanup_err:
                    logger.warning(f"Failed to delete {video_path}: {cleanup_err}")
