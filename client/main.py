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


class Controller(QObject):
    statisticsLoaded = pyqtSignal(list)
    statusChanged = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.worker = None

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

    @pyqtSlot(list)
    def on_statistics_loaded(self, statistics):
        self.statisticsLoaded.emit(statistics)

    @pyqtSlot(str)
    def on_error(self, message):
        self.statusChanged.emit(f"API error: {message}")

    @pyqtSlot()
    def on_finished(self):
        self.worker = None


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
