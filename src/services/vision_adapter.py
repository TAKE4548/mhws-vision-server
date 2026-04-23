import asyncio
import logging
from typing import List, Dict, Any, Optional
import numpy as np
import cv2
from src.vision.inference_engine import InferenceEngine
from src.core.schemas import TalismanOut, ValidationStatus, SkillInfo, ConfidenceValueInt, ConfidenceValueListInt
from src.core.config import settings

logger = logging.getLogger(__name__)

class VisionService:
    _instance = None
    _engine = None
    _semaphore = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(VisionService, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if VisionService._engine is None:
            logger.info("Initializing VisionService InferenceEngine...")
            # Note: master_path and model_name should come from settings
            VisionService._engine = InferenceEngine(
                model_name=settings.load_vision_config().engine.model_name,
                master_path=str(settings.MASTER_DATA_PATH)
            )
            VisionService._semaphore = asyncio.Semaphore(settings.MAX_PARALLEL_JOBS)
            logger.info("VisionService initialized.")

    async def analyze_frame(self, frame: np.ndarray, capture_id: Optional[str] = None, config: Optional[Any] = None) -> TalismanOut:
        """
        Analyzes a single frame using the InferenceEngine.
        Uses a semaphore to prevent resource exhaustion.
        """
        async with self._semaphore:
            # If no config is provided (e.g. debug), load default config from settings
            # Otherwise, use the provided ROIProfile
            if config is None:
                config = settings.load_vision_config()
            
            loop = asyncio.get_event_loop()
            result_dict = await loop.run_in_executor(
                None, 
                self._engine.pipeline.process, 
                frame, 
                config
            )
            
            # 2. Extract capture_id for file naming
            final_capture_id = capture_id or result_dict.get("capture_id") or result_dict.get("id", "temp_id")
            
            # 3. Save frame as static asset for frontend
            # The directory should be ensured by main.py, but we check here too for safety
            from pathlib import Path
            save_path = Path("src/assets/crops") / f"{final_capture_id}.webp"
            save_path.parent.mkdir(parents=True, exist_ok=True)
            
            try:
                # Save as WebP with good quality
                await loop.run_in_executor(None, lambda: cv2.imwrite(str(save_path), frame, [cv2.IMWRITE_WEBP_QUALITY, 90]))
                logger.info(f"Saved talisman crop to {save_path}")
            except Exception as e:
                logger.error(f"Failed to save talisman crop: {e}")

            return self._map_to_talisman_out(result_dict, capture_id=final_capture_id)


    def _map_to_talisman_out(self, data: Dict[str, Any], capture_id: Optional[str] = None) -> TalismanOut:
        """Maps InferenceEngine dictionary output to TalismanOut Pydantic model."""
        extracted = data.get("extracted", {})

        def _to_data_uri(b64_str: Optional[str]) -> Optional[str]:
            if b64_str and not b64_str.startswith("data:"):
                return f"data:image/png;base64,{b64_str}"
            return b64_str
        
        # Convert slots: list of Level (e.g. [{"level": 3, ...}, ...]) to list of int
        slots = [s.get("level", 0) for s in extracted.get("slots", [])] if isinstance(extracted.get("slots"), list) else []
        
        # Convert skills: list of dict
        skills = [
            SkillInfo(
                name=s.get("name", "Unknown"), 
                level=s.get("level", 0),
                confidence=s.get("confidence", 0.0),
                crop_b64=_to_data_uri(s.get("crop_b64")),
                lv_crop_b64=_to_data_uri(s.get("lv_crop_b64"))
            )
            for s in extracted.get("skills", [])
        ]
        
        # Determine status
        raw_status = data.get("validation", {}).get("skill", {}).get("status", "error")
        validation_status = ValidationStatus.ERROR
        if raw_status == "valid" or data.get("review_status") == "confirmed":
            validation_status = ValidationStatus.VALID
        elif raw_status == "needs_selection" or raw_status == "auto_corrected":
            validation_status = ValidationStatus.NEEDS_SELECTION
            
        final_capture_id = capture_id or data.get("capture_id") or data.get("id", "temp_id")

        return TalismanOut(
            capture_id=final_capture_id,
            rarity=ConfidenceValueInt(
                value=extracted.get("rarity", {}).get("value", 1),
                confidence=extracted.get("rarity", {}).get("confidence", 1.0)
            ),
            slots=ConfidenceValueListInt(
                value=slots,
                confidence=data.get("validation", {}).get("slot", {}).get("confidence", 1.0)
            ),
            skills=skills,
            slots_crop_b64=_to_data_uri(extracted.get("slots_crop_b64")),
            image_url=f"{settings.API_BASE_URL}/assets/crops/{final_capture_id}.webp", # Static served path

            confidence=data.get("overall_confidence", 0.0),
            validation_status=validation_status
        )


# Global singleton instance
vision_service = None

def get_vision_service() -> VisionService:
    global vision_service
    if vision_service is None:
        vision_service = VisionService()
    return vision_service
