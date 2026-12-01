from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)


class Settings(BaseSettings):
    database_url: str

    api_host: str = "0.0.0.0"
    api_port: int = 8000

    cors_origins: str = (
        "http://localhost:5173"
    )

    # Phase 12 — optional MQTT broker.
    #
    # When this is None or empty, the MQTT
    # subscriber must not start and the normal
    # simulation-only course demo still works.
    mqtt_broker_url: str | None = None

    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()