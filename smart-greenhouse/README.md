# Smart Greenhouse

This is a Smart Greenhouse project created for the Design Patterns and Object-Oriented Techniques course.

The goal of Phase 1 is to build the basic structure of the application and make sure the frontend, backend, and database can communicate with each other. More features such as sensors and devices will be added in the later phases.

## Technologies

The project currently uses:

- Python and FastAPI for the backend
- PostgreSQL for the database
- SQLAlchemy for database connection
- Alembic for database migrations
- React and TypeScript for the frontend
- Vite for the frontend development server
- Tailwind CSS for styling
- Docker Compose for running PostgreSQL

## Project Structure

The project is divided into two main parts:

- `backend` - contains the FastAPI application, database connection and Alembic migrations.
- `frontend` - contains the React dashboard and user interface.

The backend is also separated into domain, application, infrastructure and interface layers so that more functionality can be added later without changing the whole project structure.

## Requirements

Before running the project, make sure you have installed:

- Python 3.11 or newer
- Node.js and npm
- Docker Desktop

## First Time Setup

First, start the PostgreSQL database from the project folder:

```bash
docker compose up -d

## Phase 12 — Production API and Realtime Updates

Phase 12 adds production API hardening, realtime WebSocket updates, device HTTP support, optional MQTT support, schema hardening, and demo seed data.

### Run the normal demo

The normal course demo does **not** require MQTT or physical hardware.

Apply the database migrations:

```bash
cd backend
python -m alembic upgrade head
```

Create/update the demo seed data:

```bash
python -m src.infrastructure.seed
```

The seed is idempotent and includes a simulation moisture sensor with:

- Sampling interval: `5` seconds
- Tracking enabled: `true`
- Protocol: `simulation`

Start the backend:

```bash
python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

Start the frontend from the `frontend` folder:

```bash
npm run dev
```

Open the dashboard:

```text
http://localhost:5174/dashboard
```

The simulated sensor should automatically create new readings approximately every 5 seconds. When the dashboard WebSocket is connected, the sensor cards update from realtime events instead of the Phase 5 readings poll.

### Dashboard WebSocket

The dashboard realtime connection is:

```text
ws://127.0.0.1:8000/api/ws
```

The dashboard WebSocket receives events such as:

- `reading.created`
- `actuator.state.changed`
- `alert.created`

The header shows the current connection state as connected, connecting, or down. If the WebSocket is unavailable, the frontend can fall back to polling.

The WebSocket is for the dashboard only. Devices do not connect to this WebSocket.

### Device HTTP

Devices using `protocol: http` can read their sampling configuration with:

```text
GET /api/devices/{device_id}/sampling
```

Example response:

```json
{
  "sampling_interval_seconds": 5,
  "tracking_enabled": true
}
```

A device can submit a reading with:

```text
POST /api/devices/{device_id}/readings
```

Example body:

```json
{
  "value": 0.42,
  "unit": "vwc"
}
```

HTTP readings are translated using the existing Phase 5 reading adapter and then passed to `ReadingIngest`. Stored HTTP readings use:

```text
source: http
```

### Optional MQTT support

MQTT is optional. A normal `docker compose up` does not start Mosquitto.

Start the MQTT broker profile with:

```bash
docker compose --profile mqtt up -d mosquitto
```

When running the backend locally in PowerShell, configure the broker before starting Uvicorn:

```powershell
$env:MQTT_BROKER_URL="mqtt://127.0.0.1:1883"
python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

MQTT devices publish readings to:

```text
greenhouse/devices/{device_id}/reading
```

Example payload:

```json
{
  "value": 0.27,
  "unit": "vwc"
}
```

The MQTT subscriber uses the same Phase 5 translator and `ReadingIngest` path as the HTTP and simulation flows. Stored MQTT readings use:

```text
source: mqtt
```

When sampling configuration is changed for a device using `protocol: mqtt`, and a broker is configured, the backend publishes a retained configuration message to:

```text
greenhouse/devices/{device_id}/config
```

Example retained payload:

```json
{
  "sampling_interval_seconds": 30,
  "tracking_enabled": true
}
```

To stop only the optional MQTT broker:

```bash
docker compose stop mosquitto
```

The simulation demo continues to work normally with Mosquitto stopped and `MQTT_BROKER_URL` unset.

### API documentation

REST API documentation is available through Scalar at:

```text
http://127.0.0.1:8000/scalar
```

Phase 12 REST endpoints include:

```text
GET  /api/devices/{device_id}/sampling
POST /api/devices/{device_id}/readings
PATCH /api/devices/{device_id}/sampling
```