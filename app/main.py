from __future__ import annotations

import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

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
async def lifespan(app: FastAPI):
    storage = Storage(settings)
    db = Database(settings)
    detector = SceneDetector(settings)
    clipper = Clipper(settings)
    processor = Processor(settings, storage, db, detector, clipper)
    consumer = AiWorkerConsumer(settings, processor, db)

    thread = threading.Thread(target=consumer.run, name="kafka-consumer", daemon=True)
    thread.start()

    app.state.storage = storage
    app.state.db = db
    app.state.consumer = consumer
    app.state.consumer_thread = thread

    logger.info("AI worker started")
    yield
    logger.info("AI worker shutting down")


app = FastAPI(title="Padel AI Worker", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready")
def readiness():
    checks: dict[str, str] = {}
    ready = True

    try:
        app.state.db.ping()
        checks["database"] = "ok"
    except Exception as exc:
        logger.warning("database readiness check failed: %s", exc)
        checks["database"] = "unavailable"
        ready = False

    try:
        app.state.storage.healthcheck()
        checks["storage"] = "ok"
    except Exception as exc:
        logger.warning("storage readiness check failed: %s", exc)
        checks["storage"] = "unavailable"
        ready = False

    try:
        app.state.consumer.check_kafka()
        checks["kafka"] = "ok"
    except Exception as exc:
        logger.warning("kafka readiness check failed: %s", exc)
        checks["kafka"] = "unavailable"
        ready = False

    if not app.state.consumer_thread.is_alive():
        checks["consumer_thread"] = "stopped"
        ready = False
    else:
        checks["consumer_thread"] = "running"

    if not ready:
        return JSONResponse(status_code=503, content={"status": "not ready", "checks": checks})

    return {"status": "ready", "checks": checks}
