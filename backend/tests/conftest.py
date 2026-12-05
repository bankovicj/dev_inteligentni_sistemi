"""Tests run against a throwaway data folder and database, always in mock mode."""

import os
import shutil
import tempfile
from pathlib import Path

_DATA = Path(tempfile.mkdtemp(prefix="rupai-test-"))
os.environ.update({
    "DATA_DIR": str(_DATA),
    "DATABASE_URL": f"sqlite:///{_DATA / 'rupai.db'}",
    "DETECTOR": "mock",
    "GEOCODER": "none",
})

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlmodel import Session, SQLModel  # noqa: E402

from app.db import create_db, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def data_dir() -> Path:
    return _DATA


@pytest.fixture(autouse=True)
def clean_db():
    """Empty tables and data folders before every test."""
    SQLModel.metadata.drop_all(engine)
    for sub in ("uploads", "frames"):
        shutil.rmtree(_DATA / sub, ignore_errors=True)
    create_db()
    yield


def _make_video(path: Path, seconds: float = 20, fps: float = 10, size=(320, 180), fourcc: str = "mp4v") -> Path:
    """Small synthetic video: gray frames with their index written on them."""
    out = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*fourcc), fps, size)
    assert out.isOpened(), f"cannot write {fourcc}"
    for i in range(int(seconds * fps)):
        frame = np.full((size[1], size[0], 3), 90, np.uint8)
        cv2.putText(frame, str(i), (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        out.write(frame)
    out.release()
    return path


@pytest.fixture(scope="session")
def make_video():
    return _make_video


@pytest.fixture
def session():
    with Session(engine) as s:
        yield s


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def pytest_sessionfinish(session, exitstatus):
    engine.dispose()
    shutil.rmtree(_DATA, ignore_errors=True)
