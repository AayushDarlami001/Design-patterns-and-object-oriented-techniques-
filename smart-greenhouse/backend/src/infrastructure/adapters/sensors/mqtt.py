from datetime import datetime, timezone
from uuid import UUID

from src.domain.sensors.ports import SensorPort
from src.domain.sensors.reading import Reading


class MqttSensorAdapter(SensorPort):
    """
    Phase 5 payload translator.

    The translator was originally introduced for MQTT.
    Phase 12 also reuses it for Device HTTP.

    The source defaults to "mqtt" so all existing
    Phase 5 behavior and tests remain compatible.
    """

    def __init__(
        self,
        payload: dict,
        source: str = "mqtt",
    ):
        self.payload = payload
        self.source = source

    def read(
        self,
        device_id: UUID,
        device_type: str,
        config: dict,
    ) -> Reading:
        if "value" not in self.payload:
            raise ValueError(
                "Payload is missing value"
            )

        if "unit" not in self.payload:
            raise ValueError(
                "Payload is missing unit"
            )

        return Reading(
            device_id=device_id,
            value=float(
                self.payload["value"]
            ),
            unit=str(
                self.payload["unit"]
            ),
            source=self.source,
            recorded_at=datetime.now(
                timezone.utc
            ),
        )