import logging
import time
from collections import Counter
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor

import httpx
from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from client.api_client import ApiClient
from client.device_check import SILENCE_SECONDS, DeviceCheck, Limit, parse_limit
from client.device_hub import Reading
from client.outbox import Outbox

SYNC_INTERVAL_MS = 3000
TICK_INTERVAL_MS = 500

logger = logging.getLogger(__name__)


class SessionViewModel(QObject):
    """State of the session screen.

    Readings and answers of the service arrive in background threads. Those threads
    only emit a signal, and Qt runs the connected slot in the interface thread.
    """

    deviceIdsChanged = Signal()
    devicesChanged = Signal()
    parametersChanged = Signal()
    runningChanged = Signal()
    messageChanged = Signal()
    serviceOnlineChanged = Signal()
    queueSizeChanged = Signal()
    sessionsChanged = Signal()

    _received = Signal(object)
    _saved = Signal(str)
    _synced = Signal(bool, list)

    def __init__(self, *, api: ApiClient, outbox: Outbox):
        super().__init__()
        self._api = api
        self._outbox = outbox
        self._syncing = False
        self._pool = ThreadPoolExecutor(max_workers=2)

        self._last_readings: dict[str, tuple[Reading, float]] = {}
        self._selected: set[str] = set()
        self._limits: dict[tuple[str, str], str] = {}
        self._checks: dict[str, DeviceCheck] = {}
        self._unsaved: set[str] = set()
        self._operator_name = ""

        self._device_ids: list[str] = []
        self._devices: dict[str, dict] = {}
        self._parameters: list[str] = []
        self._running = False
        self._message = "Select devices and fill in at least one limit"
        self._service_online = False
        self._queue_size = len(outbox.pending())
        self._sessions: list[dict] = []

        self._received.connect(self._on_reading)
        self._saved.connect(self._on_saved)
        self._synced.connect(self._on_synced)

        self._sync_timer = QTimer(self)
        self._sync_timer.timeout.connect(self.sync)
        self._tick_timer = QTimer(self)
        self._tick_timer.timeout.connect(self._tick)

    # A separate list of ids: rows of the table are not recreated on every reading.
    @Property(list, notify=deviceIdsChanged)
    def deviceIds(self) -> list[str]:
        return self._device_ids

    @Property("QVariantMap", notify=devicesChanged)
    def devices(self) -> dict[str, dict]:
        return self._devices

    @Property(list, notify=parametersChanged)
    def parameters(self) -> list[str]:
        return self._parameters

    @Property(bool, notify=runningChanged)
    def running(self) -> bool:
        return self._running

    @Property(str, notify=messageChanged)
    def message(self) -> str:
        return self._message

    @Property(bool, notify=serviceOnlineChanged)
    def serviceOnline(self) -> bool:
        return self._service_online

    @Property(int, notify=queueSizeChanged)
    def queueSize(self) -> int:
        return self._queue_size

    @Property(list, notify=sessionsChanged)
    def sessions(self) -> list[dict]:
        return self._sessions

    def start_timers(self) -> None:
        self._sync_timer.start(SYNC_INTERVAL_MS)
        self._tick_timer.start(TICK_INTERVAL_MS)
        self.sync()

    def receive(self, reading: Reading) -> None:
        """Safe to call from any thread."""
        self._received.emit(reading)

    @Slot(str, bool)
    def selectDevice(self, device_id: str, selected: bool) -> None:
        if selected:
            self._selected.add(device_id)
        else:
            self._selected.discard(device_id)
        self._refresh_devices()

    @Slot(str, str, str)
    def setLimit(self, parameter: str, bound: str, text: str) -> None:
        self._limits[parameter, bound] = text

    @Slot(str, str, result=str)
    def limit(self, parameter: str, bound: str) -> str:
        return self._limits.get((parameter, bound), "")

    @Slot(str)
    def start(self, operator_name: str) -> None:
        if self._running:
            return
        try:
            limits = self._parse_limits()
        except ValueError as exc:
            self._update("message", str(exc))
            return
        if not operator_name.strip() or not self._selected or not limits:
            self._update(
                "message", "Enter an operator, select devices and fill in a limit"
            )
            return

        self._operator_name = operator_name.strip()
        self._checks = {
            device_id: DeviceCheck(
                device_id=device_id,
                device_type=self._last_readings[device_id][0].device_type,
                limits=limits,
                now=time.monotonic(),
            )
            for device_id in self._selected
        }
        self._unsaved = set(self._checks)
        self._update("message", "Checking...")
        self._update("running", True)
        self._refresh_devices()

    @Slot()
    def stop(self) -> None:
        for check in self._checks.values():
            check.fail_to_finish("stopped by the operator")
        self._save_finished()

    @Slot()
    def sync(self) -> None:
        if self._syncing:
            return
        self._syncing = True
        self._submit(self._exchange)

    @Slot()
    def shutdown(self) -> None:
        self._sync_timer.stop()
        self._tick_timer.stop()
        self.stop()
        # Waits for the files, so an interrupted check still reaches the queue.
        self._pool.shutdown()

    # Background threads

    def _save(self, sessions: list[dict]) -> None:
        error = "Internal error, see station.log"
        try:
            for session in sessions:
                self._outbox.add(session)
            error = ""
        except OSError as exc:
            error = f"Result not saved: {exc}"
            logger.error(error)
        finally:
            self._saved.emit(error)

    def _exchange(self) -> None:
        online, sessions = False, []
        try:
            self._outbox.send_all(self._api.create_session)
            sessions = self._api.get_sessions()
            online = True
        except httpx.HTTPError as exc:
            logger.debug("Service is unavailable: %s", exc)
        finally:
            self._synced.emit(online, sessions)

    def _submit(self, work: Callable[..., None], *args: object) -> None:
        self._pool.submit(work, *args).add_done_callback(log_unexpected_error)

    # Interface thread

    @Slot(object)
    def _on_reading(self, reading: Reading) -> None:
        now = time.monotonic()
        self._last_readings[reading.device_id] = (reading, now)
        if check := self._checks.get(reading.device_id):
            check.add(reading, now=now)
            self._save_finished()
        self._refresh_devices()

    @Slot()
    def _tick(self) -> None:
        for check in self._checks.values():
            check.check_silence(now=time.monotonic())
        self._save_finished()
        self._refresh_devices()

    def _save_finished(self) -> None:
        finished = [
            self._checks[device_id]
            for device_id in sorted(self._unsaved)
            if self._checks[device_id].status
        ]
        if not finished:
            return
        for check in finished:
            self._unsaved.discard(check.device_id)
            logger.info("%s %s: %s", check.device_id, check.status, check.reason or "")
        self._submit(
            self._save,
            [check.to_session(operator_name=self._operator_name) for check in finished],
        )
        if not self._unsaved:
            counts = Counter(check.status for check in self._checks.values())
            summary = ", ".join(
                f"{counts[name]} {name}"
                for name in ("passed", "failed", "error")
                if counts[name]
            )
            self._update("message", f"Finished: {summary}")
            self._update("running", False)
        self._refresh_devices()

    @Slot(str)
    def _on_saved(self, error: str) -> None:
        if error:
            self._update("message", error)
        self._update_queue_size()
        self.sync()

    @Slot(bool, list)
    def _on_synced(self, online: bool, sessions: list[dict]) -> None:
        self._syncing = False
        if online != self._service_online:
            logger.info("Service is %s", "online" if online else "offline")
        self._update("service_online", online, self.serviceOnlineChanged)
        self._update_queue_size()
        if online:
            self._update("sessions", sessions)

    def _parse_limits(self) -> list[Limit]:
        limits = [
            parse_limit(name, self.limit(name, "min"), self.limit(name, "max"))
            for name in self._parameters
        ]
        return [limit for limit in limits if limit]

    def _refresh_devices(self) -> None:
        now = time.monotonic()
        devices = {}
        parameters: dict[str, None] = {}
        for device_id, (reading, seen_at) in sorted(self._last_readings.items()):
            check = self._checks.get(device_id)
            devices[device_id] = {
                "type": reading.device_type,
                "online": now - seen_at <= SILENCE_SECONDS,
                "selected": device_id in self._selected,
                "values": ", ".join(
                    f"{name} {value:.1f}" for name, value in reading.values.items()
                ),
                "readings": check.readings if check else 0,
                "status": check.status if check else "",
                "checking": bool(check and not check.status),
            }
            if device_id in self._selected:
                parameters |= dict.fromkeys(reading.values)
        # Data first: QML reads it as soon as a new row appears.
        self._update("devices", devices)
        self._update("device_ids", list(devices), self.deviceIdsChanged)
        self._update("parameters", list(parameters))

    def _update_queue_size(self) -> None:
        size = len(self._outbox.pending())
        self._update("queue_size", size, self.queueSizeChanged)

    def _update(self, name: str, value: object, signal=None) -> None:
        # Without this check the lists would be rebuilt on every timer tick.
        if getattr(self, f"_{name}") == value:
            return
        setattr(self, f"_{name}", value)
        (signal or getattr(self, f"{name}Changed")).emit()


def log_unexpected_error(future: Future) -> None:
    if error := future.exception():
        logger.error("Background work failed", exc_info=error)
