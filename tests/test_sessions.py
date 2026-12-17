import asyncio
from uuid import uuid4

import pytest

from service.repositories import sessions as repository

URL = "/api/v1/sessions"
MEASURED_AT = "2026-12-15T10:00:10Z"


def make_point(number: int, parameter: str, value: str) -> dict:
    return {
        "number": number,
        "parameter": parameter,
        "value": value,
        "measured_at": MEASURED_AT,
    }


def make_session(**changes) -> dict:
    return {
        "id": str(uuid4()),
        "device_id": "TS-001",
        "device_type": "ThermoSensor",
        "operator_name": "Jack",
        "started_at": "2026-12-15T10:00:00Z",
        "finished_at": "2026-12-15T10:01:00Z",
        "status": "passed",
        "measurements": [
            {
                "number": 2,
                "parameter": "humidity",
                "value": "0.2",
                "measured_at": "2026-12-15T10:00:20Z",
            },
            {
                "number": 1,
                "parameter": "temperature",
                "value": "0.1",
                "measured_at": "2026-12-15T10:00:10Z",
            },
        ],
    } | changes


async def total_tests(client) -> int:
    response = await client.get("/api/v1/stat")
    return sum(row["total_tests"] for row in response.json())


@pytest.mark.asyncio
async def test_session_is_saved_with_measurements(client):
    session = make_session()

    response = await client.post(URL, json=session)

    assert response.status_code == 201
    assert response.json() == {"id": session["id"], "created": True}

    [saved] = (await client.get(URL)).json()
    assert saved["id"] == session["id"]
    assert [(p["parameter"], p["value"]) for p in saved["measurements"]] == [
        ("temperature", "0.1000"),
        ("humidity", "0.2000"),
    ]


@pytest.mark.asyncio
async def test_repeated_session_is_not_duplicated(client):
    session = make_session()

    first = await client.post(URL, json=session)
    second = await client.post(URL, json=session)

    assert (first.status_code, second.status_code) == (201, 200)
    assert second.json() == {"id": session["id"], "created": False}
    assert len((await client.get(URL)).json()) == 1
    assert await total_tests(client) == 1


@pytest.mark.asyncio
async def test_parallel_uploads_create_one_session(client):
    session = make_session()

    responses = await asyncio.gather(
        *(client.post(URL, json=session) for _ in range(10))
    )

    assert sorted(r.status_code for r in responses) == [200] * 9 + [201]
    assert len((await client.get(URL)).json()) == 1
    assert await total_tests(client) == 1


@pytest.mark.asyncio
async def test_failure_in_the_middle_saves_nothing(client, monkeypatch):
    async def broken(*args):
        raise RuntimeError("boom")

    session = make_session()
    with monkeypatch.context() as patch:
        patch.setattr(repository, "add_to_statistics", broken)
        with pytest.raises(RuntimeError):
            await client.post(URL, json=session)

    assert (await client.get(URL)).json() == []
    assert (await client.post(URL, json=session)).status_code == 201


@pytest.mark.asyncio
async def test_statistics_count_defects_but_not_connection_errors(client):
    await client.post(URL, json=make_session(status="passed"))
    await client.post(URL, json=make_session(status="failed"))
    response = await client.post(
        URL,
        json=make_session(
            status="error", error_reason="device timeout", measurements=[]
        ),
    )

    assert response.status_code == 201
    assert len((await client.get(URL)).json()) == 3
    assert (await client.get("/api/v1/stat")).json() == [
        {
            "device_type": "ThermoSensor",
            "total_tests": 2,
            "successful_tests": 1,
            "failed_tests": 1,
        }
    ]


@pytest.mark.asyncio
async def test_list_filters_by_device_newest_first(client):
    old = make_session(started_at="2026-12-14T10:00:00Z")
    new = make_session()
    other = make_session(device_id="TS-002")
    for session in (old, new, other):
        await client.post(URL, json=session)

    response = await client.get(URL, params={"device_id": "TS-001"})

    assert [row["id"] for row in response.json()] == [new["id"], old["id"]]


POINT = {
    "number": 1,
    "parameter": "temperature",
    "value": "1",
    "measured_at": "2026-12-15T10:00:10Z",
}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "changes",
    [
        {"id": "not-a-uuid"},
        {"device_id": " "},
        {"status": "unknown"},
        {"status": "error"},  # no reason given
        {"started_at": "2026-12-15T10:00:00"},  # no time zone
        {"finished_at": "2026-12-15T09:00:00Z"},
        {"measurements": [POINT, POINT]},
        {"measurements": [POINT | {"value": "123456789.1"}]},
    ],
)
async def test_invalid_session_is_rejected(client, changes):
    response = await client.post(URL, json=make_session(**changes))

    assert response.status_code == 422
    assert (await client.get(URL)).json() == []
