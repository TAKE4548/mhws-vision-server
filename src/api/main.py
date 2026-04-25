import os
# Set environment variables before any paddle-related imports
os.environ["PADDLE_DISABLE_ONEDNN"] = "1"
os.environ["FLAGS_use_mkldnn"] = "0"
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from src.api.v1.router import api_router
from src.db.database import init_db
from src.services.vision_adapter import get_vision_service
from src.core.config import settings
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Backend API for MHWs Talisman Vision Module",
    version="0.1.0",
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    logger.info("Starting up MHWs-Vision-Server...")
    # Initialize DB tables
    await init_db()
    # Pre-load Vision Service (Singleton initialization)
    try:
        get_vision_service()
    except Exception as e:
        logger.error(f"Failed to initialize VisionService at startup: {e}")

@app.get("/")
async def root():
    return {"message": "Welcome to MHWs-Vision-Server API", "version": "0.1.0"}

@app.get("/health")
async def health_check():
    return {"status": "ok"}


# Include API routes
app.include_router(api_router, prefix=settings.API_V1_STR)

# Mount static assets
# 1. Talisman crops: /assets/crops/
crops_dir = Path("assets/crops")
crops_dir.mkdir(parents=True, exist_ok=True)
app.mount("/assets/crops", StaticFiles(directory=str(crops_dir)), name="crops")

# 2. Reference images: /assets/reference/
ref_dir = Path("assets/reference")
ref_dir.mkdir(parents=True, exist_ok=True)
app.mount("/assets/reference", StaticFiles(directory=str(ref_dir)), name="reference")

# 3. Temporary preparation images: /assets/temp/
temp_dir = Path("assets/temp")
temp_dir.mkdir(parents=True, exist_ok=True)
app.mount("/assets/temp", StaticFiles(directory=str(temp_dir)), name="temp")

