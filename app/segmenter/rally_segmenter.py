from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class RallyWindow:
    start: float
    end: float
    confidence: float = 0.5


class RallySegmenter:
    def __init__(
        self,
        sample_fps: float = 10.0,
        start_threshold: float = 0.03,
        continue_threshold: float | None = None,
        pause_seconds: float = 3.0,
        smooth_seconds: float = 0.5,
        min_core_seconds: float = 2.5,
        pre_roll: float = 1.5,
        post_roll: float = 1.5,
        min_clip_seconds: float = 5.0,
        max_clip_seconds: float = 60.0,
        split_search_seconds: float = 12.0,
        audio_motion_gate: float = 0.01,
    ) -> None:
        self.sample_fps = sample_fps
        self.start_threshold = start_threshold
        self.continue_threshold = (
            continue_threshold if continue_threshold is not None else start_threshold * 0.5
        )
        self.pause_seconds = pause_seconds
        self.smooth_seconds = smooth_seconds
        self.min_core_seconds = min_core_seconds
        self.pre_roll = pre_roll
        self.post_roll = post_roll
        self.min_clip_seconds = min_clip_seconds
        self.max_clip_seconds = max_clip_seconds
        self.split_search_seconds = split_search_seconds
        self.audio_motion_gate = audio_motion_gate

    def segment(
        self,
        times: np.ndarray,
        motion: np.ndarray,
        audio_hits: np.ndarray | None,
        duration: float,
    ) -> list[RallyWindow]:
        if len(times) == 0 or len(motion) == 0:
            return []

        signal = self._smooth(motion)
        cores = self._hysteresis(times, signal, audio_hits)
        if not cores:
            return []

        cores = self._split_long(cores, times, signal)
        windows = self._apply_margins(cores, duration)

        result: list[RallyWindow] = []
        for window in windows:
            if window.end - window.start < self.min_clip_seconds:
                continue
            if window.end - window.start > self.max_clip_seconds:
                window.end = window.start + self.max_clip_seconds
            result.append(window)
        return result

    def _smooth(self, values: np.ndarray) -> np.ndarray:
        size = max(1, round(self.sample_fps * self.smooth_seconds))
        if size <= 1 or len(values) < size:
            return values
        pad = size // 2
        padded = np.pad(values, (pad, pad), mode="edge")
        kernel = np.ones(size, dtype=float) / size
        smoothed = np.convolve(padded, kernel, mode="valid")
        return smoothed[: len(values)]

    def _hysteresis(
        self,
        times: np.ndarray,
        signal: np.ndarray,
        audio_hits: np.ndarray | None,
    ) -> list[tuple[float, float]]:
        cores: list[tuple[float, float]] = []
        active = False
        start = 0.0
        last_active = 0.0
        for i, t in enumerate(times):
            value = float(signal[i])
            hit = (
                audio_hits is not None
                and i < len(audio_hits)
                and bool(audio_hits[i])
                and value >= self.audio_motion_gate
            )
            if not active:
                if value >= self.start_threshold:
                    active = True
                    start = float(t)
                    last_active = float(t)
                continue
            if value >= self.continue_threshold or hit:
                last_active = float(t)
            elif t - last_active >= self.pause_seconds:
                if last_active - start >= self.min_core_seconds:
                    cores.append((start, last_active))
                active = False
        if active and last_active - start >= self.min_core_seconds:
            cores.append((start, last_active))
        return cores

    def _split_long(
        self,
        cores: list[tuple[float, float]],
        times: np.ndarray,
        signal: np.ndarray,
    ) -> list[tuple[float, float]]:
        max_core = max(
            self.min_core_seconds,
            self.max_clip_seconds - self.pre_roll - self.post_roll,
        )
        output: list[tuple[float, float]] = []
        pending = list(cores)
        while pending:
            start, end = pending.pop(0)
            if end - start <= max_core:
                output.append((start, end))
                continue
            cut = self._find_cut(start, end, max_core, times, signal)
            pending.insert(0, (start, cut))
            pending.insert(1, (cut, end))
        output.sort()
        return output

    def _find_cut(
        self,
        start: float,
        end: float,
        max_core: float,
        times: np.ndarray,
        signal: np.ndarray,
    ) -> float:
        target = start + max_core
        low = max(start + self.min_core_seconds, target - self.split_search_seconds)
        high = min(end - self.min_core_seconds, target)
        if high <= low:
            return min(max(target, start + self.min_core_seconds), end - self.min_core_seconds)

        i0 = int(np.searchsorted(times, low, side="left"))
        i1 = int(np.searchsorted(times, high, side="right"))
        if i1 <= i0:
            return target

        window = signal[i0:i1]
        minimum = float(window.min())
        candidates = np.where(window <= max(minimum, minimum * 1.1))[0]
        if len(candidates) == 0:
            return target
        index = i0 + int(candidates[-1])
        return float(times[index])

    def _apply_margins(
        self,
        cores: list[tuple[float, float]],
        duration: float,
    ) -> list[RallyWindow]:
        windows: list[RallyWindow] = []
        for i, (start, end) in enumerate(cores):
            left_room = self.pre_roll
            if i > 0:
                gap = start - cores[i - 1][1]
                left_room = min(left_room, max(0.0, gap / 2.0))
            right_room = self.post_roll
            if i + 1 < len(cores):
                gap = cores[i + 1][0] - end
                right_room = min(right_room, max(0.0, gap / 2.0))
            window_start = max(0.0, start - left_room)
            window_end = min(duration, end + right_room)
            windows.append(RallyWindow(start=round(window_start, 2), end=round(window_end, 2)))
        return windows
