from sqlalchemy.orm import Session

from src.application.alerts.subscribers import (
    AlertPersistenceSubscriber,
    MoistureThresholdSubscriber,
)
from src.domain.events.bus import EventBus
from src.domain.events.events import (
    ActuatorStateChanged,
    CommandFailed,
    ReadingCreated,
    ThresholdCrossed,
)
from src.infrastructure.db import SessionLocal
from src.infrastructure.persistence.alert_repository import (
    AlertRepository,
)


# Phase 12 — one application-wide Observer bus.
_event_bus = EventBus()
_configured = False


def get_event_bus() -> EventBus:
    """
    Return the shared application EventBus.
    """
    configure_event_bus()
    return _event_bus


def configure_event_bus() -> EventBus:
    """
    Register persistent application subscribers once.

    Each handler creates its own database session because
    the EventBus lives for the lifetime of the application,
    while request database sessions are short-lived.
    """
    global _configured

    if _configured:
        return _event_bus

    def handle_reading_created(
        event: ReadingCreated,
    ) -> None:
        db = SessionLocal()

        try:
            subscriber = MoistureThresholdSubscriber(
                db=db,
                event_bus=_event_bus,
            )

            subscriber.handle(event)

        finally:
            db.close()

    def handle_threshold_crossed(
        event: ThresholdCrossed,
    ) -> None:
        db = SessionLocal()

        try:
            repository = AlertRepository(db)

            subscriber = AlertPersistenceSubscriber(
                repository=repository,
                event_bus=_event_bus,
            )

            subscriber.handle_threshold_crossed(
                event
            )

        finally:
            db.close()

    def handle_command_failed(
        event: CommandFailed,
    ) -> None:
        db = SessionLocal()

        try:
            repository = AlertRepository(db)

            subscriber = AlertPersistenceSubscriber(
                repository=repository,
                event_bus=_event_bus,
            )

            subscriber.handle_command_failed(
                event
            )

        finally:
            db.close()

    def handle_state_changed(
        event: ActuatorStateChanged,
    ) -> None:
        db = SessionLocal()

        try:
            repository = AlertRepository(db)

            subscriber = AlertPersistenceSubscriber(
                repository=repository,
                event_bus=_event_bus,
            )

            subscriber.handle_state_changed(
                event
            )

        finally:
            db.close()

    _event_bus.subscribe(
        ReadingCreated,
        handle_reading_created,
    )

    _event_bus.subscribe(
        ThresholdCrossed,
        handle_threshold_crossed,
    )

    _event_bus.subscribe(
        CommandFailed,
        handle_command_failed,
    )

    _event_bus.subscribe(
        ActuatorStateChanged,
        handle_state_changed,
    )

    _configured = True

    return _event_bus


def build_event_bus(
    db: Session | None = None,
) -> EventBus:
    """
    Backwards-compatible Phase 11 helper.

    Phase 12 uses one shared application EventBus.
    """
    _ = db
    return get_event_bus()