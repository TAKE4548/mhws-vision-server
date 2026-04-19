from fastapi import APIRouter
from src.api.v1.endpoints import analyze, talismans, vision, config

api_router = APIRouter()
api_router.include_router(analyze.router, prefix="/analyze", tags=["analyze"])
api_router.include_router(talismans.router, tags=["talismans"])
api_router.include_router(vision.router, prefix="/vision", tags=["vision"])
api_router.include_router(config.router, prefix="/config", tags=["config"])
