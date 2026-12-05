"""Processing of one trip: frames -> detections -> fusion -> clustering -> geocoding -> scoring -> reports."""

import json
import logging
from collections.abc import Iterator
from datetime import timedelta

import cv2
import numpy as np
from sqlmodel import Session, select

from app.config import LOOKAHEAD_M, MIN_SPEED_MPS, PASS_RADIUS_M, settings
from app.db import engine
from app.models import Damage, DamageClass, DamageStatus, Detection, Trip, TripStatus
from app.services.clustering import Cluster, assign, damage_group, looked_at
from app.services.damages import ACTIVE_STATUSES, apply_place, make_report, refresh_damage
from app.services.detector import get_detector
from app.services.frames import draw_detection, fit_width, save_jpeg
from app.services.fusion import locate_detection
from app.services.geocoding import reverse
from app.services.reports import should_auto_report
from app.services.sensors import detect_shocks, distance_m, interpolate_gps, parse_telemetry

log = logging.getLogger(__name__)

PROGRESS_EVERY_FRAMES = 10  # how often progress is written for the polling frontend


def sample_frames(cap, sample_fps: float) -> Iterator[tuple[float, np.ndarray]]:
    """Yield (t, frame) about `sample_fps` times per second of video.

    The time of a frame is read from the video (CAP_PROP_POS_MSEC), not computed from its
    index: browser recordings have a variable frame rate. Skipped frames are only grabbed,
    not decoded into images.
    """
    interval = 1.0 / sample_fps
    next_t = 0.0
    while cap.grab():
        t = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
        if t + 1e-6 < next_t:
            continue
        ok, frame = cap.retrieve()
        if not ok:
            continue
        while next_t <= t + 1e-6:
            next_t += interval
        yield t, frame


def _video_duration_s(cap) -> float | None:
    frames, fps = cap.get(cv2.CAP_PROP_FRAME_COUNT), cap.get(cv2.CAP_PROP_FPS)
    return frames / fps if frames > 0 and 0 < fps < 1000 else None


def _clusters(session: Session) -> list[Cluster]:
    """Known damages as clustering input. Fixed damages are left out: damage at the same
    place again is a new one. Rejected (false) ones stay, so the same false alarm is not re-created."""
    damages = session.exec(select(Damage).where(Damage.status != DamageStatus.fixed)).all()
    return [Cluster(damage_group(d.damage_class.value), d.lat, d.lon, d.confidence_sum or 1.0, d.id) for d in damages]


def _run(session: Session, trip: Trip) -> None:
    data_dir = settings.data_dir
    telemetry = parse_telemetry(json.loads((data_dir / trip.telemetry_path).read_text(encoding="utf-8")),
                                trip.video_offset_s)
    shocks = detect_shocks(telemetry.accel)
    detector = get_detector(trip.id, [s.t for s in shocks])
    clusters = _clusters(session)

    cap = cv2.VideoCapture(str(data_dir / trip.video_path))
    if not cap.isOpened():
        raise ValueError("Video ne može da se otvori (oštećen fajl ili nepodržan format)")
    duration = _video_duration_s(cap) or telemetry.gps[-1].t
    touched: set[int] = set()
    new_ids: set[int] = set()
    looked: list[tuple[float, float]] = []  # where the camera looked, one point per processed frame
    frames = detections = confirmed = 0
    last_t = 0.0
    try:
        for t, frame in sample_frames(cap, settings.sample_fps):
            last_t = t
            _, _, speed = interpolate_gps(telemetry.gps, t)
            if speed < MIN_SPEED_MPS:
                continue
            frames += 1
            lat, lon, _ = interpolate_gps(telemetry.gps, t + LOOKAHEAD_M / speed)
            looked.append((lat, lon))
            for raw in detector.detect(frame, t):
                if raw.confidence < settings.detection_conf:
                    continue
                loc = locate_detection(t, telemetry.gps, shocks)
                cluster, is_new = assign(loc.lat, loc.lon, raw.damage_class, raw.confidence, clusters)
                if is_new:
                    damage = Damage(lat=loc.lat, lon=loc.lon, damage_class=DamageClass(raw.damage_class),
                                    first_seen_at=telemetry.started_at + timedelta(seconds=t))
                    session.add(damage)
                    session.flush()
                    cluster.ref = damage.id
                    new_ids.add(damage.id)
                else:
                    damage = session.get(Damage, cluster.ref)
                    damage.lat, damage.lon = cluster.lat, cluster.lon
                damage.confidence_sum = cluster.weight
                x, y, w, h = raw.bbox
                det = Detection(
                    trip_id=trip.id, damage_id=damage.id, t=round(t, 3),
                    seen_at=telemetry.started_at + timedelta(seconds=t), lat=loc.lat, lon=loc.lon,
                    damage_class=DamageClass(raw.damage_class), confidence=raw.confidence,
                    bbox_x=x, bbox_y=y, bbox_w=w, bbox_h=h, area_ratio=w * h, speed_mps=round(loc.speed_mps, 2),
                    confirmed=loc.confirmed, shock_ms2=loc.shock_ms2,
                )
                session.add(det)
                session.flush()
                det.image_path = f"frames/{det.id}.jpg"
                image = draw_detection(fit_width(frame), raw.bbox, raw.damage_class, raw.confidence)
                save_jpeg(image, data_dir / det.image_path)
                touched.add(damage.id)
                detections += 1
                confirmed += loc.confirmed
            if frames % PROGRESS_EVERY_FRAMES == 0:
                trip.progress = round(min(t / duration, 0.99), 3) if duration else 0.0
                trip.frames_processed = frames
                session.add(trip)
                session.commit()
    finally:
        cap.release()

    for damage_id in sorted(new_ids):  # only new damages: known ones already have their street
        damage = session.get(Damage, damage_id)
        place = reverse(damage.lat, damage.lon)
        if place is not None:
            apply_place(damage, place)
    auto_reported = 0
    for damage_id in sorted(touched):
        damage = session.get(Damage, damage_id)
        refresh_damage(session, damage)
        if should_auto_report(damage):
            make_report(session, damage, auto=True)
            auto_reported += 1

    _count_misses(session, looked, touched)

    trip.status = TripStatus.done
    trip.progress = 1.0
    trip.duration_s = round(max(duration, last_t), 2)
    trip.distance_m = round(distance_m(telemetry.gps), 1)
    trip.frames_processed = frames
    trip.detections_count = detections
    trip.confirmed_count = confirmed
    trip.shocks_count = len(shocks)
    trip.new_damages_count = len(new_ids)
    trip.auto_reported_count = auto_reported
    trip.error = None
    session.add(trip)
    session.commit()


def _count_misses(session: Session, looked: list[tuple[float, float]], seen: set[int]) -> None:
    """Damages this trip saw start over; active ones it looked at but did not see get one more miss."""
    for damage_id in seen:
        session.get(Damage, damage_id).missed_trips = 0
    others = session.exec(select(Damage).where(Damage.status.in_(ACTIVE_STATUSES))).all()
    others = {d.id: d for d in others if d.id not in seen}
    for damage_id in looked_at(looked, [(d.id, d.lat, d.lon) for d in others.values()], PASS_RADIUS_M):
        others[damage_id].missed_trips += 1
        session.add(others[damage_id])


def discard_trip_results(session: Session, trip_id: int) -> None:
    """Remove what a failed run already saved: its detections and frames, damages left empty."""
    dets = session.exec(select(Detection).where(Detection.trip_id == trip_id)).all()
    damage_ids = {d.damage_id for d in dets}
    for d in dets:
        if d.image_path:
            (settings.data_dir / d.image_path).unlink(missing_ok=True)
        session.delete(d)
    session.flush()
    for damage_id in damage_ids:
        damage = session.get(Damage, damage_id)
        if damage is None:
            continue
        if session.exec(select(Detection.id).where(Detection.damage_id == damage_id)).first() is None:
            session.delete(damage)
        else:
            refresh_damage(session, damage)
    session.commit()


def process_trip(trip_id: int) -> None:
    """Background task: process a trip; on any error mark it failed with a message for the user."""
    with Session(engine) as session:
        trip = session.get(Trip, trip_id)
        if trip is None:
            return
        try:
            _run(session, trip)
        except Exception as e:  # any failure must end as status=failed, not a stuck "processing"
            log.exception("Trip %s failed", trip_id)
            session.rollback()
            discard_trip_results(session, trip_id)
            trip = session.get(Trip, trip_id)
            trip.status = TripStatus.failed
            trip.error = f"Obrada nije uspela: {e}"
            session.add(trip)
            session.commit()


def fail_interrupted_trips() -> None:
    """At startup: trips left 'processing' by a stopped server can never finish."""
    with Session(engine) as session:
        for trip in session.exec(select(Trip).where(Trip.status == TripStatus.processing)).all():
            discard_trip_results(session, trip.id)
            trip.status = TripStatus.failed
            trip.error = "Obrada je prekinuta jer je server ponovo pokrenut; otpremite vožnju ponovo"
            session.add(trip)
        session.commit()
