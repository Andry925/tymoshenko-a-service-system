"""Check of one device against the limits chosen by the operator."""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from client.device_hub import Reading

READINGS_PER_CHECK = 5
SILENCE_SECONDS = 3.0


@dataclass(frozen=True)
class Limit:
    parameter: str
    minimum: Decimal | None = None
    maximum: Decimal | None = None

    def violation(self, value: Decimal) -> str | None:
        if self.minimum is not None and value < self.minimum:
            return f"{self.parameter} {value:.2f} is below {self.minimum}"
        if self.maximum is not None and value > self.maximum:
            return f"{self.parameter} {value:.2f} is above {self.maximum}"
        return None


def parse_limit(parameter: str, minimum: str, maximum: str) -> Limit | None:
    """
    Returns:
        The limit, or None if both fields are empty.

    Raises:
        ValueError: A field is not a number, or the minimum is above the maximum.
    """
    low, high = (parse_number(parameter, text) for text in (minimum, maximum))
    if low is None and high is None:
        return None
    if low is not None and high is not None and low > high:
        raise ValueError(f"{parameter}: the minimum is above the maximum")
    return Limit(parameter=parameter, minimum=low, maximum=high)


def parse_number(parameter: str, text: str) -> Decimal | None:
    text = text.strip().replace(",", ".")
    if not text:
        return None
    try:
        number = Decimal(text)
    except InvalidOperation:
        number = None
    if number is None or not number.is_finite():
        raise ValueError(f"{parameter}: {text!r} is not a number")
    return number


class DeviceCheck:
    def __init__(
        self, *, device_id: str, device_type: str, limits: list[Limit], now: float
    ):
        self.device_id = device_id
        self.device_type = device_type
        self.status = ""  # empty while the check is running
        self.reason: str | None = None
        self.readings = 0
        self._limits = limits
        self._last_reading_at = now
        self._started_at = datetime.now(UTC)
        self._measurements: list[dict] = []

    def add(self, reading: Reading, *, now: float) -> None:
        if self.status:
            return
        self._last_reading_at = now
        limits = [limit for limit in self._limits if limit.parameter in reading.values]
        if not limits:
            self.fail_to_finish("the device does not send the chosen parameters")
            return
        for limit in limits:
            value = reading.values[limit.parameter]
            self.reason = self.reason or limit.violation(value)
            self._measurements.append(
                {
                    "number": len(self._measurements) + 1,
                    "parameter": limit.parameter,
                    "value": str(value),
                    "measured_at": datetime.now(UTC).isoformat(),
                }
            )
        self.readings += 1
        if self.readings == READINGS_PER_CHECK:
            self.status = "failed" if self.reason else "passed"

    def check_silence(self, *, now: float) -> None:
        if not self.status and now - self._last_reading_at > SILENCE_SECONDS:
            self.fail_to_finish(f"no data for {SILENCE_SECONDS:.0f} s")

    def fail_to_finish(self, reason: str) -> None:
        if not self.status:
            self.status, self.reason = "error", reason

    def to_session(self, *, operator_name: str) -> dict:
        """
        Returns:
            The result in the format of POST /api/v1/sessions.
        """
        return {
            "id": str(uuid4()),
            "device_id": self.device_id,
            "device_type": self.device_type,
            "operator_name": operator_name,
            "started_at": self._started_at.isoformat(),
            "finished_at": datetime.now(UTC).isoformat(),
            "status": self.status,
            "error_reason": self.reason,
            "measurements": self._measurements,
        }
