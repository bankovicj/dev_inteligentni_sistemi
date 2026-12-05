import random
from pathlib import Path

from ml.prepare_rdd2022 import (
    CLASSES,
    Sample,
    data_yaml,
    load_country,
    parse_annotation,
    select,
    split_blocks,
    yolo_line,
)

XML = """<annotation>
  <filename>Czech_000007.jpg</filename>
  <size><width>600</width><height>600</height><depth>3</depth></size>
  <object><name>D40</name><bndbox><xmin>100</xmin><ymin>200</ymin><xmax>220</xmax><ymax>260</ymax></bndbox></object>
  <object><name>D44</name><bndbox><xmin>0</xmin><ymin>0</ymin><xmax>50</xmax><ymax>50</ymax></bndbox></object>
  <object><name>D00</name><bndbox><xmin>300.5</xmin><ymin>10</ymin><xmax>320</xmax><ymax>590</ymax></bndbox></object>
</annotation>"""


def test_parse_annotation():
    w, h, objects = parse_annotation(XML)
    assert (w, h) == (600, 600)
    assert [o[0] for o in objects] == ["D40", "D44", "D00"]
    assert objects[0][1:] == (100, 200, 220, 260)
    assert objects[2][1] == 300.5


def test_yolo_line_is_normalized_center_format():
    assert yolo_line(3, (100, 200, 220, 260), 600, 600) == "3 0.266667 0.383333 0.200000 0.100000"


def test_yolo_line_clamps_to_image_and_drops_degenerate_boxes():
    assert yolo_line(0, (-10, -10, 60, 60), 600, 600) == "0 0.050000 0.050000 0.100000 0.100000"
    assert yolo_line(0, (100, 100, 100.5, 300), 600, 600) is None  # thinner than 1 px
    assert yolo_line(0, (700, 700, 800, 800), 600, 600) is None  # fully outside


def test_load_country_keeps_only_our_classes(tmp_path: Path):
    xml_dir = tmp_path / "Czech" / "train" / "annotations" / "xmls"
    img_dir = tmp_path / "Czech" / "train" / "images"
    xml_dir.mkdir(parents=True)
    img_dir.mkdir(parents=True)
    (xml_dir / "Czech_000007.xml").write_text(XML)
    (img_dir / "Czech_000007.jpg").write_bytes(b"")
    (xml_dir / "Czech_000008.xml").write_text(XML)  # image missing -> skipped

    [s] = load_country(tmp_path, "Czech")
    assert s.country == "Czech" and (s.width, s.height) == (600, 600)
    assert [CLASSES[b[0]] for b in s.boxes] == ["D40", "D00"]
    assert s.other_labels == ["D44"]


def _samples(n: int, positive_every: int = 2) -> list[Sample]:
    out = []
    for i in range(n):
        s = Sample("Japan", Path(f"Japan_{i:06d}.jpg"), 600, 600)
        if i % positive_every == 0:
            s.boxes.append((3, 10, 10, 50, 50))
        out.append(s)
    return out


def test_split_keeps_consecutive_blocks_together():
    samples = _samples(1000)
    parts = split_blocks(samples, (0.8, 0.1, 0.1), block_size=50, rng=random.Random(0))
    assert sum(len(p) for p in parts.values()) == 1000
    assert [len(p) for p in parts.values()] == [800, 100, 100]  # 20 blocks -> 16/2/2
    block_of = {name: {int(s.image.stem[-6:]) // 50 for s in part} for name, part in parts.items()}
    assert not block_of["train"] & block_of["test"]
    assert not block_of["train"] & block_of["val"]
    assert not block_of["val"] & block_of["test"]


def test_split_is_deterministic_for_a_seed():
    a = split_blocks(_samples(500), (0.8, 0.1, 0.1), 50, random.Random(42))
    b = split_blocks(_samples(500), (0.8, 0.1, 0.1), 50, random.Random(42))
    assert {k: [s.image for s in v] for k, v in a.items()} == {k: [s.image for s in v] for k, v in b.items()}


def test_select_limits_positives_and_backgrounds():
    samples = _samples(1000)  # 500 positive, 500 background
    chosen = select(samples, background_frac=0.1, max_images=0, rng=random.Random(0))
    assert sum(not s.is_background for s in chosen) == 500
    assert sum(s.is_background for s in chosen) == 50

    chosen = select(samples, background_frac=0.0, max_images=100, rng=random.Random(0))
    assert len(chosen) == 100 and all(not s.is_background for s in chosen)


def test_data_yaml_lists_classes_in_order(tmp_path: Path):
    text = data_yaml(tmp_path)
    assert f"path: {tmp_path.resolve().as_posix()}" in text
    assert "train: images/train" in text and "test: images/test" in text
    assert text.endswith("names:\n  0: D00\n  1: D10\n  2: D20\n  3: D40\n")
