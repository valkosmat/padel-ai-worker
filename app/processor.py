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

            clips = self._detector.detect(str(original_path))
            logger.info("detected %d clip(s) for video %d", len(clips), event.video_id)

            for idx, clip in enumerate(clips, start=1):
                clip_path = work_dir / f"clip_{idx}.mp4"
                cut_start, cut_end = self._clipper.cut(str(original_path), clip.start, clip.end, str(clip_path))
                clip_key = f"uploads/user_{event.owner_id}/videos/{event.video_id}/clips/clip_{idx}.mp4"
                self._storage.upload(str(clip_path), clip_key)
                self._db.insert_clip(event.video_id, clip_key, round(cut_start), round(cut_end))
                logger.info("created clip %d: %s (%ss-%ss)", idx, clip_key, round(cut_start), round(cut_end))

            self._db.set_status(event.video_id, "COMPLETED")
            logger.info("video %d completed with %d clip(s)", event.video_id, len(clips))
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)
