import bisect
import logging
import subprocess

from .config import Settings

logger = logging.getLogger(__name__)


class Clipper:
    def __init__(self, settings: Settings) -> None:
        self._pre_roll = settings.pre_roll_seconds
        self._post_roll = settings.post_roll_seconds
        self._keyframe_cache: dict[str, list[float]] = {}

    def cut(
        self,
        video_path: str,
        start: float,
        end: float,
        out_path: str,
        apply_roll: bool = True,
    ) -> tuple[float, float]:
        if apply_roll:
            clip_start = max(0.0, start - self._pre_roll)
            clip_end = end + self._post_roll
        else:
            clip_start = start
            clip_end = end

        clip_start = self._snap_to_keyframe(video_path, clip_start)
        duration = clip_end - clip_start
        if duration <= 0:
            raise ValueError(f"invalid clip duration: start={start}, end={end}")

        cmd = [
            "ffmpeg",
            "-y",
            "-ss",
            f"{clip_start:.6f}",
            "-i",
            video_path,
            "-t",
            f"{duration:.3f}",
            "-c",
            "copy",
            out_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            raise RuntimeError(f"ffmpeg failed: {result.stderr[-2000:]}")

        return clip_start, clip_end

    def _snap_to_keyframe(self, video_path: str, start: float) -> float:
        keyframes = self._keyframes(video_path)
        if not keyframes:
            return start
        if start <= keyframes[0]:
            return 0.0
        index = bisect.bisect_right(keyframes, start) - 1
        return keyframes[index]

    def _keyframes(self, video_path: str) -> list[float]:
        cached = self._keyframe_cache.get(video_path)
        if cached is not None:
            return cached

        times: list[float] = []
        try:
            result = subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-select_streams",
                    "v:0",
                    "-show_entries",
                    "packet=pts_time,flags",
                    "-of",
                    "csv=p=0",
                    video_path,
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            for line in result.stdout.splitlines():
                parts = line.split(",")
                if len(parts) < 2 or "K" not in parts[1]:
                    continue
                try:
                    times.append(float(parts[0]))
                except ValueError:
                    continue
            times.sort()
        except Exception:
            logger.exception("failed to read keyframes from %s", video_path)
            times = []

        self._keyframe_cache[video_path] = times
        return times
