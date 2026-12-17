# Station Console

A small workshop makes its own IoT devices. Before a device goes to a customer, it has to be tested.
In Station Console the operator selects devices, sets a minimum or a maximum for their parameters and presses Start.
The app decides which devices are good and saves the results.
If the network is down, nothing is lost: the results wait on disk and are sent later.

```text
devices  --TCP-->  desktop app (QML)  --HTTP-->  service (FastAPI)  -->  PostgreSQL
                          |
                      outbox/  results waiting for the service
```

There is no real hardware here: `device_sim` plays the role of five devices that send data at the same time.

## Tech stack

| Part        | Technology                                  |
|-------------|---------------------------------------------|
| Devices     | Python simulator, JSON lines over TCP       |
| Desktop app | PySide6, QML, HTTPX                         |
| Service     | FastAPI, SQLAlchemy 2 (async), Alembic      |
| Database    | PostgreSQL 17                               |
| Quality     | pytest, ruff, qmllint                       |
| Run         | Docker Compose                              |

## Quick start

Docker, Python 3.12+ and a free port 5432 are required. Install the desktop app once:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-client.txt
```

Then start the parts, `device_sim` and `client.main` each in its own terminal:

```bash
docker compose up -d --build   # service and database
docker compose run --rm api python -m service.scripts.import_csv   # once: demo history, 1000 results
python -m device_sim           # five devices
python -m client.main          # desktop app
```

The demo history (`data/test_results.csv`) is sample data about 7 device types, not real measurements. Import it before the first test: the
script refuses to run when the database already has results.

API documentation: http://127.0.0.1:8000/docs

The credentials in `.env` are for local use only, not for production.

## How to check devices

1. Select one or several devices. A green dot means the device is sending data.
2. Fill in `min`, `max` or both for the parameters that matter. Parameters without limits are ignored.
3. Enter the operator and press **Start**. Every selected device is checked on its next 5 readings.

| Result   | Meaning                                                                   |
|----------|---------------------------------------------------------------------------|
| `passed` | every reading is within the limits                                        |
| `failed` | at least one reading is outside the limits, the reason is shown           |
| `error`  | the check did not finish, for example no data for 3 s; not a defect       |

For example, with temperature 20-28 and battery from 20, `TS-001` passes, `TS-002` is too hot and `LS-001` has a low
battery.

## Try the failures

- Type `SS-001` and press Enter in the simulator terminal: the device stops sending. Do it again to switch it on.
- `docker compose stop api`: results wait in `outbox/`. After `docker compose start api` they are sent automatically.

The reason of every failure is also in `station.log`.

## API

| Method   | Endpoint                          | Description                              |
|----------|-----------------------------------|------------------------------------------|
| `GET`    | `/health`                         | 200, or 503 if the database is down      |
| `POST`   | `/api/v1/sessions`                | Save a check; a repeat is not duplicated |
| `GET`    | `/api/v1/sessions`                | Latest checks, filter by `device_id`     |
| `GET`    | `/api/v1/stat`                    | Statistics by device type                |
| `POST`   | `/api/v1/test_result`             | Add a result manually                    |
| `DELETE` | `/api/v1/test_result/{record_id}` | Delete a result by ID                    |

## Tests and linters

```bash
docker compose run --build --rm tests          # service, devices and queue, with a real PostgreSQL
```

The desktop app tests and the linters run locally:

```bash
pip install -r requirements-dev.txt -r requirements-client.txt
python -m pytest tests/test_session_viewmodel.py
ruff check .
pyside6-qmllint -W 0 client/qml/*.qml
```

## Claude skill

`.claude/skills/device-report` answers questions such as "are there more defects this month?". A script calculates the
numbers from the service, and Claude explains them.
