import httpx
from PySide6.QtCore import QObject, QThread, Signal, Slot

from client.api_client import ApiClient


class StatisticsWorker(QThread):
    loaded = Signal(list)
    failed = Signal(str)

    def __init__(self, params: dict[str, str]):
        super().__init__()
        self.params = params

    def run(self):
        try:
            statistics = ApiClient().get_statistics(self.params)
            self.loaded.emit(statistics)
        except httpx.HTTPError as exc:
            self.failed.emit(str(exc))


class CreateResultWorker(QThread):
    created = Signal()
    failed = Signal(str)

    def __init__(self, data: dict):
        super().__init__()
        self.data = data

    def run(self):
        try:
            ApiClient().create_test_result(self.data)
            self.created.emit()
        except httpx.HTTPError as exc:
            self.failed.emit(str(exc))


class DeleteResultWorker(QThread):
    deleted = Signal()
    failed = Signal(str)

    def __init__(self, record_id: int):
        super().__init__()
        self.record_id = record_id

    def run(self):
        try:
            ApiClient().delete_test_result(self.record_id)
            self.deleted.emit()
        except httpx.HTTPError as exc:
            self.failed.emit(str(exc))


class Controller(QObject):
    statisticsLoaded = Signal(list)
    statusChanged = Signal(str)
    resultCreated = Signal()
    resultDeleted = Signal()

    def __init__(self):
        super().__init__()
        self.worker = None
        self.next_filters = None
        self.create_worker = None
        self.delete_worker = None

    @Slot(str, str, str, str)
    def load_statistics(
        self,
        operator: str,
        device_type: str,
        date_from: str,
        date_to: str,
    ):
        if self.worker is not None:
            # New results arrived during a request: load once more after it.
            self.next_filters = (operator, device_type, date_from, date_to)
            return

        params = {
            "operator": operator,
            "device_type": device_type,
            "date_from": date_from,
            "date_to": date_to,
        }
        params = {key: value for key, value in params.items() if value}

        self.statusChanged.emit("Loading statistics...")

        self.worker = StatisticsWorker(params)
        self.worker.loaded.connect(self.on_statistics_loaded)
        self.worker.failed.connect(self.on_error)
        self.worker.finished.connect(self.worker.deleteLater)
        self.worker.finished.connect(self.on_finished)
        self.worker.start()

    @Slot(str, str, str, bool)
    def add_test_result(
        self,
        device_type: str,
        operator_name: str,
        tested_at: str,
        passed: bool,
    ):
        if self.create_worker is not None:
            return

        data = {
            "device_type": device_type,
            "operator_name": operator_name,
            "tested_at": tested_at,
            "passed": passed,
        }

        self.statusChanged.emit("Saving...")

        self.create_worker = CreateResultWorker(data)
        self.create_worker.created.connect(self.on_result_created)
        self.create_worker.failed.connect(self.on_error)
        self.create_worker.finished.connect(self.create_worker.deleteLater)
        self.create_worker.finished.connect(self.on_create_finished)
        self.create_worker.start()

    @Slot(int)
    def delete_test_result(self, record_id: int):
        if self.delete_worker is not None:
            return

        self.statusChanged.emit("Deleting...")

        self.delete_worker = DeleteResultWorker(record_id)
        self.delete_worker.deleted.connect(self.on_result_deleted)
        self.delete_worker.failed.connect(self.on_error)
        self.delete_worker.finished.connect(self.delete_worker.deleteLater)
        self.delete_worker.finished.connect(self.on_delete_finished)
        self.delete_worker.start()

    @Slot(list)
    def on_statistics_loaded(self, statistics):
        self.statisticsLoaded.emit(statistics)

    @Slot()
    def on_result_created(self):
        self.resultCreated.emit()

    @Slot()
    def on_result_deleted(self):
        self.resultDeleted.emit()

    @Slot(str)
    def on_error(self, message):
        self.statusChanged.emit(f"API error: {message}")

    @Slot()
    def on_finished(self):
        self.worker.wait()
        self.worker = None
        if self.next_filters is not None:
            filters, self.next_filters = self.next_filters, None
            self.load_statistics(*filters)

    @Slot()
    def on_create_finished(self):
        self.create_worker.wait()
        self.create_worker = None

    @Slot()
    def on_delete_finished(self):
        self.delete_worker.wait()
        self.delete_worker = None

    def shutdown(self):
        for worker in (self.worker, self.create_worker, self.delete_worker):
            if worker is not None:
                worker.wait()
