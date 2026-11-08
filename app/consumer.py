from __future__ import annotations

import json
import logging

import confluent_kafka

from .config import Settings
from .db import Database
from .events import VideoReadyEvent
from .processor import Processor

logger = logging.getLogger(__name__)


class AiWorkerConsumer:
    def __init__(self, settings: Settings, processor: Processor, db: Database) -> None:
        self._settings = settings
        self._processor = processor
        self._db = db
        conf = {
            "bootstrap.servers": settings.kafka_broker,
            "group.id": settings.kafka_group_id,
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
            "topic.metadata.refresh.interval.ms": 5000,
        }
        self._consumer = confluent_kafka.Consumer(conf)

    def run(self) -> None:
        self._consumer.subscribe([self._settings.kafka_topic])
        logger.info("subscribed to topic %s", self._settings.kafka_topic)
        try:
            while True:
                msg = self._consumer.poll(self._settings.kafka_poll_timeout_sec)
                if msg is None:
                    continue
                if msg.error():
                    logger.error("kafka error: %s", msg.error())
                    continue
                self._handle(msg)
        except KeyboardInterrupt:
            logger.info("consumer stopped")
        finally:
            self._consumer.close()

    def _handle(self, msg) -> None:
        try:
            event = VideoReadyEvent.from_dict(json.loads(msg.value().decode("utf-8")))
            logger.info("received event for video %d", event.video_id)
            self._processor.process(event)
            self._consumer.commit(message=msg)
        except Exception:
            logger.exception("failed to process message %s", msg.key())
            try:
                payload = json.loads(msg.value().decode("utf-8"))
                self._db.set_status(int(payload["video_id"]), "FAILED")
            except Exception:
                logger.exception("failed to mark video as FAILED")
            self._consumer.commit(message=msg)
