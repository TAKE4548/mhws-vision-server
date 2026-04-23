from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from src.core.schemas import TalismanOut, CommonResponse, TalismanUpdate, ConfidenceValueInt, ConfidenceValueListInt
from src.db.database import get_db
from src.services.task_queue import TaskManager
from src.core.config import settings


router = APIRouter()

@router.get("/talismans", response_model=CommonResponse[List[TalismanOut]])
async def list_talismans(
    job_id: Optional[str] = None, 
    db: AsyncSession = Depends(get_db)
):
    """
    Get all analyzed talismans.
    """
    talismans = await TaskManager.get_all_talismans(db, job_id=job_id)

    
    return CommonResponse(
        data=[
            TalismanOut(
                capture_id=t.capture_id,
                rarity=ConfidenceValueInt(value=t.rarity, confidence=1.0),
                slots=ConfidenceValueListInt(value=t.slots, confidence=1.0),
                skills=t.skills,
                slots_crop_b64=t.slots_crop_b64,
                image_url=t.image_url or f"{settings.API_BASE_URL}/assets/crops/{t.capture_id}.webp",

                confidence=t.confidence,
                validation_status=t.validation_status
            )

            for t in talismans
        ]
    )

@router.patch("/talismans/{capture_id}", response_model=CommonResponse[TalismanOut])
async def update_talisman(
    capture_id: str,
    update_data: TalismanUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    Manually update a talisman's information.
    """
    updated_talisman = await TaskManager.update_talisman(
        db, capture_id, update_data.model_dump(exclude_unset=True)
    )
    
    if not updated_talisman:
        raise HTTPException(status_code=404, detail="Talisman not found")
        
    return CommonResponse(
        data=TalismanOut(
            capture_id=updated_talisman.capture_id,
            rarity=ConfidenceValueInt(value=updated_talisman.rarity, confidence=1.0),
            slots=ConfidenceValueListInt(value=updated_talisman.slots, confidence=1.0),
            skills=updated_talisman.skills,
            slots_crop_b64=updated_talisman.slots_crop_b64,
            image_url=updated_talisman.image_url or f"{settings.API_BASE_URL}/assets/crops/{updated_talisman.capture_id}.webp",
            confidence=updated_talisman.confidence,

            validation_status=updated_talisman.validation_status
        )

    )
