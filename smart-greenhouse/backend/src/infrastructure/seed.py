from uuid import UUID

from src.infrastructure.db import SessionLocal
from src.infrastructure.persistence.models import (
    DeviceRow,
    LocationRow,
    ZoneRow,
)


DEMO_LOCATION_ID = UUID(
    "10000000-0000-0000-0000-000000000001"
)

DEMO_ZONE_ID = UUID(
    "10000000-0000-0000-0000-000000000002"
)

DEMO_SENSOR_ID = UUID(
    "10000000-0000-0000-0000-000000000003"
)


def seed_demo_data() -> None:
    db = SessionLocal()

    try:
        # -------------------------------------------------
        # Demo location
        # -------------------------------------------------
        location = db.get(
            LocationRow,
            DEMO_LOCATION_ID,
        )

        if location is None:
            location = LocationRow(
                id=DEMO_LOCATION_ID,
                name="Demo Greenhouse",
            )

            db.add(location)
        else:
            location.name = (
                "Demo Greenhouse"
            )

        db.flush()

        # -------------------------------------------------
        # Demo zone
        # -------------------------------------------------
        zone = db.get(
            ZoneRow,
            DEMO_ZONE_ID,
        )

        if zone is None:
            zone = ZoneRow(
                id=DEMO_ZONE_ID,
                location_id=(
                    DEMO_LOCATION_ID
                ),
                name="Demo Zone",
                moisture_threshold_low=0.20,
                moisture_threshold_high=0.80,
                schedule={},
            )

            db.add(zone)
        else:
            zone.location_id = (
                DEMO_LOCATION_ID
            )
            zone.name = "Demo Zone"
            zone.moisture_threshold_low = (
                0.20
            )
            zone.moisture_threshold_high = (
                0.80
            )

        db.flush()

        # -------------------------------------------------
        # Phase 12 required simulation sensor
        # -------------------------------------------------
        sensor = db.get(
            DeviceRow,
            DEMO_SENSOR_ID,
        )

        if sensor is None:
            sensor = DeviceRow(
                id=DEMO_SENSOR_ID,
                device_type=(
                    "moisture_sensor"
                ),
                role="sensor",
                display_name=(
                    "Phase 12 Demo Moisture Sensor"
                ),
                device_family=(
                    "simulation"
                ),
                default_config={
                    "protocol":
                        "simulation",
                    "unit":
                        "vwc",
                    "sampling_interval":
                        5,
                    "moisture_threshold":
                        20,
                },
                location_id=(
                    DEMO_LOCATION_ID
                ),
                zone_id=(
                    DEMO_ZONE_ID
                ),
                sampling_interval_seconds=5,
                tracking_enabled=True,
            )

            db.add(sensor)

        else:
            sensor.device_type = (
                "moisture_sensor"
            )
            sensor.role = "sensor"
            sensor.display_name = (
                "Phase 12 Demo Moisture Sensor"
            )
            sensor.device_family = (
                "simulation"
            )
            sensor.default_config = {
                "protocol":
                    "simulation",
                "unit":
                    "vwc",
                "sampling_interval":
                    5,
                "moisture_threshold":
                    20,
            }
            sensor.location_id = (
                DEMO_LOCATION_ID
            )
            sensor.zone_id = (
                DEMO_ZONE_ID
            )
            sensor.sampling_interval_seconds = (
                5
            )
            sensor.tracking_enabled = True

        db.commit()

        print(
            "Phase 12 demo seed ready."
        )
        print(
            "Location:",
            DEMO_LOCATION_ID,
        )
        print(
            "Zone:",
            DEMO_ZONE_ID,
        )
        print(
            "Simulation sensor:",
            DEMO_SENSOR_ID,
        )
        print(
            "Sampling interval: 5 seconds"
        )
        print(
            "Tracking enabled: True"
        )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_data()