import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from scalar_fastapi import get_scalar_api_reference

from src.application.alerts.setup import (
    get_event_bus,
)
from src.application.readings.factory import (
    build_reading_ingest,
)
from src.application.readings.sampler import (
    SimulationSampler,
)
from src.application.realtime.connection_manager import (
    dashboard_connection_manager,
)
from src.application.realtime.ws_subscriber import (
    register_dashboard_ws_subscriber,
)
from src.infrastructure.db import (
    SessionLocal,
)
from src.infrastructure.mqtt.subscriber import (
    MqttReadingSubscriber,
)
from src.infrastructure.persistence.device_repository import (
    DeviceRepository,
)
from src.infrastructure.persistence.reading_repository import (
    ReadingRepository,
)
from src.infrastructure.settings import (
    settings,
)
from src.interfaces.api import (
    actuator_states,
    actuators,
    alerts,
    automation,
    commands,
    devices,
    health,
    locations,
    overview,
    sensors,
    ws,
)


_dashboard_ws_registered = False


def configure_dashboard_realtime() -> None:
    global _dashboard_ws_registered

    if _dashboard_ws_registered:
        return

    register_dashboard_ws_subscriber(
        event_bus=get_event_bus(),
        connection_manager=(
            dashboard_connection_manager
        ),
    )

    _dashboard_ws_registered = True


async def simulation_sampler_loop():
    while True:
        db = SessionLocal()

        try:
            device_repository = (
                DeviceRepository(db)
            )

            reading_repository = (
                ReadingRepository(db)
            )

            ingest = build_reading_ingest(
                db
            )

            sampler = SimulationSampler(
                device_repository=(
                    device_repository
                ),
                reading_repository=(
                    reading_repository
                ),
                ingest=ingest,
            )

            sampler.run_once(
                datetime.now(
                    timezone.utc
                )
            )

        except asyncio.CancelledError:
            raise

        except Exception as exc:
            print(
                "Simulation sampler error: "
                f"{exc}"
            )

        finally:
            db.close()

        await asyncio.sleep(1)


@asynccontextmanager
async def lifespan(
    app: FastAPI,
):
    dashboard_connection_manager.bind_loop()

    configure_dashboard_realtime()

    sampler_task = asyncio.create_task(
        simulation_sampler_loop()
    )

    mqtt_subscriber: (
        MqttReadingSubscriber | None
    ) = None

    # Phase 12:
    # MQTT is optional.
    #
    # No broker URL means no MQTT connection
    # is opened and simulation still works.
    if settings.mqtt_broker_url:
        mqtt_subscriber = (
            MqttReadingSubscriber(
                settings.mqtt_broker_url
            )
        )

        mqtt_subscriber.start()

        print(
            "MQTT subscriber enabled: "
            f"{settings.mqtt_broker_url}"
        )
    else:
        print(
            "MQTT subscriber disabled "
            "(MQTT_BROKER_URL not set)"
        )

    try:
        yield

    finally:
        if mqtt_subscriber is not None:
            mqtt_subscriber.stop()

        sampler_task.cancel()

        try:
            await sampler_task

        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="Smart Greenhouse API",
    version="0.12.0",
    docs_url=None,
    redoc_url=None,
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(
    health.router
)

app.include_router(
    sensors.router
)

app.include_router(
    devices.router
)

app.include_router(
    locations.router
)

app.include_router(
    automation.router
)

app.include_router(
    overview.router
)

app.include_router(
    actuator_states.router
)

app.include_router(
    actuators.router
)

app.include_router(
    commands.router
)

app.include_router(
    alerts.router
)

app.include_router(
    ws.router
)


@app.get("/")
def root():
    return {
        "message":
            "Smart Greenhouse API",

        "api_reference":
            "/scalar",

        "openapi":
            "/openapi.json",

        "endpoints": {
            "health":
                "/health",

            "sensors":
                "/api/sensors",

            "devices":
                "/api/devices",

            "device_sampling":
                (
                    "/api/devices/"
                    "{device_id}/sampling"
                ),

            "device_readings":
                (
                    "/api/devices/"
                    "{device_id}/readings"
                ),

            "locations":
                "/api/locations",

            "automation":
                (
                    "/api/locations/"
                    "{location_id}/automation"
                ),

            "overview":
                (
                    "/api/locations/"
                    "{location_id}/overview"
                ),

            "actuator_state":
                (
                    "/api/devices/"
                    "{device_id}/state"
                ),

            "actuator_transition":
                (
                    "/api/devices/"
                    "{device_id}/transition"
                ),

            "actuator_executions":
                "/api/actuators/executions",

            "actuator_apply":
                (
                    "/api/actuators/"
                    "{device_id}/apply"
                ),

            "commands":
                "/api/commands",

            "alerts":
                "/api/alerts",

            "dashboard_websocket":
                "/api/ws",
        },
    }


@app.get(
    "/scalar",
    include_in_schema=False,
)
def scalar_api_reference():
    return get_scalar_api_reference(
        openapi_url=app.openapi_url,
        title="Smart Greenhouse API",
    )