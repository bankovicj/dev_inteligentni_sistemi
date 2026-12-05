from fastapi import FastAPI

from app import __version__
from app.routers import misc

app = FastAPI(
    title="RupAI API",
    description="Uočavanje putnih oštećenja uz AI",
    version=__version__,
)

app.include_router(misc.router)
