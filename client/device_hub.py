"""TCP server that receives readings from the devices. One line is one JSON reading."""

import json
import logging
import socketserver
import threading
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

ADDRESS = ("127.0.0.1", 5025)
PRECISION = Decimal("0.0001")  # the service stores four decimal places

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Reading:
    device_id: str
    device_type: str
    values: dict[str, Decimal]


def parse_reading(line: bytes) -> Reading:
    """
    Raises:
        ValueError: The line is not a correct reading.
    """
    try:
        data = json.loads(line)
        values = {
            str(name): Decimal(str(value)).quantize(PRECISION)
            for name, value in data["values"].items()
        }
        reading = Reading(device_id=data["id"], device_type=data["type"], values=values)
    except (KeyError, TypeError, AttributeError, InvalidOperation) as exc:
        raise ValueError(f"incorrect reading: {exc!r}") from exc
    if not all(value.is_finite() for value in values.values()):
        raise ValueError("a value is not a number")
    return reading


class DeviceHub(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(
        self,
        on_reading: Callable[[Reading], None],
        address: tuple[str, int] = ADDRESS,
    ):
        super().__init__(address, DeviceHandler)
        self.on_reading = on_reading

    def start(self) -> None:
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def stop(self) -> None:
        self.shutdown()
        self.server_close()


class DeviceHandler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        try:
            for line in self.rfile:
                try:
                    self.server.on_reading(parse_reading(line))
                except ValueError as exc:
                    logger.warning("Skipped a reading: %s", exc)
        except OSError as exc:
            logger.info("Device disconnected: %s", exc)
