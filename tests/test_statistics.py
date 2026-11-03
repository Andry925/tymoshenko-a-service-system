import pytest


@pytest.mark.asyncio
async def test_get_statistics(client):
    records = [
        {
            "device_type": "MotionProtect",
            "operator_name": "Jack",
            "tested_at": "2026-01-01T10:00:00",
            "passed": True,
        },
        {
            "device_type": "MotionProtect",
            "operator_name": "Jack",
            "tested_at": "2026-01-01T11:00:00",
            "passed": False,
        },
        {
            "device_type": "DoorProtect",
            "operator_name": "Emily",
            "tested_at": "2026-01-01T12:00:00",
            "passed": True,
        },
    ]

    for record in records:
        response = await client.post(
            "/api/v1/test_result",
            json=record,
        )
        assert response.status_code == 201

    response = await client.get("/api/v1/stat")

    assert response.status_code == 200
    assert response.json() == [
        {
            "device_type": "DoorProtect",
            "total_tests": 1,
            "successful_tests": 1,
            "failed_tests": 0,
        },
        {
            "device_type": "MotionProtect",
            "total_tests": 2,
            "successful_tests": 1,
            "failed_tests": 1,
        },
    ]


@pytest.mark.asyncio
async def test_get_statistics_with_filters(client):
    records = [
        ("MotionProtect", "Jack", "2026-01-10T10:00:00", True),
        ("MotionProtect", "Jack", "2026-01-10T15:00:00", False),
        ("MotionProtect", "Jack", "2026-01-11T10:00:00", True),
        ("MotionProtect", "Emily", "2026-01-10T10:00:00", True),
        ("DoorProtect", "Jack", "2026-01-10T10:00:00", True),
    ]

    for device_type, operator, tested_at, passed in records:
        response = await client.post(
            "/api/v1/test_result",
            json={
                "device_type": device_type,
                "operator_name": operator,
                "tested_at": tested_at,
                "passed": passed,
            },
        )
        assert response.status_code == 201

    response = await client.get(
        "/api/v1/stat",
        params={
            "operator": "Jack",
            "device_type": "MotionProtect",
            "date_from": "2026-01-10",
            "date_to": "2026-01-10",
        },
    )

    assert response.status_code == 200
    assert response.json() == [
        {
            "device_type": "MotionProtect",
            "total_tests": 2,
            "successful_tests": 1,
            "failed_tests": 1,
        }
    ]
