"""Copy a trip from the database (video + telemetry) into a test-trip folder.

    python -m tools.export_trip 7 ../sample_data/trips/bulevar-1

The folder gets video.<ext> and telemetry.json. ground_truth.json is written by hand,
by watching the video. The video stays out of git (shared separately).
"""

import argparse
import shutil
from pathlib import Path

from sqlmodel import Session

from app.config import settings
from app.db import engine
from app.models import Trip


def export_trip(trip_id: int, dest: Path, force: bool = False) -> list[Path]:
    """Copy the trip's files into `dest`; refuses to overwrite unless `force`. Returns the written files."""
    with Session(engine) as session:
        trip = session.get(Trip, trip_id)
    if trip is None:
        raise ValueError(f"Vožnja {trip_id} ne postoji")
    video = settings.data_dir / trip.video_path
    telemetry = settings.data_dir / trip.telemetry_path
    if not trip.video_path or not video.is_file() or not telemetry.is_file():
        raise ValueError(f"Fajlovi vožnje {trip_id} nisu sačuvani (demo vožnja iz seed-a ili obrisan data folder)")

    targets = [dest / f"video{video.suffix.lower()}", dest / "telemetry.json"]
    existing = [p for p in targets + list(dest.glob("video.*")) if p.exists()]
    if existing and not force:
        raise ValueError(f"U {dest} već postoje {', '.join(sorted({p.name for p in existing}))}; dodaj --force")
    dest.mkdir(parents=True, exist_ok=True)
    for old in dest.glob("video.*"):
        old.unlink()
    shutil.copy2(video, targets[0])
    shutil.copy2(telemetry, targets[1])
    return targets


def main() -> None:
    p = argparse.ArgumentParser(description="Copy a trip (video + telemetry) into sample_data/trips/<name>.")
    p.add_argument("trip_id", type=int)
    p.add_argument("dest", type=Path, help="e.g. ../sample_data/trips/bulevar-1")
    p.add_argument("--force", action="store_true", help="overwrite an existing video/telemetry")
    args = p.parse_args()
    try:
        files = export_trip(args.trip_id, args.dest, args.force)
    except ValueError as e:
        raise SystemExit(str(e)) from e
    for f in files:
        print(f"{f} ({f.stat().st_size / 1e6:.1f} MB)")
    if not (args.dest / "ground_truth.json").exists():
        print("Sledeći korak: ručno napraviti ground_truth.json (oštećenja i sekunde u kojima se vide).")


if __name__ == "__main__":
    main()
