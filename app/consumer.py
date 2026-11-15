from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

import confluent_kafka
from confluent_kafka import Producer
from confluent_kafka.admin import AdminClient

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
        self._producer = Producer({"bootstrap.servers": settings.kafka_broker})
        self._admin = AdminClient({"bootstrap.servers": settings.kafka_broker})

    def check_kafka(self) -> None:
        self._admin.list_topics(timeout=2)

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
        payload = None
        raw_text = ""
        try:
            raw_value = msg.value()
            raw_text = raw_value.decode("utf-8", errors="replace") if raw_value is not None else ""
            payload = json.loads(raw_text)
            event = VideoReadyEvent.from_dict(payload)
            logger.info("received event for video %d", event.video_id)
            self._processor.process(event)
            self._consumer.commit(message=msg)
        except Exception as exc:
            logger.exception("failed to process message %s", msg.key())
            self._publish_dlq(msg, payload if payload is not None else {"raw": raw_text}, exc)
            if isinstance(payload, dict) and "video_id" in payload:
                try:
                    self._db.set_status(int(payload["video_id"]), "FAILED")
                except Exception:
                    logger.exception("failed to mark video as FAILED")
            self._consumer.commit(message=msg)

    def _publish_dlq(self, msg, payload, error: Exception) -> None:
        envelope = {
            "event": payload,
            "error": str(error),
            "failed_at": datetime.now(timezone.utc).isoformat(),
        }
        try:
            self._producer.produce(
                self._settings.kafka_dlq_topic,
                key=msg.key(),
                value=json.dumps(envelope).encode("utf-8"),
            )
            remaining = self._producer.flush(5)
            if remaining:
                logger.error("failed to flush %d DLQ message(s)", remaining)
        except Exception:
            logger.exception("failed to publish message to DLQ")
