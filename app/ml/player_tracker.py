from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

try:
    from ultralytics import YOLO
except Exception:
    YOLO = None


@dataclass
class Track:
    track_id: int
    cls: int
    conf: float
    bbox: tuple[float, float, float, float]  # x1,y1,x2,y2
    center: tuple[float, float]


class PlayerTracker:
    def __init__(self, model_path: str = "yolov8n.pt", imgsz: int = 640, conf: float = 0.25, device: str | None = None):
        if YOLO is None:
            raise RuntimeError("ultralytics not installed")
        self.model = YOLO(model_path)
        self.imgsz = imgsz
        self.conf = conf
        self.device = device

    def track(self, frame: np.ndarray, persist: bool = True):
        results = self.model.track(frame, persist=persist, imgsz=self.imgsz, conf=self.conf, classes=[0], tracker="bytetrack.yaml", verbose=False, device=self.device)
        tracks: list[Track] = []
        if not results:
            return tracks
        res = results[0]
        if res.boxes is None:
            return tracks
        for box in res.boxes:
            xyxy = box.xyxy[0].cpu().numpy()
            x1, y1, x2, y2 = float(xyxy[0]), float(xyxy[1]), float(xyxy[2]), float(xyxy[3])
            cls = int(box.cls[0].cpu().numpy()) if box.cls is not None else 0
            conf = float(box.conf[0].cpu().numpy()) if box.conf is not None else 0.0
            tid = int(box.id[0].cpu().numpy()) if box.id is not None else -1
            cx, cy = (x1 + x2) / 2.0, y2  # feet approx
            tracks.append(Track(track_id=tid, cls=cls, conf=conf, bbox=(x1, y1, x2, y2), center=(cx, cy)))
        return tracks
