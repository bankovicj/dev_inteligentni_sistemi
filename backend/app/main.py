from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.config import settings
from app.db import create_db
from app.routers import damages, misc


@asynccontextmanager
async def lifespan(_: FastAPI):
    create_db()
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

# Frame crops: /media/frames/88.jpg -> <DATA_DIR>/frames/88.jpg. Only this folder is public,
# never the database or the uploaded videos.
FRAMES_DIR = settings.data_dir / "frames"
FRAMES_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/media/frames", StaticFiles(directory=FRAMES_DIR), name="frames")
