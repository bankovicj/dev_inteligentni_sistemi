"""End-to-end check on a test trip against a running server.

    python -m tools.smoke ../sample_data/trips/dev1 [--url http://localhost:8000]

Uploads video.* + telemetry.json from the folder, waits for processing, prints trip
statistics, damages and automatic reports. If the folder has ground_truth.json, also prints
TP / FP / FN, precision and recall: a damage matches a ground-truth item when one of its
detections from this trip is within [t_from - 0.5, t_to + 0.5] s and has the same group
(pothole or crack). Matching is by time in the video, so it works with simulated GPS too.
"""

import argparse
import json
import sys
import time
from pathlib import Path

import httpx2 as httpx

from app.services.clustering import damage_group

MATCH_TOLERANCE_S = 0.5
POLL_S = 2.0


def evaluate(ground_truth: list[dict], damages: dict[int, dict], only: set[int] | None = None) -> dict:
    """Compare damages with ground truth by time.

    damages: {damage_id: {"group": "pothole"|"crack", "times": [t, ...]}} (detections of this trip).
    only: count only these damages as system findings (e.g. auto-reported ones).
    """
    found = {i: d for i, d in damages.items() if only is None or i in only}

    def matches(item: dict, dmg: dict) -> bool:
        lo, hi = item["t_from"] - MATCH_TOLERANCE_S, item["t_to"] + MATCH_TOLERANCE_S
        return dmg["group"] == damage_group(item["damage_class"]) and any(lo <= t <= hi for t in dmg["times"])

    matched_items = [g for g in ground_truth if any(matches(g, d) for d in found.values())]
    false_damages = [i for i, d in found.items() if not any(matches(g, d) for g in ground_truth)]
    tp, fp = len(matched_items), len(false_damages)
    fn = len(ground_truth) - tp
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "missed": [g["id"] for g in ground_truth if g not in matched_items],
        "false_damage_ids": false_damages,
    }


def _pct(x: float | None) -> str:
    return "–" if x is None else f"{x:.0%}"


def _find_video(folder: Path) -> Path:
    videos = sorted(p for p in folder.glob("video.*") if p.suffix.lower() in {".mp4", ".mov", ".webm"})
    if not videos:
        sys.exit(f"U {folder} nema video.mp4 / video.webm / video.mov (video nije u git-u, kopira se ručno)")
    return videos[0]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", type=Path, help="sample_data/trips/<ime>")
    p.add_argument("--url", default="http://localhost:8000")
    p.add_argument("--name", help="trip name (default: smoke <folder>)")
    p.add_argument("--offset", type=float, default=0.0, help="video_offset_s")
    p.add_argument("--timeout", type=float, default=900, help="seconds to wait for processing")
    args = p.parse_args()

    folder = args.folder
    video, telemetry = _find_video(folder), folder / "telemetry.json"
    if not telemetry.is_file():
        sys.exit(f"Nema {telemetry}")
    client = httpx.Client(base_url=args.url, timeout=120)
    try:
        health = client.get("/api/health").json()
    except httpx.HTTPError:
        sys.exit(f"Server ne odgovara na {args.url} (pokreni: python -m uvicorn app.main:app --port 8000)")

    print(f"Server: detektor={health['detector']}, geokoder={health['geocoder']}")
    print(f"Otpremam {video.name} ({video.stat().st_size / 1e6:.1f} MB) + {telemetry.name} …")
    with open(video, "rb") as v:
        r = client.post("/api/trips", data={"name": args.name or f"smoke {folder.name}", "video_offset_s": args.offset},
                        files={"video": (video.name, v), "telemetry": (telemetry.name, telemetry.read_bytes())})
    if r.status_code != 202:
        sys.exit(f"Otpremanje nije uspelo ({r.status_code}): {r.text}")
    trip_id = r.json()["id"]

    started = time.monotonic()
    while True:
        trip = client.get(f"/api/trips/{trip_id}").json()
        print(f"\r  vožnja #{trip_id}: {trip['status']} {trip['progress']:.0%}", end="", flush=True)
        if trip["status"] != "processing":
            break
        if time.monotonic() - started > args.timeout:
            sys.exit(f"\nObrada traje duže od {args.timeout:.0f} s")
        time.sleep(POLL_S)
    elapsed = time.monotonic() - started
    print()
    if trip["status"] == "failed":
        sys.exit(f"Obrada nije uspela: {trip['error']}")

    dets = client.get(f"/api/trips/{trip_id}/detections").json()
    damages: dict[int, dict] = {}
    for d in dets:
        entry = damages.setdefault(d["damage_id"], {"group": damage_group(d["damage_class"]), "times": []})
        entry["times"].append(d["t"])
    details = {i: client.get(f"/api/damages/{i}").json() for i in damages}
    auto = {i for i, d in details.items() if d["report_auto"]}

    print(f"Obrada: {elapsed:.0f} s za {trip['duration_s']:.0f} s videa, {trip['frames_processed']} kadrova, "
          f"{trip['distance_m']:.0f} m")
    print(f"Udari: {trip['shocks_count']} · detekcije: {trip['detections_count']} "
          f"(potvrđene udarom: {trip['confirmed_count']})")
    print(f"Oštećenja u vožnji: {len(damages)} (nova: {trip['new_damages_count']}) · "
          f"auto-prijave: {trip['auto_reported_count']}")
    for i, d in sorted(details.items(), key=lambda kv: -kv[1]["priority_score"]):
        times = ", ".join(f"{t:.1f}" for t in damages[i]["times"])
        print(f"  #{i:<4} {d['damage_class']:<19} ozbiljnost {d['severity_score']:5.1f} ({d['severity_level']:<6}) "
              f"vožnji {d['trips_count']} potvrđeno {'da' if d['confirmed'] else 'ne':<2}  t = {times}")

    gt_path = folder / "ground_truth.json"
    if gt_path.is_file():
        gt = json.loads(gt_path.read_text(encoding="utf-8"))["damages"]
        res = evaluate(gt, damages)
        print(f"\nGround truth ({len(gt)} oštećenja): TP {res['tp']}  FP {res['fp']}  FN {res['fn']}  "
              f"precision {_pct(res['precision'])}  recall {_pct(res['recall'])}")
        if res["missed"]:
            print(f"  propušteno: {', '.join(res['missed'])}")
        if res["false_damage_ids"]:
            print(f"  lažna oštećenja: {', '.join(f'#{i}' for i in res['false_damage_ids'])}")
        ra = evaluate(gt, damages, only=auto)
        print(f"Auto-prijavljeno: {len(auto)} (od toga tačno {ra['tp'] if auto else 0}, lažno {ra['fp']})")


if __name__ == "__main__":
    main()
