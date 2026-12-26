"""Tray icon (Windows) / menu bar icon (macOS)."""
import os
import sys

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QAction, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

_ICONS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "icons")
SYMBOLIC = os.path.join(_ICONS, "hicolor", "symbolic", "apps", "io.github.MandeliGui.Tunebubble-symbolic.svg")
APP_ICON = os.path.join(_ICONS, "io.github.MandeliGui.Tunebubble.svg")


def _render(path, color=None, size=64):
    try:
        with open(path, encoding="utf-8") as f:
            svg = f.read()
    except OSError:
        return QIcon()
    if color:
        svg = svg.replace("#2e3436", color)
    renderer = QSvgRenderer(QByteArray(svg.encode()))
    pix = QPixmap(size, size)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    renderer.render(p, QRectF(0, 0, size, size))
    p.end()
    return QIcon(pix)


def app_icon():
    return _render(APP_ICON, size=256)


class Tray:
    def __init__(self, app, window, open_prefs, updates):
        self.window = window
        self.updates = updates
        if sys.platform == "darwin":
            # Menu bar "template" icon: black, macOS recolors it for light/dark.
            icon = _render(SYMBOLIC, "#000000", 44)
            icon.setIsMask(True)
        else:
            icon = app_icon()
        self.icon = QSystemTrayIcon(icon)
        self.icon.setToolTip("Tunebubble")
        menu = QMenu()
        self.update_action = QAction("", menu, triggered=updates.open_page, visible=False)
        menu.addAction(self.update_action)
        self.update_sep = menu.addSeparator()
        self.update_sep.setVisible(False)
        self.toggle = QAction("Esconder balão", menu, triggered=window.toggle_from_tray)
        menu.addAction(self.toggle)
        menu.addSeparator()
        menu.addAction(QAction("Preferências", menu, triggered=open_prefs))
        menu.addAction(QAction("Sair", menu, triggered=app.quit))
        menu.aboutToShow.connect(self._refresh)
        self.menu = menu
        self.icon.setContextMenu(menu)
        if sys.platform != "darwin":  # macOS: any click opens the menu
            self.icon.activated.connect(self._activated)
        self.icon.messageClicked.connect(updates.open_page)

    def _activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.window.toggle_from_tray()

    def notify(self, title, body):
        if self.icon.isVisible():
            self.icon.showMessage(title, body, QSystemTrayIcon.Information, 15000)

    def _refresh(self):
        upd = self.updates.available
        self.update_action.setVisible(bool(upd))
        self.update_sep.setVisible(bool(upd))
        if upd:
            self.update_action.setText(f"⬆ Atualizar para {upd[0]}")
        self.toggle.setText("Esconder balão" if self.window.isVisible() else "Mostrar balão")

    def set_visible(self, visible):
        if visible and QSystemTrayIcon.isSystemTrayAvailable():
            self.icon.show()
        else:
            self.icon.hide()
