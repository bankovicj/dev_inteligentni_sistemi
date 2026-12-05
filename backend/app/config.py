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
    # Detections below this confidence are dropped. Near the model's best F1 on the test split (0.22):
    # a damage is seen in several frames and reports need a confirmation, so recall matters more
    detection_conf: float = 0.25
    sample_fps: float = 2.0  # video frames analysed per second

    # Reverse geocoding (street, district, road type)
    geocoder: Literal["none", "nominatim"] = "none"
    nominatim_user_agent: str = "rupai-student-mvp"  # Nominatim requires an app identifier

    # Automatic report: damage must be severe enough AND confirmed (shock or several trips)
    auto_report_enabled: bool = True
    auto_report_min_severity: float = 65.0
    auto_report_min_trips: int = 2


settings = Settings()


# ---- Algorithm parameters (calibrated on demo trips; change here, not in code) ----

# Detector
IMG_SIZE = 640  # model input size

# Accelerometer shocks
SHOCK_THRESHOLD_MS2 = 3.0  # |a_dyn| above this is a shock (a_dyn = |a| minus its running median)
SHOCK_MEDIAN_WINDOW_S = 1.0  # running median window that removes gravity and slow changes
SHOCK_MERGE_S = 0.3  # peaks closer than this are one shock

# Sensor fusion
SHOCK_WINDOW_S = 3.0  # after a detection at t, look for a shock in [t, t + this]
LOOKAHEAD_M = 8.0  # how far ahead of the car a damage seen in the frame is, on average
MIN_SPEED_MPS = 1.0  # frames below this speed are skipped (car stands, same view repeats)

# Clustering
CLUSTER_RADIUS_M = 10.0  # a detection joins the nearest damage of the same group within this radius

# "Probably fixed": trips that looked at a known damage and did not see it
PASS_RADIUS_M = 10.0  # a damage this close to a point the camera looked at counts as passed
FIXED_SUGGEST_MISSES = 2  # consecutive misses before suggesting 'fixed' (one miss can be the model's fault)

# Severity (0-100) = 100 * sum(weight * signal), signals normalized to 0-1
SEVERITY_WEIGHTS = {"class": 0.35, "size": 0.30, "shock": 0.25, "confirm": 0.10}
CLASS_WEIGHTS = {"pothole": 1.0, "alligator_crack": 0.7, "transverse_crack": 0.5, "longitudinal_crack": 0.4}
SIZE_FULL_AREA_RATIO = 0.05  # bbox covering 5 % of the frame or more = maximum size signal
SHOCK_MIN_MS2 = 3.0  # shock signal is 0 at this magnitude ...
SHOCK_FULL_MS2 = 10.0  # ... and 1 at this one
CONFIRM_FULL_TRIPS = 4  # seen in 1 trip = 0, in this many or more = 1
SEVERITY_LOW_MAX = 35.0  # below: low
SEVERITY_HIGH_MIN = 65.0  # above: high; in between: medium

# Priority = severity * (0.6 + 0.4 * road weight); road type stands in for traffic volume
ROAD_WEIGHTS = {"primary": 1.0, "secondary": 0.85, "tertiary": 0.7, "residential": 0.55, "other": 0.5, "unknown": 0.5}

# Reverse geocoding
NOMINATIM_URL = "https://nominatim.openstreetmap.org/reverse"
NOMINATIM_MIN_INTERVAL_S = 1.0  # Nominatim usage policy: at most 1 request per second
GEOCODE_CACHE_DECIMALS = 4  # cache key: coordinates rounded to 4 decimals (~10 m)

# Reports
REPORT_TIMEZONE = "Europe/Belgrade"  # dates in report texts are local time

# API
MAX_UPLOAD_MB = 300  # max video size
MAX_IMAGE_MB = 20  # max image size for single-image detection
ROUTE_MAX_POINTS = 500  # GPS points returned for a trip route
