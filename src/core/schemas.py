from pydantic import BaseModel, UUID4, Field
from typing import List, Optional, Any, Generic, TypeVar
from enum import Enum

T = TypeVar("T")

class ValidationStatus(str, Enum):
    VALID = "valid"
    NEEDS_SELECTION = "needs_selection"
    ERROR = "error"

class SkillInfo(BaseModel):
    name: str
    level: int

class TalismanBase(BaseModel):
    rarity: int
    slots: List[int]
    skills: List[SkillInfo]
    confidence: float = Field(ge=0.0, le=1.0)
    validation_status: ValidationStatus

class TalismanOut(TalismanBase):
    capture_id: str
    
class AnalysisJobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class AnalysisJobResponse(BaseModel):
    job_id: str
    status: AnalysisJobStatus
    progress: float = 0.0
    message: Optional[str] = None

class CommonResponse(BaseModel, Generic[T]):
    status: str = "success"
    data: Optional[T] = None
    message: Optional[str] = None

class VideoAnalysisRequest(BaseModel):
    # For now, it might be a file upload or a path
    video_path: str
