from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import String, Float, Integer, JSON, DateTime
from datetime import datetime
from typing import Optional
import uuid
from src.core.config import settings

# Database setup
engine = create_async_engine(settings.DATABASE_URL)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

class Base(DeclarativeBase):
    pass

class JobModel(Base):
    __tablename__ = "analysis_jobs"
    
    job_id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    video_path: Mapped[Optional[str]] = mapped_column(String, nullable=True) # Added for REQ-007
    status: Mapped[str] = mapped_column(String, default="pending")
    profile_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    progress: Mapped[float] = mapped_column(Float, default=0.0)
    message: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    result_json: Mapped[Optional[str]] = mapped_column(String, nullable=True) # Result storage
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class TalismanModel(Base):
    __tablename__ = "talismans"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    capture_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    job_id: Mapped[str] = mapped_column(String, index=True)
    rarity: Mapped[int] = mapped_column(Integer)
    slots: Mapped[list] = mapped_column(JSON) # e.g. [3, 2, 1]
    skills: Mapped[list] = mapped_column(JSON) # e.g. [{"name": "Attack", "level": 3}, ...]
    slots_crop_b64: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    confidence: Mapped[float] = mapped_column(Float)
    validation_status: Mapped[str] = mapped_column(String)
    image_url: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class ROIProfileModel(Base):
    __tablename__ = "roi_profiles"
    
    profile_id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String)
    description: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    reference_image_path: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    resolution_w: Mapped[int] = mapped_column(Integer)
    resolution_h: Mapped[int] = mapped_column(Integer)
    parent_window: Mapped[dict] = mapped_column(JSON)
    rarity: Mapped[dict] = mapped_column(JSON)
    slots: Mapped[list] = mapped_column(JSON)
    skills: Mapped[list] = mapped_column(JSON)
    normalization: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
