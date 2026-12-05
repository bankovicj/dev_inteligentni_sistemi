"""Fill the database with demo damages on real streets of Niš (for frontend work without a model).

    python -m tools.seed --reset     # empty the database, delete uploads and frames, then seed
    python -m tools.seed             # add demo data to the existing database

Creates 3 finished demo trips and --count damages (default 40) with 1-4 detections each,
synthetic frame images, and a mix of classes, severities and statuses. Severity and priority
are computed by the same rules as for real trips. Deterministic for a given --seed.

The demo trips drive parts of one route through all the streets (seed_route.json), so each
gets a GPS telemetry file and a route on the map; a damage is seen only by trips that pass it,
at the moment they pass it. Street geometry: OpenStreetMap; route: OSRM over OpenStreetMap
data (© OpenStreetMap contributors, ODbL).
"""

import argparse
import json
import math
import random
import shutil
from datetime import timedelta
from pathlib import Path

import cv2
import numpy as np
from sqlmodel import Session, SQLModel

from app.config import settings
from app.db import create_db, engine
from app.models import Damage, DamageClass, DamageStatus, Detection, RoadType, Trip, TripStatus, utcnow
from app.services.clustering import haversine_m
from app.services.damages import make_report, refresh_damage
from app.services.frames import draw_detection, save_jpeg
from app.services.reports import should_auto_report
from tools.simulate_trip import cumulative_m, point_at

# (street, district, OSM road type, polyline [(lat, lon), ...])
STREETS = [
    ("Bulevar Nemanjića", "Medijana", "secondary", [(43.32491, 21.90559), (43.32501, 21.90639), (43.32415, 21.90848), (43.32385, 21.90877), (43.32380, 21.90913), (43.32262, 21.91186), (43.32221, 21.91265), (43.32095, 21.91545), (43.31919, 21.91932), (43.31893, 21.91959), (43.31888, 21.92003), (43.31628, 21.92571)]),
    ("Vizantijski bulevar", "Medijana", "tertiary", [(43.32283, 21.92693), (43.32292, 21.92711), (43.32365, 21.92921), (43.32373, 21.92975), (43.32370, 21.93033), (43.32355, 21.93093), (43.32335, 21.93133), (43.32236, 21.93280), (43.32172, 21.93375), (43.32147, 21.93414), (43.32127, 21.93458), (43.32113, 21.93524)]),
    ("Bulevar dr Zorana Đinđića", "Medijana", "secondary", [(43.31216, 21.92500), (43.31225, 21.92474), (43.31292, 21.92269), (43.31305, 21.92225), (43.31324, 21.92171), (43.31368, 21.92050), (43.31397, 21.91978), (43.31416, 21.91935), (43.31489, 21.91768), (43.31517, 21.91707), (43.31530, 21.91678), (43.31534, 21.91669)]),
    ("Bulevar 12. februar", "Crveni Krst", "secondary", [(43.33062, 21.88583), (43.33129, 21.88494), (43.33333, 21.88230), (43.33347, 21.88212), (43.33483, 21.88036), (43.33501, 21.88013), (43.33595, 21.87892), (43.33637, 21.87837), (43.33649, 21.87822), (43.33765, 21.87672), (43.33835, 21.87581), (43.33856, 21.87554)]),
    ("Vojvode Mišića", "Medijana", "tertiary", [(43.32182, 21.90823), (43.32190, 21.90830), (43.32194, 21.90834), (43.32224, 21.90858), (43.32240, 21.90870), (43.32252, 21.90879), (43.32264, 21.90886), (43.32274, 21.90891), (43.32283, 21.90894)]),
    ("Knjaževačka", "Pantelej", "secondary", [(43.32949, 21.92516), (43.32949, 21.92525), (43.32949, 21.92530), (43.32950, 21.92576), (43.32950, 21.92585), (43.32950, 21.92586), (43.32950, 21.92590)]),
    ("Bulevar Svetog cara Konstantina", "Medijana", "secondary", [(43.30703, 21.95604), (43.30756, 21.95260), (43.30765, 21.95205), (43.30776, 21.95134), (43.30780, 21.95105), (43.30817, 21.94876), (43.30819, 21.94856), (43.30820, 21.94844), (43.30822, 21.94834), (43.30827, 21.94816)]),
    ("Generala Milojka Lešjanina", "Palilula", "tertiary", [(43.31922, 21.88617), (43.31920, 21.88602), (43.31919, 21.88588), (43.31918, 21.88586), (43.31918, 21.88581), (43.31890, 21.88362), (43.31873, 21.88231), (43.31871, 21.88214)]),
    ("Prvomajska", "Medijana", "residential", [(43.32206, 21.90312), (43.32224, 21.90312), (43.32226, 21.90312), (43.32305, 21.90310), (43.32357, 21.90308), (43.32389, 21.90306), (43.32397, 21.90305)]),
    ("Bulevar Medijana", "Medijana", "secondary", [(43.31142, 21.93531), (43.31190, 21.93539), (43.31308, 21.93557), (43.31362, 21.93565), (43.31409, 21.93568), (43.31551, 21.93564), (43.31607, 21.93566), (43.31627, 21.93569), (43.31656, 21.93576), (43.31775, 21.93612), (43.31880, 21.93644), (43.31972, 21.93673)]),
    ("Jovana Ristića", "Medijana", "secondary", [(43.31629, 21.88382), (43.31634, 21.88394), (43.31646, 21.88429), (43.31649, 21.88436), (43.31674, 21.88507), (43.31675, 21.88512), (43.31678, 21.88520), (43.31718, 21.88630), (43.31720, 21.88636), (43.31730, 21.88665)]),
    ("Kosovke Devojke", "Pantelej", "tertiary", [(43.33241, 21.90838), (43.33206, 21.90822), (43.33175, 21.90809), (43.33169, 21.90807), (43.33160, 21.90803), (43.33143, 21.90795), (43.33061, 21.90755), (43.33019, 21.90734), (43.33005, 21.90728), (43.32995, 21.90723), (43.32983, 21.90718), (43.32962, 21.90708)]),
]

CLASS_WEIGHTS = {"pothole": 0.40, "alligator_crack": 0.25, "longitudinal_crack": 0.20, "transverse_crack": 0.15}
STATUS_WEIGHTS = {"new": 0.70, "reported": 0.10, "in_repair": 0.08, "fixed": 0.07, "rejected": 0.05}
# (name, days ago, part of the route it drives: from-to as fractions of its length)
TRIPS = [
    ("Demo: krug kroz Niš", 9, (0.0, 1.0)),
    ("Demo: Crveni Krst i centar", 5, (0.0, 0.65)),
    ("Demo: centar, Pantelej i Medijana", 2, (0.35, 1.0)),
]
ROUTE = json.loads((Path(__file__).with_name("seed_route.json")).read_text(encoding="utf-8"))
SPEED_MPS = 9.5  # ~34 km/h
LOOKAHEAD_S = 1.0  # a damage is in the frame about a second before the car reaches it
FRAME_W, FRAME_H = 960, 540
M_PER_DEG_LAT = 111_320.0


def reset_data() -> None:
    """Empty all tables and delete uploaded videos and frame images.

    The database file itself stays: a server that is already running keeps its open
    connections, and if the file were deleted they would still point at the old one.
    """
    SQLModel.metadata.drop_all(engine)
    for sub in ("uploads", "frames"):
        shutil.rmtree(settings.data_dir / sub, ignore_errors=True)


def point_on_street(rng: random.Random, line: list[tuple[float, float]]) -> tuple[float, float]:
    lengths = [haversine_m(*a, *b) for a, b in zip(line, line[1:])]
    s = rng.uniform(0, sum(lengths))
    for (a, b), seg in zip(zip(line, line[1:]), lengths):
        if s <= seg:
            f = s / seg if seg else 0.0
            return a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])
        s -= seg
    return line[-1]


def jitter(rng: random.Random, lat: float, lon: float, meters: float) -> tuple[float, float]:
    return (lat + rng.gauss(0, meters) / M_PER_DEG_LAT,
            lon + rng.gauss(0, meters) / (M_PER_DEG_LAT * math.cos(math.radians(lat))))


def random_bbox(rng: random.Random, damage_class: str) -> tuple[float, float, float, float]:
    """Normalized [x, y, w, h] in the lower (road) part of the frame, sized by class."""
    w, h = {
        "pothole": (rng.uniform(0.06, 0.22), rng.uniform(0.04, 0.14)),
        "alligator_crack": (rng.uniform(0.12, 0.30), rng.uniform(0.08, 0.18)),
        "transverse_crack": (rng.uniform(0.20, 0.45), rng.uniform(0.03, 0.07)),
        "longitudinal_crack": (rng.uniform(0.03, 0.07), rng.uniform(0.15, 0.30)),
    }[damage_class]
    return rng.uniform(0.15, 0.85 - w), rng.uniform(0.55, 0.97 - h), w, h


def synthetic_frame(rng: random.Random, damage_class: str, bbox) -> np.ndarray:
    """Simple road picture: sky, asphalt with noise, lane line, and the damage inside the bbox."""
    img = np.zeros((FRAME_H, FRAME_W, 3), np.uint8)
    horizon = int(FRAME_H * 0.42)
    img[:horizon] = (205, 190, 170)
    asphalt = np.clip(rng.randint(85, 110) + np.random.default_rng(rng.randint(0, 10**6)).normal(
        0, 9, (FRAME_H - horizon, FRAME_W)), 0, 255).astype(np.uint8)
    img[horizon:] = cv2.merge([asphalt, asphalt, asphalt])
    cv2.line(img, (FRAME_W // 2, horizon), (FRAME_W // 2 - 60, FRAME_H), (230, 230, 230), 6)
    x, y, w, h = (int(bbox[0] * FRAME_W), int(bbox[1] * FRAME_H), int(bbox[2] * FRAME_W), int(bbox[3] * FRAME_H))
    dark = (35, 35, 35)
    if damage_class == "pothole":
        center, axes = (x + w // 2, y + h // 2), (max(w // 2 - 4, 3), max(h // 2 - 3, 2))
        cv2.ellipse(img, center, (axes[0] + 4, axes[1] + 3), 0, 0, 360, (125, 125, 125), -1)
        cv2.ellipse(img, center, axes, 0, 0, 360, dark, -1)
    else:
        for _ in range({"alligator_crack": 14, "transverse_crack": 3, "longitudinal_crack": 3}[damage_class]):
            pts = np.array([[x + rng.randint(0, w), y + rng.randint(0, h)] for _ in range(4)], np.int32)
            if damage_class == "transverse_crack":
                pts = np.array([[x + i * w // 3, y + rng.randint(0, h)] for i in range(4)], np.int32)
            elif damage_class == "longitudinal_crack":
                pts = np.array([[x + rng.randint(0, w), y + i * h // 3] for i in range(4)], np.int32)
            cv2.polylines(img, [pts], False, dark, 2)
    return img


def route_position(cum: list[float], lat: float, lon: float) -> float:
    """Distance along the route (m) of the route point nearest to (lat, lon)."""
    i = min(range(len(ROUTE)), key=lambda k: haversine_m(lat, lon, *ROUTE[k]))
    return cum[i]


def write_telemetry(trip: Trip, cum: list[float], start_m: float) -> None:
    """GPS (1 Hz) along the driven part of the route, so the trip has a route on the map."""
    gps = []
    for t in range(int(trip.duration_s) + 1):
        lat, lon = point_at(ROUTE, cum, start_m + SPEED_MPS * t)
        gps.append({"t": t, "lat": round(lat, 6), "lon": round(lon, 6), "speed_mps": SPEED_MPS, "accuracy_m": 5.0})
    trip.telemetry_path = f"uploads/{trip.id}/telemetry.json"
    path = settings.data_dir / trip.telemetry_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"version": 1, "source": "simulated",
                                "started_at": trip.started_at.isoformat().replace("+00:00", "Z"), "gps": gps}),
                    encoding="utf-8")


def seed(count: int, seed_value: int) -> dict:
    rng = random.Random(seed_value)
    lengths = [sum(haversine_m(*a, *b) for a, b in zip(line, line[1:])) for *_, line in STREETS]
    cum = cumulative_m(ROUTE)
    stats = {"trips": 0, "damages": 0, "detections": 0}
    with Session(engine) as session:
        now = utcnow().replace(microsecond=0)
        trips, spans = [], {}
        for name, days_ago, (start_f, end_f) in TRIPS:
            start_m, end_m = start_f * cum[-1], end_f * cum[-1]
            started = now - timedelta(days=days_ago, hours=rng.randint(1, 6))
            trip = Trip(name=name, status=TripStatus.done, progress=1.0, started_at=started,
                        created_at=started + timedelta(hours=1), duration_s=round((end_m - start_m) / SPEED_MPS, 1),
                        distance_m=round(end_m - start_m, 1))
            trip.frames_processed = int(trip.duration_s * settings.sample_fps)
            session.add(trip)
            session.flush()
            write_telemetry(trip, cum, start_m)
            trips.append(trip)
            spans[trip.id] = (start_m, end_m)
        per_trip = {t.id: {"detections": 0, "confirmed": 0, "new": 0, "auto": 0} for t in trips}

        for _ in range(count):
            street, district, road_type, line = rng.choices(STREETS, weights=lengths)[0]
            lat, lon = point_on_street(rng, line)
            damage_class = rng.choices(list(CLASS_WEIGHTS), weights=list(CLASS_WEIGHTS.values()))[0]
            status = rng.choices(list(STATUS_WEIGHTS), weights=list(STATUS_WEIGHTS.values()))[0]
            at_m = route_position(cum, lat, lon)
            passing = [t for t in trips if spans[t.id][0] <= at_m <= spans[t.id][1]]
            k = min(len(passing), rng.choices([1, 2, 3], weights=[0.55, 0.30, 0.15])[0])
            seen_by = sorted(rng.sample(passing, k), key=lambda t: t.started_at)
            damage = Damage(lat=lat, lon=lon, damage_class=DamageClass(damage_class), status=DamageStatus(status),
                            street=street, district=district, road_type=RoadType(road_type))
            session.add(damage)
            session.flush()
            per_trip[seen_by[0].id]["new"] += 1
            # later trips that passed without seeing it (as the pipeline counts them)
            damage.missed_trips = sum(t.started_at > seen_by[-1].started_at for t in passing)

            for trip in seen_by:
                passed_at = (at_m - spans[trip.id][0]) / SPEED_MPS
                for i in range(rng.choice([1, 1, 2])):
                    confidence = round(rng.uniform(0.40, 0.92), 2)
                    confirmed = rng.random() < (0.75 if damage_class == "pothole" else 0.10)
                    bbox = random_bbox(rng, damage_class)
                    t = round(max(0.0, passed_at - LOOKAHEAD_S - 0.5 * i + rng.uniform(-0.2, 0.2)), 1)
                    det_lat, det_lon = jitter(rng, lat, lon, 2.5)
                    det = Detection(
                        trip_id=trip.id, damage_id=damage.id, t=t, seen_at=trip.started_at + timedelta(seconds=t),
                        lat=det_lat, lon=det_lon, damage_class=DamageClass(damage_class), confidence=confidence,
                        bbox_x=bbox[0], bbox_y=bbox[1], bbox_w=bbox[2], bbox_h=bbox[3],
                        area_ratio=bbox[2] * bbox[3], speed_mps=SPEED_MPS, confirmed=confirmed,
                        shock_ms2=round(rng.uniform(3.5, 9.5), 1) if confirmed else None,
                    )
                    session.add(det)
                    session.flush()
                    det.image_path = f"frames/{det.id}.jpg"
                    frame = draw_detection(synthetic_frame(rng, damage_class, bbox), bbox, damage_class, confidence)
                    save_jpeg(frame, settings.data_dir / det.image_path)
                    damage.confidence_sum += confidence
                    per_trip[trip.id]["detections"] += 1
                    per_trip[trip.id]["confirmed"] += confirmed
                    stats["detections"] += 1
            refresh_damage(session, damage)
            # as in a real run: the rule reports severe confirmed damages; "reported" ones got a manual report
            if should_auto_report(damage):
                make_report(session, damage, auto=True)
                per_trip[seen_by[-1].id]["auto"] += 1
            elif damage.status == DamageStatus.reported:
                make_report(session, damage, auto=False)
            stats["damages"] += 1

        for trip in trips:
            c = per_trip[trip.id]
            trip.detections_count, trip.confirmed_count = c["detections"], c["confirmed"]
            trip.shocks_count, trip.new_damages_count = c["confirmed"], c["new"]
            trip.auto_reported_count = c["auto"]
        stats["trips"] = len(trips)
        session.commit()
    return stats


def main() -> None:
    p = argparse.ArgumentParser(description="Demo damages on real streets of Niš.")
    p.add_argument("--reset", action="store_true", help="empty the database and delete uploads and frames first")
    p.add_argument("--count", type=int, default=40, help="number of damages")
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args()

    if args.reset:
        reset_data()
    create_db()
    s = seed(args.count, args.seed)
    print(f"Seed: {s['trips']} vožnje, {s['damages']} oštećenja, {s['detections']} detekcija "
          f"→ {settings.data_dir.resolve()}")


if __name__ == "__main__":
    main()
