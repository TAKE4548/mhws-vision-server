from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Dict, Any
import logging

from src.db.database import get_db
from src.core.schemas import ROIProfile, CommonResponse
from src.services.task_queue import TaskManager

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/roi/profiles", response_model=CommonResponse[List[Dict[str, Any]]])
async def list_roi_profiles(db: AsyncSession = Depends(get_db)):
    """
    List all saved ROI calibration profiles from DB.
    """
    profiles = await TaskManager.get_all_roi_profiles(db)
    # Convert models to dicts for JSON response
    data = []
    for p in profiles:
        data.append({
            "profile_id": p.profile_id,
            "name": p.name,
            "resolution": {"width": p.resolution_w, "height": p.resolution_h},
            "parent_window": p.parent_window,
            "rarity": p.rarity,
            "slots": p.slots,
            "skills": p.skills,
            "normalization": p.normalization,
            "created_at": p.created_at.isoformat()
        })
    return CommonResponse(data=data)

@router.post("/roi/profiles", response_model=CommonResponse[Dict[str, Any]], status_code=status.HTTP_201_CREATED)
async def save_roi_profile(profile: ROIProfile, db: AsyncSession = Depends(get_db)):
    """
    Save a new ROI calibration profile to DB.
    """
    try:
        model = await TaskManager.save_roi_profile(db, profile)
        return CommonResponse(data={
            "profile_id": model.profile_id,
            "name": model.name
        })
    except Exception as e:
        logger.error(f"Failed to save ROI profile: {e}")
        raise HTTPException(status_code=500, detail="Failed to save ROI profile")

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
