import subprocess

from .config import Settings


class Clipper:
    def __init__(self, settings: Settings) -> None:
        self._pre_roll = settings.pre_roll_seconds
        self._post_roll = settings.post_roll_seconds

    def cut(self, video_path: str, start: float, end: float, out_path: str) -> tuple[float, float]:
        clip_start = max(0.0, start - self._pre_roll)
        clip_end = end + self._post_roll
        duration = clip_end - clip_start
        if duration <= 0:
            raise ValueError(f"invalid clip duration: start={start}, end={end}")

        cmd = [
            "ffmpeg",
            "-y",
            "-ss",
            f"{clip_start:.3f}",
            "-i",
            video_path,
            "-t",
            f"{duration:.3f}",
            "-c",
            "copy",
            "-avoid_negative_ts",
            "make_zero",
            out_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            raise RuntimeError(f"ffmpeg failed: {result.stderr[-2000:]}")

        return clip_start, clip_end
