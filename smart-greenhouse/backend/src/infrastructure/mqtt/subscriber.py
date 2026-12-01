import json
import logging
from urllib.parse import urlparse
from uuid import UUID

import paho.mqtt.client as mqtt

from src.application.readings.factory import (
    build_reading_ingest,
)
from src.infrastructure.adapters.sensors.mqtt import (
    MqttSensorAdapter,
)
from src.infrastructure.db import SessionLocal
from src.infrastructure.persistence.device_repository import (
    DeviceRepository,
)


logger = logging.getLogger(__name__)


class MqttReadingSubscriber:
    """
    Optional Phase 12 MQTT adapter.

    Broker payload
        -> Phase 5 translator
        -> ReadingIngest
        -> database
        -> shared EventBus

    This class does not publish ReadingCreated itself.
    """

    def __init__(
        self,
        broker_url: str,
    ) -> None:
        self.broker_url = broker_url

        parsed = urlparse(
            broker_url
        )

        self.host = (
            parsed.hostname
            or "localhost"
        )

        self.port = (
            parsed.port
            or (
                8883
                if parsed.scheme
                in {"mqtts", "ssl"}
                else 1883
            )
        )

        self.use_tls = (
            parsed.scheme
            in {"mqtts", "ssl"}
        )

        self.client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=(
                "smart-greenhouse-backend"
            ),
        )

        if self.use_tls:
            self.client.tls_set()

        self.client.on_connect = (
            self._on_connect
        )

        self.client.on_message = (
            self._on_message
        )

    def start(self) -> None:
        logger.info(
            "Starting MQTT subscriber "
            "for broker %s",
            self.broker_url,
        )

        # connect_async keeps application startup
        # working even if the optional broker is
        # temporarily unavailable.
        self.client.connect_async(
            self.host,
            self.port,
            keepalive=60,
        )

        self.client.loop_start()

    def stop(self) -> None:
        try:
            self.client.disconnect()
        finally:
            self.client.loop_stop()

    def _on_connect(
        self,
        client: mqtt.Client,
        userdata,
        flags,
        reason_code,
        properties,
    ) -> None:
        if reason_code != 0:
            logger.warning(
                "MQTT connection failed: %s",
                reason_code,
            )
            return

        topic = (
            "greenhouse/devices/"
            "+/reading"
        )

        client.subscribe(
            topic,
            qos=0,
        )

        logger.info(
            "MQTT subscribed to %s",
            topic,
        )

    def _on_message(
        self,
        client: mqtt.Client,
        userdata,
        message: mqtt.MQTTMessage,
    ) -> None:
        try:
            device_id = (
                self._device_id_from_topic(
                    message.topic
                )
            )

            payload = json.loads(
                message.payload.decode(
                    "utf-8"
                )
            )

            if not isinstance(
                payload,
                dict,
            ):
                raise ValueError(
                    "MQTT payload must be "
                    "a JSON object"
                )

        except (
            ValueError,
            UnicodeDecodeError,
            json.JSONDecodeError,
        ) as exc:
            logger.warning(
                "Dropping invalid MQTT "
                "reading on topic %s: %s",
                message.topic,
                exc,
            )
            return

        db = SessionLocal()

        try:
            repository = (
                DeviceRepository(db)
            )

            device = (
                repository.get_device(
                    device_id
                )
            )

            if device is None:
                logger.warning(
                    "Dropping MQTT reading "
                    "for unknown device %s",
                    device_id,
                )
                return

            if device.role != "sensor":
                logger.warning(
                    "Dropping MQTT reading "
                    "for non-sensor device %s",
                    device_id,
                )
                return

            protocol = (
                device.default_config.get(
                    "protocol",
                    "simulation",
                )
            )

            if protocol != "mqtt":
                logger.warning(
                    "Dropping MQTT reading "
                    "for device %s because "
                    "protocol is %s",
                    device_id,
                    protocol,
                )
                return

            translator = (
                MqttSensorAdapter(
                    payload=payload,
                    source="mqtt",
                )
            )

            translated_reading = (
                translator.read(
                    device_id=device.id,
                    device_type=(
                        device.device_type
                    ),
                    config=(
                        device.default_config
                    ),
                )
            )

            ingest = (
                build_reading_ingest(
                    db
                )
            )

            ingest.record(
                device_id=device.id,
                translated_reading=(
                    translated_reading
                ),
            )

        except (
            LookupError,
            ValueError,
        ) as exc:
            logger.warning(
                "Dropping MQTT reading "
                "for device %s: %s",
                device_id,
                exc,
            )

        except Exception:
            logger.exception(
                "Unexpected MQTT reading "
                "processing error"
            )

        finally:
            db.close()

    @staticmethod
    def _device_id_from_topic(
        topic: str,
    ) -> UUID:
        parts = topic.split("/")

        if (
            len(parts) != 4
            or parts[0]
            != "greenhouse"
            or parts[1]
            != "devices"
            or parts[3]
            != "reading"
        ):
            raise ValueError(
                "Invalid MQTT topic"
            )

        try:
            return UUID(
                parts[2]
            )

        except ValueError as exc:
            raise ValueError(
                "Invalid device id "
                "in MQTT topic"
            ) from exc