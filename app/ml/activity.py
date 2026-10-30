from __future__ import annotations

import logging

import numpy as np
from scipy.ndimage import median_filter

from .video_utils import extract_audio_rms, iter_frames

logger = logging.getLogger(__name__)


def compute_motion(
    video_path: str,
    sample_fps: float,
    width: int = 320,
    height: int = 180,
    pixel_threshold: int = 8,
) -> tuple[np.ndarray, np.ndarray]:
    import cv2

    times: list[float] = []
    values: list[float] = []
    prev: np.ndarray | None = None
    for t, frame in iter_frames(video_path, sample_fps=sample_fps):
        small = cv2.resize(frame, (width, height))
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(np.int16)
        if prev is not None:
            times.append(float(t))
            values.append(float(np.mean(np.abs(gray - prev) > pixel_threshold)))
        prev = gray
    return np.asarray(times, dtype=float), np.asarray(values, dtype=float)


def compute_audio_hits(
    video_path: str,
    times: np.ndarray,
    hit_ratio: float = 1.6,
    min_rms: float = 2000.0,
    baseline_seconds: float = 15.0,
    window_sec: float = 0.25,
) -> np.ndarray:
    hits = np.zeros(len(times), dtype=bool)
    if len(times) == 0:
        return hits

    audio = extract_audio_rms(video_path, window_sec=window_sec, sr=8000)
    if not audio:
        logger.info("audio hits: no audio stream")
        return hits

    audio_times = np.asarray([x[0] for x in audio], dtype=float)
    rms = np.asarray([x[1] for x in audio], dtype=float)
    if len(rms) == 0 or float(rms.max()) <= 0:
        return hits

    window = max(3, round(baseline_seconds / window_sec))
    if window % 2 == 0:
        window += 1
    baseline = median_filter(rms, size=window, mode="nearest")
    ratio = rms / np.maximum(baseline, 1.0)
    hit_times = audio_times[(ratio >= hit_ratio) & (rms >= min_rms)]
    if len(hit_times) == 0:
        logger.info("audio hits: 0")
        return hits

    indexes = np.searchsorted(times, hit_times, side="right") - 1
    indexes = np.clip(indexes, 0, len(times) - 1)
    for i in np.unique(indexes):
        hits[max(0, i - 1) : min(len(times), i + 2)] = True
    logger.info("audio hits: %d events, %d frames", len(hit_times), int(hits.sum()))
    return hits
