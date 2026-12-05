from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.config import settings
from app.db import create_db
from app.routers import damages, misc, trips
from app.services.detector import load_yolo
from app.services.pipeline import fail_interrupted_trips


@asynccontextmanager
async def lifespan(_: FastAPI):
    create_db()
    fail_interrupted_trips()
    if settings.detector == "yolo":
        load_yolo(settings.model_path)  # fail at startup, not on the first trip, if the model is missing
    yield


app = FastAPI(
    title="RupAI API",
    description="Uočavanje putnih oštećenja uz AI",
    version=__version__,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(misc.router)
app.include_router(damages.router)
app.include_router(trips.router)

# Frame crops: /media/frames/88.jpg -> <DATA_DIR>/frames/88.jpg. Only this folder is public,
# never the database or the uploaded videos.
FRAMES_DIR = settings.data_dir / "frames"
FRAMES_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/media/frames", StaticFiles(directory=FRAMES_DIR), name="frames")
