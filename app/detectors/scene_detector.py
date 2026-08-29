from __future__ import annotations

import dataclasses

import cv2
import numpy as np

from ..config import Settings


@dataclasses.dataclass(frozen=True)
class SceneClip:
    start: float
    end: float


class SceneDetector:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def detect(self, video_path: str) -> list[SceneClip]:
        cap = cv2.VideoCapture(video_path)
        try:
            fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
            frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0
            if frame_count <= 0:
                return []

            duration = frame_count / fps
            sample_step = max(1, round(fps / self._settings.sample_fps))

            timestamps: list[float] = []
            signatures: list[np.ndarray] = []
            gray_frames: list[np.ndarray] = []
            black_fractions: list[float] = []

            index = 0
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                if index % sample_step == 0:
                    small = cv2.resize(frame, (160, self._settings.frame_height_analysis))
                    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
                    timestamps.append(index / fps)
                    signatures.append(self._signature(hsv))
                    gray_frames.append(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY))
                    black_fractions.append(self._black_fraction(hsv))
                index += 1

            if len(signatures) < 2:
                return []

            sims = [self._similarity(signatures[i - 1], signatures[i]) for i in range(1, len(signatures))]
            mads = [self._mad(gray_frames[i - 1], gray_frames[i]) for i in range(1, len(gray_frames))]
            return self._build_clips(timestamps, sims, mads, black_fractions, duration)
        finally:
            cap.release()

    def _build_clips(
        self,
        timestamps: list[float],
        sims: list[float],
        mads: list[float],
        black_fractions: list[float],
        duration: float,
    ) -> list[SceneClip]:
        raw_boundaries: list[float] = []
        for i, sim in enumerate(sims):
            is_scene_shift = sim < self._settings.scene_shift_threshold
            is_black = black_fractions[i + 1] > self._settings.black_frame_threshold
            if is_scene_shift or is_black:
                raw_boundaries.append(timestamps[i + 1])

        boundaries: list[float] = []
        for ts in raw_boundaries:
            if boundaries and ts - boundaries[-1] <= self._settings.boundary_merge_seconds:
                continue
            boundaries.append(ts)

        points = [0.0, *boundaries, duration]
        clips: list[SceneClip] = []
        for i in range(len(points) - 1):
            seg_start = points[i]
            seg_end = points[i + 1]
            length = seg_end - seg_start
            if length < self._settings.min_clip_seconds or length > self._settings.max_clip_seconds:
                continue
            if self._is_static(timestamps, mads, seg_start, seg_end):
                continue
            clips.append(SceneClip(seg_start, seg_end))

        return clips

    def _is_static(self, timestamps: list[float], mads: list[float], seg_start: float, seg_end: float) -> bool:
        inside_mads: list[float] = []
        for k, ts in enumerate(timestamps):
            if ts < seg_start or ts > seg_end:
                continue
            if k + 1 < len(timestamps) and timestamps[k + 1] <= seg_end:
                inside_mads.append(mads[k])
        if not inside_mads:
            return False
        ordered = sorted(inside_mads)
        median = ordered[len(ordered) // 2]
        return median < self._settings.max_static_mad

    def _signature(self, hsv_frame: np.ndarray) -> np.ndarray:
        small = cv2.resize(hsv_frame, (160, self._settings.frame_height_analysis))
        hists: list[np.ndarray] = []
        for channel, bins, rng in ((0, 32, (0, 180)), (1, 32, (0, 256)), (2, 32, (0, 256))):
            hist = cv2.calcHist([small], [channel], None, [bins], rng).flatten()
            hists.append(hist)
        hist = np.concatenate(hists)
        normalized = hist.astype(np.float64)
        total = float(normalized.sum())
        if total > 0:
            normalized = normalized / total
        return normalized

    def _black_fraction(self, hsv_frame: np.ndarray) -> float:
        small = cv2.resize(hsv_frame, (160, self._settings.frame_height_analysis))
        value = small[:, :, 2]
        return float(np.mean(value < 24))

    @staticmethod
    def _similarity(a: np.ndarray, b: np.ndarray) -> float:
        denom = float(np.linalg.norm(a) * np.linalg.norm(b))
        if denom == 0:
            return 0.0
        return float(np.dot(a, b) / denom)

    @staticmethod
    def _mad(a: np.ndarray, b: np.ndarray) -> float:
        diff = np.abs(a.astype(np.int16) - b.astype(np.int16))
        return float(np.mean(diff))
