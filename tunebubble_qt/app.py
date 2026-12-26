"""Entry point: python -m tunebubble_qt  [--selftest]"""
import getpass
import sys

from PySide6.QtCore import QObject, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication

from tunebubble import __version__, update

from .config import Config
from .media import create_source
from .prefs import PreferencesDialog
from .tray import Tray, app_icon
from .window import BubbleWindow

SERVER = f"tunebubble-{getpass.getuser()}"


class Updates(QObject):
    """Hands the update check result (from a thread) to the UI thread."""
    found = Signal(str, str)

    def __init__(self, config):
        super().__init__()
        self.config = config
        self.available = None  # (version, url)
        self.found.connect(lambda v, u: setattr(self, "available", (v, u)))
        self._timer = QTimer(self, interval=update.CHECK_EVERY_SECONDS * 1000, timeout=self.check)

    def start(self):
        QTimer.singleShot(update.FIRST_CHECK_SECONDS * 1000, self.check)
        self._timer.start()

    def check(self):
        if self.config["check_updates"]:
            update.check_async(self.found.emit)

    def open_page(self):
        url = self.available[1] if self.available else update.RELEASES_PAGE
        QDesktopServices.openUrl(QUrl(url))


def _already_running():
    """Single instance: if another copy runs, ask it to show itself."""
    sock = QLocalSocket()
    sock.connectToServer(SERVER)
    if sock.waitForConnected(300):
        sock.write(b"show")
        sock.flush()
        sock.waitForBytesWritten(300)
        return True
    return False


def main():
    selftest = "--selftest" in sys.argv
    app = QApplication(sys.argv)
    app.setApplicationName("Tunebubble")
    app.setApplicationVersion(__version__)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(app_icon())

    if not selftest and _already_running():
        return 0

    config = Config()
    source = create_source(config)
    prefs = {"dialog": None}
    updates = Updates(config)

    def open_prefs():
        if prefs["dialog"] is None:
            prefs["dialog"] = PreferencesDialog(config, app.quit, updates)
            prefs["dialog"].finished.connect(lambda *_: prefs.update(dialog=None))
        prefs["dialog"].show()
        prefs["dialog"].raise_()
        prefs["dialog"].activateWindow()

    window = BubbleWindow(config, source, open_prefs)
    tray = Tray(app, window, open_prefs, updates)
    tray.set_visible(config["show_tray"])

    def on_update(version, _url):
        if prefs["dialog"] is not None:
            prefs["dialog"].show_update(version)
        if config["update_notified"] != version:  # notify once per version
            config.set("update_notified", version)
            tray.notify(f"Tunebubble {version} disponível",
                        f"Você está na versão {__version__}. Clique para baixar.")

    updates.found.connect(on_update)
    config.changed.connect(lambda key: key == "show_tray" and tray.set_visible(config["show_tray"]))

    server = QLocalServer()
    QLocalServer.removeServer(SERVER)
    server.listen(SERVER)

    def on_connection():
        conn = server.nextPendingConnection()
        conn.readyRead.connect(lambda: (conn.readAll(), window.reveal()))

    server.newConnection.connect(on_connection)

    if selftest:
        # CI smoke test: build everything, open the dialog, then quit.
        window.reveal()
        open_prefs()
        QTimer.singleShot(1500, app.quit)
        code = app.exec()
        print("selftest ok")
        return code

    source.start()
    updates.start()
    window.reveal()
    return app.exec()
