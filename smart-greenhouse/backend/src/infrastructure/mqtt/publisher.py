import json
from urllib.parse import urlparse
from uuid import UUID

import paho.mqtt.publish as publish


def publish_sampling_config(
    broker_url: str,
    device_id: UUID,
    sampling_interval_seconds: int,
    tracking_enabled: bool,
) -> None:
    parsed = urlparse(
        broker_url
    )

    host = (
        parsed.hostname
        or "localhost"
    )

    port = (
        parsed.port
        or (
            8883
            if parsed.scheme
            in {"mqtts", "ssl"}
            else 1883
        )
    )

    topic = (
        "greenhouse/devices/"
        f"{device_id}/config"
    )

    payload = json.dumps(
        {
            "sampling_interval_seconds":
                sampling_interval_seconds,
            "tracking_enabled":
                tracking_enabled,
        }
    )

    publish.single(
        topic,
        payload=payload,
        hostname=host,
        port=port,
        retain=True,
    )