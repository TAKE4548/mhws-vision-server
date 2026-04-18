from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from src.core.schemas import TalismanOut, CommonResponse, TalismanUpdate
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
            rarity=updated_talisman.rarity,
            slots=updated_talisman.slots,
            skills=updated_talisman.skills,
            confidence=updated_talisman.confidence,
            validation_status=updated_talisman.validation_status
        )
    )
