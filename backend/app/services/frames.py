"""Drawing detections on frames and saving them as JPEG."""

from pathlib import Path

import cv2
import numpy as np

# BGR
CLASS_COLORS = {
    "pothole": (40, 40, 220),
    "alligator_crack": (0, 140, 255),
    "transverse_crack": (0, 200, 255),
    "longitudinal_crack": (0, 230, 200),
}
CLASS_LABELS = {
    "pothole": "udarna rupa",
    "alligator_crack": "mrezasta pukotina",  # OpenCV fonts have no diacritics
    "transverse_crack": "poprecna pukotina",
    "longitudinal_crack": "uzduzna pukotina",
}


MAX_FRAME_WIDTH = 1280  # saved frames are downscaled to this width


def fit_width(frame: np.ndarray, max_width: int = MAX_FRAME_WIDTH) -> np.ndarray:
    h, w = frame.shape[:2]
    if w <= max_width:
        return frame
    return cv2.resize(frame, (max_width, round(h * max_width / w)), interpolation=cv2.INTER_AREA)


def draw_detection(frame: np.ndarray, bbox: tuple[float, float, float, float], damage_class: str,
                   confidence: float) -> np.ndarray:
    """Copy of the frame with the normalized bbox [x, y, w, h] and a 'class 0.81' label."""
    img = frame.copy()
    h, w = img.shape[:2]
    x, y, bw, bh = bbox
    p1 = (int(x * w), int(y * h))
    p2 = (int((x + bw) * w), int((y + bh) * h))
    color = CLASS_COLORS.get(damage_class, (255, 255, 255))
    thickness = max(2, w // 400)
    cv2.rectangle(img, p1, p2, color, thickness)
    label = f"{CLASS_LABELS.get(damage_class, damage_class)} {confidence:.2f}"
    scale = max(0.5, w / 1600)
    (tw, th), base = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, scale, 1)
    ty = p1[1] - 4 if p1[1] - th - base - 4 > 0 else p2[1] + th + 4
    cv2.rectangle(img, (p1[0], ty - th - base), (p1[0] + tw + 4, ty + base), color, -1)
    cv2.putText(img, label, (p1[0] + 2, ty), cv2.FONT_HERSHEY_SIMPLEX, scale, (255, 255, 255), 1, cv2.LINE_AA)
    return img


def save_jpeg(image: np.ndarray, path: Path, quality: int = 85) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(path), image, [cv2.IMWRITE_JPEG_QUALITY, quality]):
        raise OSError(f"Ne mogu da sačuvam sliku {path}")
