import asyncio
import logging
from typing import List, Dict, Any
import numpy as np
import cv2
from src.vision.inference_engine import InferenceEngine
from src.core.schemas import TalismanOut, ValidationStatus, SkillInfo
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

    async def analyze_frame(self, frame: np.ndarray) -> TalismanOut:
        """
        Analyzes a single frame using the InferenceEngine.
        Uses a semaphore to prevent resource exhaustion.
        """
        async with self._semaphore:
            # InferenceEngine.pipeline.process is a synchronous call
            # We run it in a thread to avoid blocking the event loop
            loop = asyncio.get_event_loop()
            result_dict = await loop.run_in_executor(None, self._engine.pipeline.process, frame)
            
            return self._map_to_talisman_out(result_dict)

    def _map_to_talisman_out(self, data: Dict[str, Any]) -> TalismanOut:
        """Maps InferenceEngine dictionary output to TalismanOut Pydantic model."""
        # Convert slots: list of Level (e.g. [{"level": 3, ...}, ...]) to list of int
        slots = [s.get("level", 0) for s in data.get("slots", [])] if isinstance(data.get("slots"), list) else []
        
        # Convert skills: list of dict
        skills = [
            SkillInfo(name=s.get("name", "Unknown"), level=s.get("level", 0))
            for s in data.get("skills", [])
        ]
        
        # Determine status
        raw_status = data.get("status", "error")
        validation_status = ValidationStatus.ERROR
        if raw_status == "valid":
            validation_status = ValidationStatus.VALID
        elif raw_status == "needs_selection":
            validation_status = ValidationStatus.NEEDS_SELECTION
            
        return TalismanOut(
            capture_id=data.get("capture_id", "temp_id"), # Should be generated if missing
            rarity=data.get("rarity", 1),
            slots=slots,
            skills=skills,
            confidence=data.get("weighted_confidence", 0.0),
            validation_status=validation_status
        )

# Global singleton instance
vision_service = None

def get_vision_service() -> VisionService:
    global vision_service
    if vision_service is None:
        vision_service = VisionService()
    return vision_service
