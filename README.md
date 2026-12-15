# Device Testing Statistics

A small application for storing device test results and viewing aggregated statistics. It includes a **FastAPI**
backend, **PostgreSQL** database, and **PyQt5/QML** desktop client.
The desktop client communicates with the database with HTTP API .

## Tech stack

- Python 3.12, FastAPI, SQLAlchemy (async), Alembic, PostgreSQL
- PyQt5, QML, HTTPX
- Docker Compose, pytest, pytest-asyncio

## Requirements

- Docker and Docker Compose
- Python 3.12+ for running the desktop client locally

## 1. Configure the environment

Find `.env` file in the root directory these credentials are only exposed to simplify the testing of my application not
for production:

Make sure it defines these values:

```dotenv
POSTGRES_DB=user_test
POSTGRES_USER=user_user
POSTGRES_PASSWORD=somepassword
DATABASE_URL=postgresql+asyncpg://user_user:somepassword@localhost:5432/user_test
```

## 2. Start the backend

```bash
docker compose up -d --build
```

This starts PostgreSQL, waits for its healthcheck, applies Alembic migrations, and starts FastAPI.

- API documentation: http://127.0.0.1:8000/docs
- Health endpoint: http://127.0.0.1:8000/health

To inspect logs:

## 3. Import initial CSV data (once)

After the backend has started successfully, run:

```bash
docker compose run --rm api python -m service.scripts.import_csv
```

The import script loads the CSV into the `test_results` table. **It is intended for an initially empty table** 

Migrations create the table and indexes;

## 4. Run the desktop client

The desktop GUI runs **locally**, outside Docker. With the backend running on port `8000`, create or activate a Python
environment and install the client dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install PyQt5 httpx
```

Then start the client from the project root:

```bash
python client/main.py
```

The GUI supports viewing and filtering statistics, adding a test result, and deleting an individual result **by ID**.
Its HTTP client connects to `http://127.0.0.1:8000`.

## 5. Run tests

```bash
docker compose run --build --rm tests
```

Compose starts a **separate test PostgreSQL container**, applies Alembic migrations, and runs the API tests with pytest.
Tests do not use or clear the main application database.

## API endpoints

| Method   | Endpoint                          | Description                       |
|----------|-----------------------------------|-----------------------------------|
| `GET`    | `/health`                         | Basic API health response         |
| `GET`    | `/api/v1/stat`                    | Statistics grouped by device type |
| `POST`   | `/api/v1/test_result`             | Create a test result              |
| `DELETE` | `/api/v1/test_result/{record_id}` | Delete a test result by ID        |

`GET /api/v1/stat` accepts optional query parameters: `operator`, `device_type`, `date_from`, and `date_to`. Dates use
`YYYY-MM-DD`.

