from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from src.core.schemas import TalismanOut, CommonResponse
from src.db.database import get_db
from src.services.task_queue import TaskManager

router = APIRouter()

@router.get("/talismans", response_model=CommonResponse[List[TalismanOut]])
async def list_talismans(db: AsyncSession = Depends(get_db)):
    """
    Get all analyzed talismans.
    """
    talismans = await TaskManager.get_all_talismans(db)
    
    return CommonResponse(
        data=[
            TalismanOut(
                capture_id=t.capture_id,
                rarity=t.rarity,
                slots=t.slots,
                skills=t.skills,
                confidence=t.confidence,
                validation_status=t.validation_status
            )
            for t in talismans
        ]
    )
