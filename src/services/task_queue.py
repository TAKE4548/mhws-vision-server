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
from src.core.schemas import AnalysisJobStatus, TalismanOut, ROIProfile, AnalysisConfig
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
        # Create model and save basic data
        model = ROIProfileModel(
            name=profile.name,
            description=profile.description,
            resolution_w=profile.resolution.width,
            resolution_h=profile.resolution.height,
            parent_window=profile.parent_window.model_dump(),
            rarity=profile.rarity.model_dump(),
            slots=[s.model_dump() for s in profile.slots],
            skills=[s.model_dump() for s in profile.skills],
            normalization=profile.normalization.model_dump() if profile.normalization else None
        )
        
        # Handle reference image capture if job_id is provided
        if profile.job_id and profile.timestamp_ms is not None:
             ref_path = await TaskManager._capture_reference_frame(db, profile.job_id, profile.timestamp_ms)
             if ref_path:
                 model.reference_image_path = ref_path

        db.add(model)
        await db.commit()
        await db.refresh(model)
        return model

    @staticmethod
    async def update_roi_profile(db: AsyncSession, profile_id: str, profile: ROIProfile) -> Optional[ROIProfileModel]:
        result = await db.execute(select(ROIProfileModel).where(ROIProfileModel.profile_id == profile_id))
        model = result.scalar_one_or_none()
        if not model:
            return None
        
        model.name = profile.name
        model.description = profile.description
        model.resolution_w = profile.resolution.width
        model.resolution_h = profile.resolution.height
        model.parent_window = profile.parent_window.model_dump()
        model.rarity = profile.rarity.model_dump()
        model.slots = [s.model_dump() for s in profile.slots]
        model.skills = [s.model_dump() for s in profile.skills]
        model.normalization = profile.normalization.model_dump() if profile.normalization else None
        
        # Update reference image if requested
        if profile.job_id and profile.timestamp_ms is not None:
             ref_path = await TaskManager._capture_reference_frame(db, profile.job_id, profile.timestamp_ms)
             if ref_path:
                 # Delete old one if exists? (Optional but good)
                 model.reference_image_path = ref_path

        await db.commit()
        await db.refresh(model)
        return model

    @staticmethod
    async def delete_roi_profile(db: AsyncSession, profile_id: str) -> bool:
        result = await db.execute(select(ROIProfileModel).where(ROIProfileModel.profile_id == profile_id))
        model = result.scalar_one_or_none()
        if not model:
            return False
        
        # Delete reference image file if exists
        if model.reference_image_path:
            p = Path(model.reference_image_path)
            if p.exists():
                try:
                    p.unlink()
                except:
                    pass

        db.delete(model)
        await db.commit()
        return True

    @staticmethod
    async def get_roi_profile_by_id(db: AsyncSession, profile_id: str) -> Optional[ROIProfileModel]:
        result = await db.execute(select(ROIProfileModel).where(ROIProfileModel.profile_id == profile_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def _capture_reference_frame(db: AsyncSession, job_id: str, timestamp_ms: int) -> Optional[str]:
        """Helper to capture a reference frame and save it permanently."""
        job_res = await db.execute(select(JobModel).where(JobModel.job_id == job_id))
        job = job_res.scalar_one_or_none()
        if not job or not Path(job.video_path).exists():
            return None
        
        cap = cv2.VideoCapture(job.video_path)
        try:
            cap.set(cv2.CAP_PROP_POS_MSEC, timestamp_ms)
            ret, frame = cap.read()
            if ret:
                ref_dir = Path("assets/reference")
                ref_dir.mkdir(parents=True, exist_ok=True)
                filename = f"ref_{uuid.uuid4().hex}.webp"
                target_path = ref_dir / filename
                cv2.imwrite(str(target_path), frame, [cv2.IMWRITE_WEBP_QUALITY, 90])
                return str(target_path)
        finally:
            cap.release()
        return None

    @staticmethod
    async def prepare_calibration_sample(file_path: str, timestamp_ms: int = 0) -> dict:
        """
        Extract a sample frame from a video or image file for calibration.
        Returns temporary reference image info.
        """
        cap = cv2.VideoCapture(file_path)
        try:
            if not cap.isOpened():
                raise Exception("Failed to open file")
            
            # For image files, timestamp_ms is ignored
            cap.set(cv2.CAP_PROP_POS_MSEC, timestamp_ms)
            ret, frame = cap.read()
            if not ret:
                # Try reading the first frame if timestamp seek failed
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, frame = cap.read()
                
            if not ret:
                raise Exception("Failed to read frame")
            
            h, w = frame.shape[:2]
            
            # Create a temporary 'preparation' job of sorts, or just save a temp image
            # Here we'll return a temp URL. We need a way to serve this for FE.
            # Using 'assets/temp' for now.
            temp_dir = Path("assets/temp")
            temp_dir.mkdir(parents=True, exist_ok=True)
            
            temp_id = str(uuid.uuid4())
            filename = f"pre_{temp_id}.webp"
            save_path = temp_dir / filename
            cv2.imwrite(str(save_path), frame, [cv2.IMWRITE_WEBP_QUALITY, 90])
            
            return {
                "temp_id": temp_id,
                "filename": filename,
                "width": w,
                "height": h,
                "save_path": str(save_path)
            }
        finally:
            cap.release()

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
    
def clip_rect(x, y, w, h, frame_w, frame_h):
    """
    Clip ROI to frame boundaries.
    """
    nx = max(0, min(x, frame_w - 1))
    ny = max(0, min(y, frame_h - 1))
    nw = max(1, min(w, frame_w - nx))
    nh = max(1, min(h, frame_h - ny))
    return nx, ny, nw, nh

async def run_analysis_task(
    job_id: str, 
    video_path: str, 
    profile_id: Optional[str] = None, 
    custom_roi: Optional[ROIProfile] = None,
    analysis_config: Optional[AnalysisConfig] = None
):
    """
    Background task to process video and save results to DB.
    Enhanced with cancellation check and SSE event emission.
    """
    from src.services.events import event_manager
    logger.info(f"Starting background task for job {job_id} with profile {profile_id}, config: {analysis_config}")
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
            
            # Fetch profile if provided or use custom_roi
            roi_profile = custom_roi
            if not roi_profile and profile_id:
                res = await db.execute(select(ROIProfileModel).where(ROIProfileModel.profile_id == profile_id))
                roi_profile = res.scalar_one_or_none()
                if roi_profile:
                    logger.info(f"Loaded ROI profile: {roi_profile.name}")
            elif roi_profile:
                logger.info(f"Using custom ROI profile for job {job_id}")
            
            cap = cv2.VideoCapture(video_path)
            try:
                if not cap.isOpened():
                    raise Exception(f"Failed to open video: {video_path}")
                
                total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                frames_processed = 0
                found_talismans = 0
                
                fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
                scroll_pace = analysis_config.scroll_pace_seconds if analysis_config else 0.3
                stillness_threshold = analysis_config.stillness_threshold if analysis_config else 0.01
                skip_frames = analysis_config.skip_frames if analysis_config else 0
                min_still_frames = max(1, int((fps * scroll_pace) / (skip_frames + 1)))
                
                v_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                v_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                print(f"\n[DIAGNOSIS] === Analysis Started ===")
                print(f"[DIAGNOSIS] Job ID: {job_id}")
                print(f"[DIAGNOSIS] Parameters: FPS={fps}, ScrollPace={scroll_pace}s, MinStillFrames={min_still_frames}, Threshold={stillness_threshold}")
                print(f"[DIAGNOSIS] Video Size: {v_w}x{v_h}")
                
                logger.info(f"Analysis parameters: FPS={fps}, ScrollPace={scroll_pace}s, MinStillFrames={min_still_frames}, Threshold={stillness_threshold}")
                
                prev_roi_frame = None
                still_frame_count = 0
                extracted_in_this_stop = False
                # Determine ROI rectangle for difference calculation (using the whole parent window)
                roi_rect = None
                if roi_profile:
                    pw = roi_profile.parent_window
                    
                    # Extract parent window coordinates
                    if hasattr(pw, "x"):
                        roi_rect = (pw.x, pw.y, pw.w, pw.h)
                    elif isinstance(pw, dict):
                        roi_rect = (pw.get("x", 0), pw.get("y", 0), pw.get("w"), pw.get("h"))
                    
                    if roi_rect and any(v is None for v in roi_rect):
                        roi_rect = None
                    
                    if roi_rect:
                        rx, ry, rw, rh = roi_rect
                        clipped = clip_rect(rx, ry, rw, rh, v_w, v_h)
                        if clipped != (rx, ry, rw, rh):
                            logger.info(f"[DIAGNOSIS] ROI Clipped: {(rx, ry, rw, rh)} -> {clipped}")
                            roi_rect = clipped
                        
                        logger.info(f"Using ROI for stillness detection: {roi_rect}")
                else:
                    logger.warning("No valid ROI found for stillness detection. Falling back to fixed skip.")

                while True:
                    # 1. CHECK FOR CANCELLATION
                    if frames_processed % 30 == 0: # Check every 30 frames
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
                    
                    # 2. STILLNESS DETECTION
                    is_still = False
                    if roi_rect:
                        x, y, w, h = roi_rect
                        fh, fw = frame.shape[:2]
                        # Ensure ROI is within frame bounds
                        if x >= 0 and y >= 0 and x + w <= fw and y + h <= fh:
                            curr_roi = frame[y:y+h, x:x+w]
                            # Convert to grayscale for faster comparison
                            curr_roi_gray = cv2.cvtColor(curr_roi, cv2.COLOR_BGR2GRAY)
                            
                            if prev_roi_frame is not None:
                                diff = cv2.absdiff(curr_roi_gray, prev_roi_frame)
                                mean_diff = diff.mean() / 255.0

                                is_still_now = mean_diff < stillness_threshold

                                if frames_processed % 10 == 0:
                                    print(f"[DIAGNOSIS] Frame {frames_processed}: MeanDiff={mean_diff:.6f}, Threshold={stillness_threshold}, StillNow={is_still_now}")

                                if is_still_now:
                                    still_frame_count += 1
                                else:
                                    still_frame_count = 0
                                    extracted_in_this_stop = False
                                
                                # Debug log for stillness detection (sampled)
                                if frames_processed % 10 == 0:
                                    logger.debug(f"Stillness check: mean_diff={mean_diff:.6f}, threshold={stillness_threshold}, count={still_frame_count}")
                            
                            prev_roi_frame = curr_roi_gray
                        else:
                            # ROI out of bounds, fallback to fixed skip
                            if frames_processed % 300 == 0: 
                                still_frame_count = min_still_frames # Force trigger
                            else:
                                still_frame_count = 0
                    else:
                        # No ROI, fallback to fixed skip
                        if frames_processed % 300 == 0:
                            still_frame_count = min_still_frames # Force trigger
                        else:
                            still_frame_count = 0

                    # 3. EXTRACTION CONTROL
                    should_analyze = False
                    if still_frame_count >= min_still_frames and not extracted_in_this_stop:
                        should_analyze = True
                        extracted_in_this_stop = True

                    if should_analyze:
                        # 2. EMIT EVENT: capture_extracted
                        temp_capture_id = f"{job_id}_{found_talismans}"
                        await event_manager.publish(job_id, "capture_extracted", {"capture_id": temp_capture_id})

                        # Save ROI image for debugging
                        if roi_rect:
                            debug_dir = Path("assets/debug/stillness")
                            debug_dir.mkdir(parents=True, exist_ok=True)
                            rx, ry, rw, rh = roi_rect
                            curr_roi = frame[ry:ry+rh, rx:rx+rw]
                            debug_path = debug_dir / f"{job_id}_{frames_processed}.webp"
                            cv2.imwrite(str(debug_path), curr_roi, [cv2.IMWRITE_WEBP_QUALITY, 90])
                            logger.debug(f"Saved debug ROI: {debug_path}")

                        # Run vision analysis on the frame
                        talisman = await vision.analyze_frame(frame, capture_id=temp_capture_id, config=roi_profile)
                        
                        # 3. SAVE TO DB
                        new_talisman = TalismanModel(
                            capture_id=temp_capture_id,
                            job_id=job_id,
                            rarity=talisman.rarity.value,
                            slots=talisman.slots.value,
                            skills=[s.model_dump() for s in talisman.skills],
                            slots_crop_b64=talisman.slots_crop_b64,
                            confidence=talisman.confidence,
                            validation_status=talisman.validation_status.value,
                            image_url=talisman.image_url
                        )
                        db.add(new_talisman)
                        found_talismans += 1
                        
                        # 4. EMIT EVENT: talisman_analyzed
                        await event_manager.publish(job_id, "talisman_analyzed", talisman.model_dump())
                        
                        # Update DB and notify progress
                        progress = min(frames_processed / total_frames, 0.99)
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
                    
                    # Periodic progress update even if not extracting
                    elif frames_processed % 100 == 0:
                        progress = min(frames_processed / total_frames, 0.99)
                        await db.execute(
                            update(JobModel)
                            .where(JobModel.job_id == job_id)
                            .values(progress=progress)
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
                        progress=1.0,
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
            p = Path(video_path)
            if p.exists() and "uploads" in video_path:
                try:
                    p.unlink()
                    logger.info(f"Deleted temporary file: {video_path}")
                except Exception as cleanup_err:
                    logger.warning(f"Failed to delete {video_path}: {cleanup_err}")
