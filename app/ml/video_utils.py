from __future__ import annotations

import subprocess
from typing import Generator

import cv2
import numpy as np


def get_duration_fps(path: str):
    cap = cv2.VideoCapture(path)
    try:
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        dur = n / fps if fps else 0.0
        return dur, fps
    finally:
        cap.release()


def iter_frames(path: str, sample_fps: float | None = None):
    cap = cv2.VideoCapture(path)
    try:
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        if sample_fps is None or sample_fps >= fps:
            step = 1
        else:
            step = max(1, int(round(fps / sample_fps)))
        i = 0
        while True:
            ok, fr = cap.read()
            if not ok:
                break
            if i % step == 0:
                t = i / fps
                yield t, fr
            i += 1
    finally:
        cap.release()


def extract_audio_rms(path: str, window_sec: float = 1.0, sr: int = 8000):
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
        capture_output=True,
    )
    if not p.stdout:
        return []
    import numpy as _np

    audio = _np.frombuffer(p.stdout, dtype=_np.int16).astype(_np.float32)
    win = int(window_sec * sr)
    if win <= 0:
        win = sr
    out = []
    for k in range(0, len(audio), win):
        chunk = audio[k : k + win]
        if len(chunk) == 0:
            break
        rms = float(_np.sqrt(_np.mean(chunk ** 2)))
        t = k / sr
        out.append((t, rms))
    return out
