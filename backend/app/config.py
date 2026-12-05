"""Application settings.

Values come from environment variables or `backend/.env` (see `.env.example`).
Relative paths are relative to the `backend/` directory, from which the server is started.
"""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    # Storage
    data_dir: Path = Path("data")
    database_url: str = "sqlite:///data/rupai.db"
    cors_origins: str = "http://localhost:5173"  # comma-separated

    # Detector
    detector: Literal["mock", "yolo"] = "mock"
    model_path: Path = Path("weights/best.pt")
    detection_conf: float = 0.35  # detections below this confidence are dropped
    sample_fps: float = 2.0  # video frames analysed per second

    # Reverse geocoding (street, district, road type)
    geocoder: Literal["none", "nominatim"] = "none"
    nominatim_user_agent: str = "rupai-student-mvp"  # Nominatim requires an app identifier

    # Automatic report: damage must be severe enough AND confirmed (shock or several trips)
    auto_report_enabled: bool = True
    auto_report_min_severity: float = 65.0
    auto_report_min_trips: int = 2


settings = Settings()
