"""Several IoT devices that connect to the application over TCP and send readings.

Type a device id and press Enter to make the device silent or let it send again.
"""

import json
import logging
import random
import socket
import threading
import time

ADDRESS = ("127.0.0.1", 5025)
INTERVAL_SECONDS = 0.5

# Parameter: (usual value, random deviation).
DEVICES = {
    "TS-001": (
        "ThermoSensor",
        {"temperature": (24, 0.3), "humidity": (45, 1), "battery": (92, 0)},
    ),
    "TS-002": (
        "ThermoSensor",
        {"temperature": (31, 0.3), "humidity": (44, 1), "battery": (88, 0)},
    ),
    "SS-001": (
        "SmokeSensor",
        {"smoke": (2, 0.3), "temperature": (23, 0.3), "battery": (80, 0)},
    ),
    "SP-001": ("SmartPlug", {"power": (60, 2), "voltage": (230, 1)}),
    "LS-001": ("LeakSensor", {"moisture": (3, 0.5), "battery": (15, 0)}),
}

logger = logging.getLogger("device_sim")


def make_reading(device_id: str) -> dict:
    device_type, parameters = DEVICES[device_id]
    return {
        "id": device_id,
        "type": device_type,
        "values": {
            name: round(random.gauss(value, deviation), 2)
            for name, (value, deviation) in parameters.items()
        },
    }


def run_device(
    device_id: str,
    sending: threading.Event,
    address: tuple[str, int] = ADDRESS,
) -> None:
    while True:
        try:
            with socket.create_connection(address) as connection:
                logger.info("%s is connected", device_id)
                while True:
                    if sending.is_set():
                        line = json.dumps(make_reading(device_id)) + "\n"
                        connection.sendall(line.encode())
                    time.sleep(INTERVAL_SECONDS)
        except OSError:
            time.sleep(1)  # the application is not running yet, try again


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sending = {device_id: threading.Event() for device_id in DEVICES}
    for device_id, event in sending.items():
        event.set()
        threading.Thread(
            target=run_device, args=(device_id, event), daemon=True
        ).start()

    logger.info("Devices: %s", ", ".join(DEVICES))
    logger.info("Type an id and press Enter to switch a device off or on")
    try:
        while True:
            device_id = input().strip().upper()
            if device_id not in sending:
                logger.info("Unknown device: %s", device_id)
            elif sending[device_id].is_set():
                sending[device_id].clear()
                logger.info("%s is silent", device_id)
            else:
                sending[device_id].set()
                logger.info("%s is sending", device_id)
    except (KeyboardInterrupt, EOFError):
        pass


if __name__ == "__main__":
    main()
