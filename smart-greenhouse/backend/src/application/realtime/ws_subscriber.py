from src.application.realtime.connection_manager import (
    ConnectionManager,
)
from src.domain.events.bus import EventBus
from src.domain.events.events import (
    ActuatorStateChanged,
    AlertCreated,
    ReadingCreated,
)


class DashboardWebSocketSubscriber:
    def __init__(
        self,
        connection_manager: ConnectionManager,
    ) -> None:
        self.connection_manager = (
            connection_manager
        )

    def handle_reading_created(
        self,
        event: ReadingCreated,
    ) -> None:
        self.connection_manager.schedule_broadcast(
            {
                "type": "reading.created",
                "payload": {
                    "device_id": (
                        str(event.device_id)
                        if event.device_id
                        else None
                    ),
                    "location_id": (
                        str(event.location_id)
                        if event.location_id
                        else None
                    ),
                    "zone_id": (
                        str(event.zone_id)
                        if event.zone_id
                        else None
                    ),
                    "value": event.value,
                    "unit": event.unit,
                    "source": event.source,
                    "recorded_at": (
                        event.recorded_at.isoformat()
                    ),
                },
            }
        )

    def handle_actuator_state_changed(
        self,
        event: ActuatorStateChanged,
    ) -> None:
        self.connection_manager.schedule_broadcast(
            {
                "type": "actuator.state.changed",
                "payload": {
                    "device_id": (
                        str(event.device_id)
                        if event.device_id
                        else None
                    ),
                    "location_id": (
                        str(event.location_id)
                        if event.location_id
                        else None
                    ),
                    "zone_id": (
                        str(event.zone_id)
                        if event.zone_id
                        else None
                    ),
                    "previous_state": (
                        event.previous_state
                    ),
                    "state": event.state,
                },
            }
        )

    def handle_alert_created(
        self,
        event: AlertCreated,
    ) -> None:
        self.connection_manager.schedule_broadcast(
            {
                "type": "alert.created",
                "payload": {
                    "id": str(event.id),
                    "location_id": (
                        str(event.location_id)
                        if event.location_id
                        else None
                    ),
                    "zone_id": (
                        str(event.zone_id)
                        if event.zone_id
                        else None
                    ),
                    "device_id": (
                        str(event.device_id)
                        if event.device_id
                        else None
                    ),
                    "severity": event.severity,
                    "message": event.message,
                    "event_type": (
                        event.source_event_type
                    ),
                    "status": event.status,
                    "created_at": (
                        event.created_at.isoformat()
                    ),
                },
            }
        )


def register_dashboard_ws_subscriber(
    event_bus: EventBus,
    connection_manager: ConnectionManager,
) -> DashboardWebSocketSubscriber:
    subscriber = DashboardWebSocketSubscriber(
        connection_manager=connection_manager,
    )

    event_bus.subscribe(
        ReadingCreated,
        subscriber.handle_reading_created,
    )

    event_bus.subscribe(
        ActuatorStateChanged,
        subscriber.handle_actuator_state_changed,
    )

    event_bus.subscribe(
        AlertCreated,
        subscriber.handle_alert_created,
    )

    return subscriber