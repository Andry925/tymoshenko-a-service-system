import logging
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from client.api_client import ApiClient
from client.device_hub import ADDRESS, DeviceHub
from client.outbox import Outbox
from client.session_viewmodel import SessionViewModel
from client.statistics_controller import Controller

PROJECT_ROOT = Path(__file__).resolve().parents[1]
QML_FILE = Path(__file__).parent / "qml" / "Main.qml"

logger = logging.getLogger(__name__)


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(PROJECT_ROOT / "station.log", encoding="utf-8"),
        ],
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)


def main() -> int:
    configure_logging()
    QQuickStyle.setStyle("Fusion")
    app = QGuiApplication(sys.argv)
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)

    controller = Controller()
    session = SessionViewModel(
        api=ApiClient(),
        outbox=Outbox(PROJECT_ROOT / "outbox"),
    )
    try:
        hub = DeviceHub(session.receive)
    except OSError as exc:  # usually another copy is already running
        logger.error("Cannot listen on %s:%s: %s", *ADDRESS, exc)
        return 1
    app.aboutToQuit.connect(hub.stop)
    app.aboutToQuit.connect(session.shutdown)
    app.aboutToQuit.connect(controller.shutdown)

    engine = QQmlApplicationEngine()
    engine.setInitialProperties({"controller": controller, "session": session})
    engine.load(QML_FILE)
    if not engine.rootObjects():
        return 1

    hub.start()
    session.start_timers()
    exit_code = app.exec()
    # QML must go before the Python objects it is bound to.
    del engine
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
