from __future__ import annotations

import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .clipper import Clipper
from .config import settings
from .consumer import AiWorkerConsumer
from .db import Database
from .detectors.scene_detector import SceneDetector
from .processor import Processor
from .storage import Storage

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    storage = Storage(settings)
    db = Database(settings)
    detector = SceneDetector(settings)
    clipper = Clipper(settings)
    processor = Processor(settings, storage, db, detector, clipper)
    consumer = AiWorkerConsumer(settings, processor, db)

    thread = threading.Thread(target=consumer.run, name="kafka-consumer", daemon=True)
    thread.start()
    logger.info("AI worker started")
    yield
    logger.info("AI worker shutting down")


app = FastAPI(title="Padel AI Worker", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
