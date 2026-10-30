from __future__ import annotations

import logging
import shutil
from pathlib import Path

from .clipper import Clipper
from .config import Settings
from .db import Database
from .detectors.scene_detector import SceneDetector
from .events import VideoReadyEvent
from .storage import Storage

logger = logging.getLogger(__name__)


class Processor:
    def __init__(
        self,
        settings: Settings,
        storage: Storage,
        db: Database,
        detector: SceneDetector,
        clipper: Clipper,
    ) -> None:
        self._settings = settings
        self._storage = storage
        self._db = db
        self._detector = detector
        self._clipper = clipper

    def process(self, event: VideoReadyEvent) -> None:
        work_dir = Path(self._settings.tmp_dir) / str(event.video_id)
        work_dir.mkdir(parents=True, exist_ok=True)
        try:
            original_path = work_dir / "original.mp4"
            logger.info("downloading %s for video %d", event.s3_key, event.video_id)
            self._storage.download(event.s3_key, str(original_path))

            use_ml = getattr(self._settings, "use_ml_segmentation", False)
            if use_ml:
                clips = self._detect_ml(str(original_path))
                logger.info("ML detected %d rally window(s) for video %d", len(clips), event.video_id)
            else:
                clips = self._detector.detect(str(original_path))
                logger.info("detected %d clip(s) for video %d", len(clips), event.video_id)

            for idx, clip in enumerate(clips, start=1):
                clip_path = work_dir / f"clip_{idx}.mp4"
                cut_start, cut_end = self._clipper.cut(
                    str(original_path),
                    clip.start,
                    clip.end,
                    str(clip_path),
                    apply_roll=not use_ml,
                )
                clip_key = f"uploads/user_{event.owner_id}/videos/{event.video_id}/clips/clip_{idx}.mp4"
                self._storage.upload(str(clip_path), clip_key)
                self._db.insert_clip(event.video_id, clip_key, round(cut_start), round(cut_end))
                logger.info("created clip %d: %s (%ss-%ss)", idx, clip_key, round(cut_start), round(cut_end))

            self._db.set_status(event.video_id, "COMPLETED")
            logger.info("video %d completed with %d clip(s)", event.video_id, len(clips))
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    def _detect_ml(self, video_path: str):
        from .detectors.scene_detector import SceneClip
        from .ml.activity import compute_audio_hits, compute_motion
        from .ml.video_utils import get_duration_fps
        from .segmenter.rally_segmenter import RallySegmenter

        duration, _ = get_duration_fps(video_path)
        times, motion = compute_motion(
            video_path,
            sample_fps=self._settings.ml_activity_fps,
        )
        if len(times) == 0:
            return []

        audio_hits = None
        if self._settings.ml_audio_enabled:
            audio_hits = compute_audio_hits(
                video_path,
                times,
                hit_ratio=self._settings.ml_audio_hit_ratio,
                min_rms=self._settings.ml_audio_min_rms,
                baseline_seconds=self._settings.ml_audio_baseline_seconds,
            )

        segmenter = RallySegmenter(
            sample_fps=self._settings.ml_activity_fps,
            start_threshold=self._settings.ml_start_threshold,
            continue_threshold=self._settings.ml_continue_threshold,
            pause_seconds=self._settings.ml_pause_seconds,
            smooth_seconds=self._settings.ml_smooth_seconds,
            min_core_seconds=self._settings.ml_min_core_seconds,
            pre_roll=self._settings.pre_roll_seconds,
            post_roll=self._settings.post_roll_seconds,
            min_clip_seconds=self._settings.min_clip_seconds,
            max_clip_seconds=self._settings.max_clip_seconds,
            split_search_seconds=self._settings.ml_split_search_seconds,
            audio_motion_gate=self._settings.ml_audio_motion_gate,
        )
        windows = segmenter.segment(times, motion, audio_hits, duration)
        logger.info(
            "activity segmentation: %.1f fps, mean motion %.4f, %d window(s)",
            self._settings.ml_activity_fps,
            float(motion.mean()),
            len(windows),
        )
        return [SceneClip(w.start, w.end) for w in windows]
