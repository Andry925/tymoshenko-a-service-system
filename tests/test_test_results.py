import pytest


@pytest.mark.asyncio
async def test_create_and_delete_test_result(client):
    payload = {
        "device_type": "ThermoSensor",
        "operator_name": "Jack",
        "tested_at": "2026-11-02T12:30:00",
        "passed": True,
    }

    response = await client.post(
        "/api/v1/test_result",
        json=payload,
    )

    assert response.status_code == 201

    record = response.json()
    assert record["device_type"] == "ThermoSensor"
    assert record["passed"] is True

    record_id = record["id"]

    response = await client.delete(f"/api/v1/test_result/{record_id}")

    assert response.status_code == 204

    response = await client.delete(f"/api/v1/test_result/{record_id}")

    assert response.status_code == 404


@pytest.mark.asyncio
@pytest.mark.parametrize("tested_at", ["invalid-date", "2026-01-01T10:00:00Z"])
async def test_create_invalid_result(client, tested_at):
    payload = {
        "device_type": "ThermoSensor",
        "operator_name": "Jack",
        "tested_at": tested_at,
        "passed": True,
    }

    response = await client.post(
        "/api/v1/test_result",
        json=payload,
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_statistics_unknown_operator(client):
    response = await client.get(
        "/api/v1/stat",
        params={"operator": "UnknownOperator"},
    )

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_statistics_after_delete(client):
    payload = {
        "device_type": "ThermoSensor",
        "operator_name": "Jack",
        "tested_at": "2026-01-10T10:00:00",
        "passed": True,
    }

    response = await client.post("/api/v1/test_result", json=payload)
    assert response.status_code == 201

    record_id = response.json()["id"]

    response = await client.get("/api/v1/stat")
    assert response.json()[0]["total_tests"] == 1

    response = await client.delete(f"/api/v1/test_result/{record_id}")
    assert response.status_code == 204

    response = await client.get("/api/v1/stat")
    assert response.json() == []
