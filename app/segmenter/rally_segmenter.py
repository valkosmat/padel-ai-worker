from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class PointSegment:
    start: float
    end: float
    confidence: float = 0.5


class RallySegmenter:
    def __init__(
        self,
        min_point_seconds: float = 4.0,
        max_point_seconds: float = 120.0,
        min_pause_seconds: float = 1.5,
        pause_motion_threshold: float = 0.005,
        smooth_window: int = 7,
        pre_roll: float = 0.8,
        post_roll: float = 0.8,
    ):
        self.min_point_seconds = min_point_seconds
        self.max_point_seconds = max_point_seconds
        self.min_pause_seconds = min_pause_seconds
        self.pause_motion_threshold = pause_motion_threshold
        self.smooth_window = smooth_window
        self.pre_roll = pre_roll
        self.post_roll = post_roll

    def segment(self, motion_1s, duration: float):
        n = len(motion_1s)
        if n == 0:
            return []
        # smooth
        sm = []
        for i in range(n):
            lo = max(0, i - self.smooth_window // 2)
            hi = min(n, i + self.smooth_window // 2 + 1)
            sm.append(sum(motion_1s[lo:hi]) / (hi - lo))
        med = sorted(sm)[len(sm) // 2]
        thresh = max(self.pause_motion_threshold, med * 0.15)
        pauses = [s < thresh for s in sm]
        intervals = []
        run = None
        for i in range(n):
            if pauses[i]:
                if run is None:
                    run = i
            else:
                if run is not None and i - run >= self.min_pause_seconds:
                    intervals.append((run, i))
                run = None
        if run is not None and n - run >= self.min_pause_seconds:
            intervals.append((run, n))
        points = []
        prev_end = 0
        for (a, b) in intervals:
            if a - prev_end >= self.min_point_seconds:
                s = max(0.0, prev_end - self.pre_roll)
                e = min(duration, a + self.post_roll)
                if e - s >= self.min_point_seconds and e - s <= self.max_point_seconds:
                    points.append(PointSegment(start=s, end=e, confidence=0.6))
            prev_end = b
        if n - prev_end >= self.min_point_seconds:
            s = max(0.0, prev_end - self.pre_roll)
            e = min(duration, n + self.post_roll)
            if e - s >= self.min_point_seconds and e - s <= self.max_point_seconds:
                points.append(PointSegment(start=s, end=e, confidence=0.6))
        # merge close points
        merged = []
        for p in points:
            if not merged:
                merged.append(p)
                continue
            last = merged[-1]
            if p.start <= last.end + 3.0:
                last.end = max(last.end, p.end)
            else:
                merged.append(p)
        return merged
