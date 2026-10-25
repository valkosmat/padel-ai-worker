from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np


@dataclass
class CourtHomography:
    H: np.ndarray
    H_inv: np.ndarray | None = None

    def transform_points(self, pts: np.ndarray) -> np.ndarray:
        if pts.ndim == 1:
            pts = pts.reshape(1, 2)
        pts = pts.reshape(-1, 1, 2).astype(np.float32)
        out = cv2.perspectiveTransform(pts, self.H)
        return out.reshape(-1, 2)

    @classmethod
    def from_json(cls, path: str | Path) -> "CourtHomography":
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        H = np.array(data["H"], dtype=np.float64)
        H_inv = data.get("H_inv")
        if H_inv is not None:
            H_inv = np.array(H_inv, dtype=np.float64)
        else:
            try:
                H_inv = np.linalg.inv(H)
            except Exception:
                H_inv = None
        return cls(H=H, H_inv=H_inv)

    @classmethod
    def identity(cls) -> "CourtHomography":
        return cls(H=np.eye(3, dtype=np.float64))


def load_homography_from_env_or_file(settings) -> CourtHomography:
    env_path = getattr(settings, "court_homography_path", None)
    if env_path and Path(env_path).exists():
        try:
            return CourtHomography.from_json(env_path)
        except Exception:
            pass
    env_json = getattr(settings, "court_homography_json", None)
    if env_json:
        try:
            data = json.loads(env_json)
            H = np.array(data["H"], dtype=np.float64)
            H_inv = np.linalg.inv(H) if data.get("H_inv") is None else np.array(data["H_inv"], dtype=np.float64)
            return CourtHomography(H=H, H_inv=H_inv)
        except Exception:
            pass
    return CourtHomography.identity()
