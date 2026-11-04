import sys
from pathlib import Path

import httpx
from PyQt5.QtCore import QObject, QThread, QUrl, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtQml import QQmlApplicationEngine

from api_client import ApiClient


class StatisticsWorker(QThread):
    loaded = pyqtSignal(list)
    failed = pyqtSignal(str)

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
    created = pyqtSignal()
    failed = pyqtSignal(str)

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
    deleted = pyqtSignal()
    failed = pyqtSignal(str)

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
    statisticsLoaded = pyqtSignal(list)
    statusChanged = pyqtSignal(str)
    resultCreated = pyqtSignal()
    resultDeleted = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.worker = None
        self.create_worker = None
        self.delete_worker = None

    @pyqtSlot(str, str, str, str)
    def load_statistics(
        self,
        operator: str,
        device_type: str,
        date_from: str,
        date_to: str,
    ):
        if self.worker is not None:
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

    @pyqtSlot(str, str, str, bool)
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

    @pyqtSlot(int)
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

    @pyqtSlot(list)
    def on_statistics_loaded(self, statistics):
        self.statisticsLoaded.emit(statistics)

    @pyqtSlot()
    def on_result_created(self):
        self.resultCreated.emit()

    @pyqtSlot()
    def on_result_deleted(self):
        self.resultDeleted.emit()

    @pyqtSlot(str)
    def on_error(self, message):
        self.statusChanged.emit(f"API error: {message}")

    @pyqtSlot()
    def on_finished(self):
        self.worker = None

    @pyqtSlot()
    def on_create_finished(self):
        self.create_worker = None

    @pyqtSlot()
    def on_delete_finished(self):
        self.delete_worker = None


def main():
    app = QGuiApplication(sys.argv)
    engine = QQmlApplicationEngine()
    controller = Controller()

    engine.rootContext().setContextProperty("controller", controller)

    qml_file = Path(__file__).parent / "qml" / "Main.qml"
    engine.load(QUrl.fromLocalFile(str(qml_file)))

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
