from __future__ import annotations
from pydantic import BaseModel, UUID4, Field
from typing import List, Optional, Any, Generic, TypeVar
from enum import Enum

T = TypeVar("T")

class ValidationStatus(str, Enum):
    PROCESSING = "processing"
    VALID = "valid"
    NEEDS_SELECTION = "needs_selection"
    ERROR = "error"

class SkillInfo(BaseModel):
    name: str
    level: int
    confidence: float = 1.0
    crop_b64: Optional[str] = None
    lv_crop_b64: Optional[str] = None

class ConfidenceValueInt(BaseModel):
    value: int
    confidence: float = 1.0

class ConfidenceValueListInt(BaseModel):
    value: List[int]
    confidence: float = 1.0

class TalismanBase(BaseModel):
    rarity: ConfidenceValueInt
    slots: ConfidenceValueListInt
    skills: List[SkillInfo]
    slots_crop_b64: Optional[str] = None
    image_url: Optional[str] = None
    confidence: float = Field(ge=0.0, le=1.0)
    validation_status: ValidationStatus


class TalismanOut(TalismanBase):
    capture_id: str

class TalismanUpdate(BaseModel):
    rarity: Optional[int] = None
    slots: Optional[List[int]] = None
    skills: Optional[List[SkillInfo]] = None
    validation_status: Optional[ValidationStatus] = None
    
class AnalysisJobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class AnalysisConfig(BaseModel):
    scroll_pace_seconds: float = Field(default=0.3, description="Minimum consecutive frame count duration for analysis (seconds).")
    stillness_threshold: float = Field(default=0.01, description="Threshold for frame difference to detect stillness.")
    skip_frames: int = Field(default=0, description="Number of frames to skip between analysis checks.")

class AnalysisStartRequest(BaseModel):
    profile_id: Optional[str] = None
    custom_roi: Optional[ROIProfile] = None
    analysis_config: Optional[AnalysisConfig] = None

class AnalysisJobResponse(BaseModel):
    job_id: str
    status: AnalysisJobStatus
    progress: float = Field(default=0.0, ge=0.0, le=1.0)
    message: Optional[str] = None

class CommonResponse(BaseModel, Generic[T]):
    status: str = "success"
    data: Optional[T] = None
    message: Optional[str] = None

# --- ROI Calibration Schemas ---

class Rect(BaseModel):
    x: int
    y: int
    w: int
    h: int

class RelativeRect(BaseModel):
    x_rel: int
    y_rel: int
    w: int
    h: int

class Point(BaseModel):
    x_rel: int
    y_rel: int

class SlotROI(BaseModel):
    id: int
    icon: RelativeRect
    level: RelativeRect

class SkillROI(BaseModel):
    id: int
    name: RelativeRect
    level: RelativeRect

class NormalizationPoints(BaseModel):
    bg_point: Point
    frame_point: Point

class Resolution(BaseModel):
    width: int
    height: int

class ROIProfile(BaseModel):
    profile_id: Optional[str] = None
    name: str
    description: Optional[str] = None
    reference_image_url: Optional[str] = None
    job_id: Optional[str] = None
    timestamp_ms: Optional[int] = None
    resolution: Resolution
    parent_window: Rect
    rarity: RelativeRect
    slots: List[SlotROI] = Field(..., min_length=3, max_length=3)
    skills: List[SkillROI] = Field(..., min_length=3, max_length=3)
    normalization: Optional[NormalizationPoints] = None
