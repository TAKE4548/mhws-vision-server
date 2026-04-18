from fastapi import APIRouter
from src.api.v1.endpoints import analyze, talismans

api_router = APIRouter()
api_router.include_router(analyze.router, tags=["analyze"])
api_router.include_router(talismans.router, tags=["talismans"])
