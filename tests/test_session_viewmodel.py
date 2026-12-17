import threading
import time
from decimal import Decimal

import httpx
import pytest

pytest.importorskip("PySide6", reason="the desktop client is not installed")

from PySide6.QtCore import QCoreApplication  # noqa: E402

from client.device_hub import Reading  # noqa: E402
from client.outbox import Outbox  # noqa: E402
from client.session_viewmodel import SessionViewModel  # noqa: E402


class FakeApi:
    def __init__(self):
        self.online = True
        self.saved: list[dict] = []

    def create_session(self, session: dict) -> None:
        if not self.online:
            raise httpx.ConnectError("service is down")
        self.saved.append(session)

    def get_sessions(self) -> list[dict]:
        if not self.online:
            raise httpx.ConnectError("service is down")
        return list(self.saved)


def wait_for(condition, timeout: float = 3.0) -> None:
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "condition was not met in time"
        QCoreApplication.processEvents()
        time.sleep(0.005)


def send(view_model, device_id: str, *, times: int = 1, **values) -> None:
    reading = Reading(
        device_id=device_id,
        device_type="ThermoSensor",
        values={name: Decimal(str(value)) for name, value in values.items()},
    )
    for _ in range(times):
        view_model.receive(reading)
    QCoreApplication.processEvents()


@pytest.fixture
def api():
    return FakeApi()


@pytest.fixture
def view_model(api, tmp_path):
    app = QCoreApplication.instance() or QCoreApplication([])
    view_model = SessionViewModel(api=api, outbox=Outbox(tmp_path))
    send(view_model, "A", temperature=24)
    send(view_model, "B", temperature=31, battery=90)
    yield view_model
    view_model.shutdown()
    app.processEvents()


def start(view_model, *devices: str) -> None:
    for device_id in devices:
        view_model.selectDevice(device_id, True)
    view_model.setLimit("temperature", "max", "28")
    view_model.start("Jack")


def test_parameters_come_from_selected_devices(view_model):
    assert view_model.deviceIds == ["A", "B"]
    assert view_model.parameters == []

    view_model.selectDevice("A", True)
    assert view_model.parameters == ["temperature"]
    view_model.selectDevice("B", True)
    assert view_model.parameters == ["temperature", "battery"]
    view_model.selectDevice("B", False)
    assert view_model.parameters == ["temperature"]


def test_data_of_a_new_device_is_ready_before_its_row_appears(view_model):
    ready = []
    view_model.deviceIdsChanged.connect(
        lambda: ready.append(set(view_model.deviceIds) <= set(view_model.devices))
    )
    send(view_model, "C", temperature=24)

    assert ready == [True]


def test_two_devices_are_checked_at_once(view_model, api):
    start(view_model, "A", "B")
    assert view_model.running

    send(view_model, "A", times=5, temperature=24)
    assert view_model.running  # B is not finished yet
    send(view_model, "B", times=5, temperature=31)

    assert not view_model.running
    assert view_model.message == "Finished: 1 passed, 1 failed"
    wait_for(lambda: len(view_model.sessions) == 2)
    assert {s["device_id"]: s["status"] for s in api.saved} == {
        "A": "passed",
        "B": "failed",
    }


def test_only_selected_devices_are_checked(view_model, api):
    start(view_model, "A")
    send(view_model, "B", times=5, temperature=31)
    send(view_model, "A", times=5, temperature=24)
    wait_for(lambda: view_model.sessions)

    assert [s["device_id"] for s in api.saved] == ["A"]


def test_results_wait_in_queue_while_service_is_offline(view_model, api):
    api.online = False
    start(view_model, "A")
    send(view_model, "A", times=5, temperature=24)
    wait_for(lambda: view_model.queueSize == 1 and not view_model._syncing)
    assert not view_model.serviceOnline

    api.online = True
    view_model.sync()
    wait_for(lambda: view_model.queueSize == 0)
    assert view_model.serviceOnline


@pytest.mark.parametrize(
    ("operator", "devices", "maximum", "message"),
    [
        (" ", ["A"], "28", "Enter an operator"),
        ("Jack", [], "28", "Enter an operator"),
        ("Jack", ["A"], "", "Enter an operator"),
        ("Jack", ["A"], "hot", "'hot' is not a number"),
    ],
)
def test_start_explains_what_is_missing(
    view_model, operator, devices, maximum, message
):
    for device_id in devices:
        view_model.selectDevice(device_id, True)
    view_model.setLimit("temperature", "max", maximum)
    view_model.start(operator)

    assert not view_model.running
    assert message in view_model.message


def test_state_changes_only_in_the_interface_thread(view_model, monkeypatch):
    # Checks the assignment itself: Qt may move a connected lambda to another thread.
    threads = set()
    update = SessionViewModel._update

    def recording_update(self, *args, **kwargs):
        threads.add(threading.get_ident())
        update(self, *args, **kwargs)

    monkeypatch.setattr(SessionViewModel, "_update", recording_update)
    start(view_model, "A")
    sender = threading.Thread(
        target=lambda: [
            view_model.receive(
                Reading("A", "ThermoSensor", {"temperature": Decimal(24)})
            )
            for _ in range(5)
        ]
    )
    sender.start()
    sender.join()
    wait_for(lambda: view_model.sessions)

    assert threads == {threading.get_ident()}


def test_closing_the_app_saves_the_interrupted_check(view_model, api, tmp_path):
    api.online = False
    start(view_model, "A")
    view_model.shutdown()

    assert len(Outbox(tmp_path).pending()) == 1
