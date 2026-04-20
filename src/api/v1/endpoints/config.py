from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Dict, Any
import logging

from src.db.database import get_db
from src.core.schemas import ROIProfile, CommonResponse
from src.services.task_queue import TaskManager

router = APIRouter()
logger = logging.getLogger(__name__)

def profile_to_dict(p: Any) -> Dict[str, Any]:
    import os
    ref_url = None
    if p.reference_image_path:
        ref_url = f"/assets/reference/{os.path.basename(p.reference_image_path)}"
        
    return {
        "profile_id": p.profile_id,
        "name": p.name,
        "description": p.description,
        "reference_image_url": ref_url,
        "resolution": {"width": p.resolution_w, "height": p.resolution_h},
        "parent_window": p.parent_window,
        "rarity": p.rarity,
        "slots": p.slots,
        "skills": p.skills,
        "normalization": p.normalization,
        "created_at": p.created_at.isoformat(),
        "updated_at": p.updated_at.isoformat() if hasattr(p, "updated_at") and p.updated_at else None
    }

@router.get("/roi/profiles", response_model=CommonResponse[List[Dict[str, Any]]])
async def list_roi_profiles(db: AsyncSession = Depends(get_db)):
    """
    List all saved ROI calibration profiles from DB.
    """
    profiles = await TaskManager.get_all_roi_profiles(db)
    data = [profile_to_dict(p) for p in profiles]
    return CommonResponse(data=data)

@router.post("/roi/profiles", response_model=CommonResponse[Dict[str, Any]], status_code=status.HTTP_201_CREATED)
async def save_roi_profile(profile: ROIProfile, db: AsyncSession = Depends(get_db)):
    """
    Save a new ROI calibration profile to DB.
    """
    try:
        model = await TaskManager.save_roi_profile(db, profile)
        return CommonResponse(data=profile_to_dict(model))
    except Exception as e:
        logger.error(f"Failed to save ROI profile: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to save ROI profile: {str(e)}")

@router.put("/roi/profiles/{profile_id}", response_model=CommonResponse[Dict[str, Any]])
async def update_roi_profile(profile_id: str, profile: ROIProfile, db: AsyncSession = Depends(get_db)):
    """
    Update an existing ROI calibration profile.
    """
    try:
        model = await TaskManager.update_roi_profile(db, profile_id, profile)
        if not model:
            raise HTTPException(status_code=404, detail="Profile not found")
        return CommonResponse(data=profile_to_dict(model))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update ROI profile: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update ROI profile: {str(e)}")

@router.delete("/roi/profiles/{profile_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_roi_profile(profile_id: str, db: AsyncSession = Depends(get_db)):
    """
    Delete an ROI calibration profile.
    """
    success = await TaskManager.delete_roi_profile(db, profile_id)
    if not success:
        raise HTTPException(status_code=404, detail="Profile not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@router.get("/roi/profiles/default", response_model=CommonResponse[List[Dict[str, Any]]])
async def get_default_roi_profiles():
    """
    Get system default ROI calibration profiles from static JSON files.
    """
    profiles = await TaskManager.get_default_roi_profiles()
    return CommonResponse(data=profiles)

@router.get("/master-data", response_model=CommonResponse[Dict[str, Any]])
async def get_master_data():
    """
    Get game master data for talisman correction.
    """
    # This might be moved to a separate service later
    import json
    from pathlib import Path
    master_file = Path("src/data/talisman_master.json")
    if not master_file.exists():
        raise HTTPException(status_code=404, detail="Master data file not found")
    
    try:
        with open(master_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        # Extract unique skill names from all groups
        all_skills = set()
        groups = data.get("groups", {})
        for group_data in groups.values():
            all_skills.update(group_data.keys())
        
        # Format response as per openapi.yaml
        result = {
            "skills": sorted(list(all_skills)),
            "rarity_range": {"min": 1, "max": 12}, 
            "slot_max_level": 4
        }
        return CommonResponse(data=result)
    except Exception as e:
        logger.error(f"Failed to load master data: {e}")
        raise HTTPException(status_code=500, detail="Failed to load master data")
