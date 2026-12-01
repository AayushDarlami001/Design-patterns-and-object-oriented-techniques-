import logging
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.application.actuators.service import (
    ActuatorStateService,
)
from src.application.devices.dto import (
    DeviceDto,
    DeviceSamplingUpdateRequest,
)
from src.application.devices.family_service import (
    DeviceFamilyService,
)
from src.application.devices.mappers import (
    device_to_dto,
    devices_to_dto,
)
from src.application.devices.read_service import (
    DeviceReadService,
)
from src.application.locations.dto import (
    DeviceZoneAssignmentRequest,
)
from src.application.locations.zone_assignment_service import (
    ZoneAssignmentService,
)
from src.application.readings.dto import (
    ReadingDto,
)
from src.application.readings.factory import (
    build_reading_ingest,
)
from src.infrastructure.adapters.sensors.mqtt import (
    MqttSensorAdapter,
)
from src.infrastructure.db import get_db
from src.infrastructure.mqtt.publisher import (
    publish_sampling_config,
)
from src.infrastructure.persistence.actuator_state_repository import (
    ActuatorStateRepository,
)
from src.infrastructure.persistence.device_repository import (
    DeviceRepository,
)
from src.infrastructure.settings import (
    settings,
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/devices",
    tags=["devices"],
)


class DeviceSamplingResponse(BaseModel):
    sampling_interval_seconds: int
    tracking_enabled: bool


class DeviceReadingRequest(BaseModel):
    value: float
    unit: str


@router.get(
    "",
    response_model=list[DeviceDto],
)
def list_devices(
    family: str | None = Query(
        default=None
    ),
    role: str | None = Query(
        default=None
    ),
    db: Session = Depends(get_db),
) -> list[DeviceDto]:
    device_repository = (
        DeviceRepository(db)
    )

    actuator_state_repository = (
        ActuatorStateRepository(db)
    )

    actuator_state_service = (
        ActuatorStateService(
            actuator_state_repository
        )
    )

    read_service = DeviceReadService(
        device_repository=(
            device_repository
        ),
        actuator_state_service=(
            actuator_state_service
        ),
    )

    return read_service.list_devices(
        family=family,
        role=role,
    )


@router.post(
    "/provision",
    response_model=list[DeviceDto],
    status_code=status.HTTP_201_CREATED,
)
def provision_family(
    family: str = Query(...),
    db: Session = Depends(get_db),
) -> list[DeviceDto]:
    repository = DeviceRepository(db)

    service = DeviceFamilyService(
        repository
    )

    try:
        devices = service.provision_family(
            family
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=(
                status.HTTP_400_BAD_REQUEST
            ),
            detail=str(exc),
        ) from exc

    return devices_to_dto(
        devices
    )


@router.patch(
    "/{device_id}/zone",
    response_model=DeviceDto,
)
def assign_device_zone(
    device_id: UUID,
    request: DeviceZoneAssignmentRequest,
    db: Session = Depends(get_db),
) -> DeviceDto:
    repository = DeviceRepository(db)

    service = ZoneAssignmentService(
        repository
    )

    try:
        device = service.assign(
            device_id=device_id,
            zone_id=request.zone_id,
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=(
                status.HTTP_404_NOT_FOUND
            ),
            detail=str(exc),
        ) from exc

    if device is None:
        raise HTTPException(
            status_code=(
                status.HTTP_404_NOT_FOUND
            ),
            detail="Device not found",
        )

    return device_to_dto(
        device
    )


# Phase 12 — Device HTTP sampling config
@router.get(
    "/{device_id}/sampling",
    response_model=DeviceSamplingResponse,
)
def get_device_sampling(
    device_id: UUID,
    db: Session = Depends(get_db),
) -> DeviceSamplingResponse:
    repository = DeviceRepository(db)

    device = repository.get_device(
        device_id
    )

    if device is None:
        raise HTTPException(
            status_code=(
                status.HTTP_404_NOT_FOUND
            ),
            detail="Device not found",
        )

    return DeviceSamplingResponse(
        sampling_interval_seconds=(
            device.sampling_interval_seconds
        ),
        tracking_enabled=(
            device.tracking_enabled
        ),
    )


@router.patch(
    "/{device_id}/sampling",
    response_model=DeviceDto,
)
def update_sampling(
    device_id: UUID,
    request: DeviceSamplingUpdateRequest,
    db: Session = Depends(get_db),
) -> DeviceDto:
    if (
        request.sampling_interval_seconds
        < 5
    ):
        raise HTTPException(
            status_code=(
                status.HTTP_400_BAD_REQUEST
            ),
            detail=(
                "Sampling interval must be "
                "at least 5 seconds"
            ),
        )

    repository = DeviceRepository(db)

    device = repository.update_sampling(
        device_id=device_id,
        sampling_interval_seconds=(
            request.sampling_interval_seconds
        ),
        tracking_enabled=(
            request.tracking_enabled
        ),
    )

    if device is None:
        raise HTTPException(
            status_code=(
                status.HTTP_404_NOT_FOUND
            ),
            detail="Device not found",
        )

    protocol = (
        device.default_config.get(
            "protocol",
            "simulation",
        )
    )

    # Phase 12:
    # MQTT devices receive their sampling
    # configuration through a retained
    # broker message.
    #
    # HTTP devices do not receive a push;
    # they GET /sampling themselves.
    if (
        protocol == "mqtt"
        and settings.mqtt_broker_url
    ):
        try:
            publish_sampling_config(
                broker_url=(
                    settings.mqtt_broker_url
                ),
                device_id=device.id,
                sampling_interval_seconds=(
                    device.sampling_interval_seconds
                ),
                tracking_enabled=(
                    device.tracking_enabled
                ),
            )

        except Exception as exc:
            logger.exception(
                "Failed to publish MQTT "
                "sampling config for %s",
                device.id,
            )

            raise HTTPException(
                status_code=(
                    status.HTTP_503_SERVICE_UNAVAILABLE
                ),
                detail=(
                    "Sampling was updated, "
                    "but MQTT config publish failed"
                ),
            ) from exc

    return device_to_dto(
        device
    )


# Phase 12 — Device HTTP readings
#
# The route translates the payload with
# the Phase 5 adapter and passes the
# translated Reading to ReadingIngest.
#
# ReadingIngest is responsible for both
# persistence and reading.created.
@router.post(
    "/{device_id}/readings",
    response_model=ReadingDto,
    status_code=status.HTTP_201_CREATED,
)
def post_device_reading(
    device_id: UUID,
    request: DeviceReadingRequest,
    db: Session = Depends(get_db),
) -> ReadingDto:
    repository = DeviceRepository(db)

    device = repository.get_device(
        device_id
    )

    if device is None:
        logger.warning(
            "Ignoring HTTP reading for "
            "unknown device %s",
            device_id,
        )

        raise HTTPException(
            status_code=(
                status.HTTP_404_NOT_FOUND
            ),
            detail="Device not found",
        )

    if device.role != "sensor":
        raise HTTPException(
            status_code=(
                status.HTTP_400_BAD_REQUEST
            ),
            detail="Device is not a sensor",
        )

    protocol = (
        device.default_config.get(
            "protocol",
            "simulation",
        )
    )

    if protocol != "http":
        raise HTTPException(
            status_code=(
                status.HTTP_400_BAD_REQUEST
            ),
            detail=(
                "Device protocol is not http"
            ),
        )

    payload = {
        "value": request.value,
        "unit": request.unit,
    }

    translator = MqttSensorAdapter(
        payload=payload,
        source="http",
    )

    try:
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

        ingest = build_reading_ingest(
            db
        )

        return ingest.record(
            device_id=device.id,
            translated_reading=(
                translated_reading
            ),
        )

    except LookupError as exc:
        logger.warning(
            "Ignoring HTTP reading for "
            "unknown device %s",
            device_id,
        )

        raise HTTPException(
            status_code=(
                status.HTTP_404_NOT_FOUND
            ),
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=(
                status.HTTP_400_BAD_REQUEST
            ),
            detail=str(exc),
        ) from exc