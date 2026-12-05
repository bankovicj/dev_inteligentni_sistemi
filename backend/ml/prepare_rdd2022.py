"""RDD2022 (Pascal VOC XML) -> YOLO dataset with our 4 classes, a country subset and a train/val/test split.

Expects the extracted dataset: <root>/<Country>/train/{images,annotations/xmls}/.
Only the `train` folders are labeled (the official test images have no annotations),
so our val and test sets are carved out of them.

    # per-country statistics (markdown table, optional chart)
    python ml/prepare_rdd2022.py stats --root ml/datasets/RDD2022 --chart ml/rdd2022_stats.png

    # build the YOLO dataset
    python ml/prepare_rdd2022.py build --root ml/datasets/RDD2022 --out ml/datasets/rdd2022-yolo

Split is done in blocks of consecutive images (same drive, almost the same scene), so that
neighbouring frames never end up on both sides of the train/test boundary.
"""

import argparse
import json
import random
import shutil
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

# RDD2022 codes we keep, in YOLO class-id order:
# D00 longitudinal crack, D10 transverse crack, D20 alligator crack, D40 pothole
CLASSES = ["D00", "D10", "D20", "D40"]
DEFAULT_COUNTRIES = ["Czech", "Norway", "Japan", "India"]
SPLITS = ("train", "val", "test")


@dataclass
class Sample:
    country: str
    image: Path
    width: int
    height: int
    boxes: list[tuple[int, float, float, float, float]] = field(default_factory=list)  # (class_id, x1, y1, x2, y2) px
    other_labels: list[str] = field(default_factory=list)  # RDD classes we do not train on

    @property
    def is_background(self) -> bool:
        return not self.boxes


def parse_annotation(xml_text: str) -> tuple[int, int, list[tuple[str, float, float, float, float]]]:
    """Return (width, height, [(name, xmin, ymin, xmax, ymax), ...]) from a VOC XML string."""
    root = ET.fromstring(xml_text)
    size = root.find("size")
    width, height = int(float(size.findtext("width"))), int(float(size.findtext("height")))
    objects = []
    for obj in root.iter("object"):
        bb = obj.find("bndbox")
        if bb is None:
            continue
        coords = [float(bb.findtext(k)) for k in ("xmin", "ymin", "xmax", "ymax")]
        objects.append((obj.findtext("name").strip(), *coords))
    return width, height, objects


def yolo_line(class_id: int, box: tuple[float, float, float, float], width: int, height: int) -> str | None:
    """YOLO label line `cls cx cy w h` (normalized), box clamped to the image; None if degenerate."""
    x1, y1, x2, y2 = box
    x1, x2 = sorted((min(max(x1, 0), width), min(max(x2, 0), width)))
    y1, y2 = sorted((min(max(y1, 0), height), min(max(y2, 0), height)))
    if x2 - x1 < 1 or y2 - y1 < 1:
        return None
    cx, cy = (x1 + x2) / 2 / width, (y1 + y2) / 2 / height
    return f"{class_id} {cx:.6f} {cy:.6f} {(x2 - x1) / width:.6f} {(y2 - y1) / height:.6f}"


def load_country(root: Path, country: str) -> list[Sample]:
    """All labeled images of one country, sorted by file name (= recording order)."""
    xml_dir = root / country / "train" / "annotations" / "xmls"
    img_dir = root / country / "train" / "images"
    samples = []
    for xml_path in sorted(xml_dir.glob("*.xml")):
        image = img_dir / f"{xml_path.stem}.jpg"
        if not image.exists():
            continue
        width, height, objects = parse_annotation(xml_path.read_text(encoding="utf-8"))
        s = Sample(country, image, width, height)
        for name, *box in objects:
            if name in CLASSES:
                s.boxes.append((CLASSES.index(name), *box))
            else:
                s.other_labels.append(name)
        samples.append(s)
    return samples


def country_stats(samples: list[Sample]) -> dict:
    counts = Counter(CLASSES[b[0]] for s in samples for b in s.boxes)
    return {
        "images": len(samples),
        "images_with_damage": sum(not s.is_background for s in samples),
        "instances": {c: counts.get(c, 0) for c in CLASSES},
        "other_labels": dict(Counter(n for s in samples for n in s.other_labels).most_common()),
        "sizes": [f"{w}x{h} ({n})" for (w, h), n in Counter((s.width, s.height) for s in samples).most_common(3)],
    }


def select(samples: list[Sample], background_frac: float, max_images: int, rng: random.Random) -> list[Sample]:
    """Images with damage (at most `max_images`, 0 = all) + background images up to `background_frac` of them."""
    positives = [s for s in samples if not s.is_background]
    backgrounds = [s for s in samples if s.is_background]
    if max_images and len(positives) > max_images:
        positives = rng.sample(positives, max_images)
    n_bg = min(len(backgrounds), int(len(positives) * background_frac))
    chosen = positives + rng.sample(backgrounds, n_bg)
    return sorted(chosen, key=lambda s: s.image.name)


def split_blocks(
    samples: list[Sample], ratios: tuple[float, float, float], block_size: int, rng: random.Random
) -> dict[str, list[Sample]]:
    """Split by blocks of `block_size` consecutive file indices, so near-duplicate frames stay together."""
    blocks: dict[int, list[Sample]] = {}
    for s in samples:
        idx = int(s.image.stem.rsplit("_", 1)[-1])
        blocks.setdefault(idx // block_size, []).append(s)
    keys = sorted(blocks)
    rng.shuffle(keys)
    n_train = round(len(keys) * ratios[0])
    n_val = round(len(keys) * ratios[1])
    parts = {"train": keys[:n_train], "val": keys[n_train:n_train + n_val], "test": keys[n_train + n_val:]}
    return {name: [s for k in sorted(part) for s in blocks[k]] for name, part in parts.items()}


def _export_one(args: tuple[Sample, Path, Path, int]) -> None:
    sample, img_out, lbl_out, max_side = args
    scale = max_side / max(sample.width, sample.height) if max_side else 1.0
    if scale < 1.0:
        from PIL import Image

        with Image.open(sample.image) as im:
            im.convert("RGB").resize(
                (round(sample.width * scale), round(sample.height * scale)), Image.LANCZOS
            ).save(img_out, quality=92)
    else:
        shutil.copy2(sample.image, img_out)
    lines = [yolo_line(b[0], b[1:], sample.width, sample.height) for b in sample.boxes]
    lbl_out.write_text("".join(line + "\n" for line in lines if line), encoding="utf-8")


def export(splits: dict[str, list[Sample]], out: Path, max_side: int, workers: int) -> None:
    jobs = []
    for split, samples in splits.items():
        (out / "images" / split).mkdir(parents=True, exist_ok=True)
        (out / "labels" / split).mkdir(parents=True, exist_ok=True)
        for s in samples:
            jobs.append((s, out / "images" / split / s.image.name, out / "labels" / split / f"{s.image.stem}.txt", max_side))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i, _ in enumerate(pool.map(_export_one, jobs, chunksize=32), 1):
            if i % 2000 == 0 or i == len(jobs):
                print(f"  exported {i}/{len(jobs)}")


def data_yaml(dataset_dir: Path) -> str:
    names = "\n".join(f"  {i}: {c}" for i, c in enumerate(CLASSES))
    return (
        f"path: {dataset_dir.resolve().as_posix()}\n"
        "train: images/train\nval: images/val\ntest: images/test\n"
        f"names:\n{names}\n"
    )


def markdown_table(stats: dict[str, dict]) -> str:
    rows = ["| Zemlja | Slike | Sa oštećenjem | " + " | ".join(CLASSES) + " | Ostale oznake |",
            "|---|---|---|" + "---|" * len(CLASSES) + "---|"]
    for country, st in stats.items():
        other = ", ".join(f"{k} {v}" for k, v in st["other_labels"].items()) or "–"
        rows.append(f"| {country} | {st['images']} | {st['images_with_damage']} | "
                    + " | ".join(str(st["instances"][c]) for c in CLASSES) + f" | {other} |")
    total = {c: sum(st["instances"][c] for st in stats.values()) for c in CLASSES}
    rows.append(f"| **Ukupno** | {sum(st['images'] for st in stats.values())} | "
                f"{sum(st['images_with_damage'] for st in stats.values())} | "
                + " | ".join(str(total[c]) for c in CLASSES) + " | |")
    return "\n".join(rows)


def save_chart(stats: dict[str, dict], path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    labels = {"D00": "D00 uzdužna", "D10": "D10 poprečna", "D20": "D20 mrežasta", "D40": "D40 rupa"}
    countries = list(stats)
    width = 0.8 / len(CLASSES)
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for i, c in enumerate(CLASSES):
        xs = [j + (i - (len(CLASSES) - 1) / 2) * width for j in range(len(countries))]
        ax.bar(xs, [stats[k]["instances"][c] for k in countries], width, label=labels[c])
    ax.set_xticks(range(len(countries)), [k.replace("_", " ") for k in countries])
    ax.set_ylabel("broj instanci")
    ax.set_title("RDD2022: instance oštećenja po zemlji i klasi (train deo)")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def cmd_stats(args: argparse.Namespace) -> None:
    countries = args.countries or sorted(p.name for p in args.root.iterdir() if (p / "train").is_dir())
    stats = {c: country_stats(load_country(args.root, c)) for c in countries}
    print(markdown_table(stats))
    if args.json:
        args.json.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
    if args.chart:
        save_chart(stats, args.chart)
        print(f"chart: {args.chart}")


def cmd_build(args: argparse.Namespace) -> None:
    rng = random.Random(args.seed)
    ratios = tuple(float(r) for r in args.split.split(","))
    if len(ratios) != 3 or abs(sum(ratios) - 1) > 1e-6:
        raise SystemExit("--split must be three ratios that sum to 1, e.g. 0.8,0.1,0.1")
    if args.out.exists() and any(args.out.iterdir()):
        raise SystemExit(f"{args.out} already exists and is not empty")

    splits: dict[str, list[Sample]] = {s: [] for s in SPLITS}
    summary = {}
    for country in args.countries or DEFAULT_COUNTRIES:
        chosen = select(load_country(args.root, country), args.background_frac, args.max_images, rng)
        parts = split_blocks(chosen, ratios, args.block_size, rng)
        for name in SPLITS:
            splits[name] += parts[name]
        summary[country] = {name: country_stats(parts[name]) for name in SPLITS}
        print(f"{country}: " + ", ".join(f"{n} {len(parts[n])}" for n in SPLITS))

    export(splits, args.out, args.max_side, args.workers)
    (args.out / "data.yaml").write_text(data_yaml(args.out), encoding="utf-8")
    (args.out / "summary.json").write_text(
        json.dumps({"args": {k: str(v) for k, v in vars(args).items() if k != "func"}, "countries": summary},
                   indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    for name in SPLITS:
        print(f"\n{name}:")
        print(markdown_table({c: summary[c][name] for c in summary}))
    print(f"\nDataset: {args.out}  (data.yaml written)")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(required=True)

    st = sub.add_parser("stats", help="images and instances per country and class")
    st.add_argument("--root", type=Path, required=True)
    st.add_argument("--countries", type=lambda s: s.split(","), help="default: all countries in --root")
    st.add_argument("--json", type=Path, help="also save stats as JSON")
    st.add_argument("--chart", type=Path, help="also save a bar chart (PNG, needs matplotlib)")
    st.set_defaults(func=cmd_stats)

    b = sub.add_parser("build", help="convert to YOLO format and split train/val/test")
    b.add_argument("--root", type=Path, required=True)
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--countries", type=lambda s: s.split(","), help=f"default: {','.join(DEFAULT_COUNTRIES)}")
    b.add_argument("--max-images", type=int, default=0, help="max images with damage per country (0 = all)")
    b.add_argument("--background-frac", type=float, default=0.1, help="background images per image with damage")
    b.add_argument("--split", default="0.8,0.1,0.1", help="train,val,test ratios")
    b.add_argument("--block-size", type=int, default=50, help="consecutive images kept in the same split")
    b.add_argument("--max-side", type=int, default=1280, help="downscale larger images (0 = keep original)")
    b.add_argument("--seed", type=int, default=42)
    b.add_argument("--workers", type=int, default=8)
    b.set_defaults(func=cmd_build)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
