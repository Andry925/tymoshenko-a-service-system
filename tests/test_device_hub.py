import queue
import socket
import threading

import pytest

from client.device_hub import DeviceHub, parse_reading
from device_sim.__main__ import DEVICES, run_device


@pytest.fixture
def hub():
    received = queue.Queue()
    hub = DeviceHub(received.put, address=("127.0.0.1", 0))
    hub.received = received
    hub.start()
    yield hub
    hub.stop()


def test_several_devices_send_at_the_same_time(hub):
    sending = threading.Event()
    sending.set()
    for device_id in DEVICES:
        threading.Thread(
            target=run_device,
            args=(device_id, sending, hub.server_address),
            daemon=True,
        ).start()

    first = {hub.received.get(timeout=3).device_id for _ in DEVICES}

    assert first == set(DEVICES)


def test_bad_line_does_not_stop_the_device(hub):
    with socket.create_connection(hub.server_address) as device:
        device.sendall(b"garbage\n")
        device.sendall(b'{"id": "A", "type": "T", "values": {"t": 1.5}}\n')
        reading = hub.received.get(timeout=3)

    assert reading.device_id == "A"
    assert str(reading.values["t"]) == "1.5000"


@pytest.mark.parametrize(
    "line",
    [
        b"",
        b"\xff",
        b"[]",
        b'{"id": "A", "type": "T"}',
        b'{"id": "A", "type": "T", "values": {"t": "warm"}}',
        b'{"id": "A", "type": "T", "values": {"t": NaN}}',
        b'{"id": "A", "type": "T", "values": {"t": null}}',
    ],
)
def test_incorrect_reading_is_rejected(line):
    with pytest.raises(ValueError):
        parse_reading(line)
