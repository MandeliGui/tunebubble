"""Entry point: python -m tunebubble_qt  [--selftest]"""
import getpass
import sys

from PySide6.QtCore import QTimer
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication

from tunebubble import __version__

from .config import Config
from .media import create_source
from .prefs import PreferencesDialog
from .tray import Tray, app_icon
from .window import BubbleWindow

SERVER = f"tunebubble-{getpass.getuser()}"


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

    def open_prefs():
        if prefs["dialog"] is None:
            prefs["dialog"] = PreferencesDialog(config, app.quit)
            prefs["dialog"].finished.connect(lambda *_: prefs.update(dialog=None))
        prefs["dialog"].show()
        prefs["dialog"].raise_()
        prefs["dialog"].activateWindow()

    window = BubbleWindow(config, source, open_prefs)
    tray = Tray(app, window, open_prefs)
    tray.set_visible(config["show_tray"])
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
    window.reveal()
    return app.exec()
