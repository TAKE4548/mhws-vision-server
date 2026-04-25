import os
import yaml
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings
from typing import Optional
from src.data.config_schema import TalismanConfig

class Settings(BaseSettings):
    # Server Settings
    PROJECT_NAME: str = "MHWs-Vision-Server"
    API_V1_STR: str = "/api/v1"
    API_BASE_URL: str = "http://127.0.0.1:8000"
    DEBUG: bool = Field(default=False, env="DEBUG")
    CORS_ALLOWED_ORIGINS: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000"],
        env="CORS_ALLOWED_ORIGINS"
    )

    
    # Paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    DATA_DIR: Path = BASE_DIR / "src" / "data"
    DB_PATH: Path = BASE_DIR / "talisman_vision.db"
    
    # Vision Config
    VISION_CONFIG_PATH: Path = DATA_DIR / "config.yaml"
    MASTER_DATA_PATH: Path = DATA_DIR / "talisman_master.json"
    
    # Vision Service Settings
    MAX_PARALLEL_JOBS: int = 1
    
    @property
    def DATABASE_URL(self) -> str:
        return f"sqlite+aiosqlite:///{self.DB_PATH}"

    def load_vision_config(self) -> TalismanConfig:
        if not self.VISION_CONFIG_PATH.exists():
            return TalismanConfig()
        
        with open(self.VISION_CONFIG_PATH, "r", encoding="utf-8") as f:
            config_dict = yaml.safe_load(f)
            return TalismanConfig(**config_dict)

settings = Settings()
