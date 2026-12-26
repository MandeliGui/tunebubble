"""Drawn widgets: icons are painted (no icon theme needed on Windows/macOS)."""
import math
import os

from PySide6.QtCore import QByteArray, QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFontMetricsF, QPainter, QPainterPath, QPen
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QAbstractButton, QSizePolicy, QWidget

_DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "icons")
GEAR_SVG = os.path.join(_DATA, "hicolor", "symbolic", "apps", "io.github.MandeliGui.Tunebubble.gear-symbolic.svg")


class IconButton(QAbstractButton):
    """Flat round button painting prev/play/pause/next/gear in `color`."""

    def __init__(self, kind, size=28, icon=14, parent=None):
        super().__init__(parent)
        self.kind = kind
        self.icon = icon
        self.color = QColor("white")
        self.setFixedSize(size, size)
        self.setCursor(Qt.ArrowCursor)
        self._hover = False
        self._gear = None

    def set_kind(self, kind):
        self.kind = kind
        self.update()

    def set_color(self, color):
        self.color = QColor(color)
        self._gear = None
        self.update()

    def enterEvent(self, e):
        self._hover = True
        self.update()

    def leaveEvent(self, e):
        self._hover = False
        self.update()

    def sizeHint(self):
        return self.size()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self._hover or self.isDown():
            bg = QColor(self.color)
            bg.setAlphaF(0.22 if self.isDown() else 0.12)
            p.setPen(Qt.NoPen)
            p.setBrush(bg)
            p.drawEllipse(self.rect())
        s = self.icon
        r = QRectF((self.width() - s) / 2, (self.height() - s) / 2, s, s)
        if self.kind == "gear":
            self._paint_gear(p, r)
            return
        p.setPen(Qt.NoPen)
        p.setBrush(self.color)
        path = QPainterPath()
        if self.kind == "play":
            path.moveTo(r.left() + s * 0.18, r.top())
            path.lineTo(r.right(), r.center().y())
            path.lineTo(r.left() + s * 0.18, r.bottom())
            path.closeSubpath()
        elif self.kind == "pause":
            w = s * 0.3
            path.addRoundedRect(QRectF(r.left() + s * 0.1, r.top(), w, s), 1, 1)
            path.addRoundedRect(QRectF(r.right() - s * 0.1 - w, r.top(), w, s), 1, 1)
        elif self.kind in ("next", "prev"):
            # two triangles + bar, mirrored for "prev"
            tri = s * 0.42
            pts = [(0, 0), (tri, s / 2), (0, s), (tri, 0), (2 * tri, s / 2), (tri, s)]
            bar = QRectF(2 * tri, 0, s * 0.14, s)
            if self.kind == "prev":
                pts = [(s - x, y) for x, y in pts]
                bar = QRectF(s - 2 * tri - s * 0.14, 0, s * 0.14, s)
            for i in (0, 3):
                path.moveTo(QPointF(r.left() + pts[i][0], r.top() + pts[i][1]))
                path.lineTo(QPointF(r.left() + pts[i + 1][0], r.top() + pts[i + 1][1]))
                path.lineTo(QPointF(r.left() + pts[i + 2][0], r.top() + pts[i + 2][1]))
                path.closeSubpath()
            path.addRect(bar.translated(r.topLeft()))
        p.drawPath(path)

    def _paint_gear(self, p, r):
        if self._gear is None:
            try:
                with open(GEAR_SVG, encoding="utf-8") as f:
                    svg = f.read().replace("#2e3436", self.color.name())
                self._gear = QSvgRenderer(QByteArray(svg.encode()))
            except OSError:
                self._gear = QSvgRenderer()
        p.setOpacity(self.color.alphaF())
        self._gear.render(p, r)


class Marquee(QWidget):
    """Text that scrolls once if it doesn't fit, rests at the start, and
    scrolls again on hover (same behaviour as the Linux version)."""

    clicked = Signal()
    GAP, SPEED, DELAY = 48, 32, 2500

    def __init__(self, parent=None):
        super().__init__(parent)
        self.text = ""
        self.color = QColor("white")
        self.offset = 0.0
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self._anim = QTimer(self, interval=16, timeout=self._step)
        self._delay = QTimer(self, singleShot=True, timeout=self.play)

    def set_text(self, text):
        if text == self.text:
            return
        self.text = text
        self.stop()
        self._delay.start(self.DELAY)
        self.update()

    def set_color(self, color):
        self.color = QColor(color)
        self.update()

    def sizeHint(self):
        return QSize(100, int(QFontMetricsF(self.font()).height()) + 2)

    def _text_width(self):
        return QFontMetricsF(self.font()).horizontalAdvance(self.text)

    def play(self):
        if not self._anim.isActive() and self._text_width() > self.contentsRect().width():
            self.offset = 0.0
            self._anim.start()

    def stop(self):
        self._anim.stop()
        self.offset = 0.0
        self.update()

    def _step(self):
        self.offset += self.SPEED * self._anim.interval() / 1000
        if self.offset >= self._text_width() + self.GAP:
            self.stop()
        self.update()

    def enterEvent(self, _e):
        self.play()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.TextAntialiasing)
        p.setPen(self.color)
        p.setClipRect(self.contentsRect())  # keep clear of the settings gear
        fm = QFontMetricsF(self.font())
        y = (self.height() + fm.ascent() - fm.descent()) / 2
        if not self._anim.isActive():
            p.drawText(QPointF(0, y), fm.elidedText(self.text, Qt.ElideRight, self.contentsRect().width()))
            return
        x = -self.offset
        p.drawText(QPointF(x, y), self.text)
        p.drawText(QPointF(x + self._text_width() + self.GAP, y), self.text)


class Visualizer(QWidget):
    BARS = 28

    def __init__(self, parent=None):
        super().__init__(parent)
        self.color = QColor("#e5303a")
        self.target = [0.0] * self.BARS
        self.shown = [0.0] * self.BARS
        self.setFixedHeight(26)
        self._anim = QTimer(self, interval=33, timeout=self._step)

    def set_color(self, color):
        self.color = QColor(color)

    def set_levels(self, levels):
        self.target = list(levels)[: self.BARS] + [0.0] * max(0, self.BARS - len(levels))
        if not self._anim.isActive():
            self._anim.start()

    def clear(self):
        self.set_levels([])

    def _step(self):
        moving = False
        for i, t in enumerate(self.target):
            s = self.shown[i]
            s = t if t > s else max(t, s - 0.045)
            self.shown[i] = s
            moving = moving or s > 0.001
        self.update()
        if not moving and not any(self.target):
            self._anim.stop()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        n, gap = self.BARS, 3
        w = max(1.0, (self.width() - gap * (n - 1)) / n)
        for i, level in enumerate(self.shown):
            h = max(2.0, level * self.height())
            c = QColor(self.color)
            c.setAlphaF(self.color.alphaF() * (0.55 + 0.45 * level))
            p.setBrush(c)
            p.drawRoundedRect(QRectF(i * (w + gap), self.height() - h, w, h), min(w / 2, 2), min(w / 2, 2))


class Progress(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.fraction = 0.0
        self.track_color = QColor(255, 255, 255, 50)
        self.fill_color = QColor("#e5303a")
        self.setFixedHeight(3)

    def set_fraction(self, f):
        self.fraction = max(0.0, min(1.0, f))
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        r = QRectF(self.rect())
        p.setBrush(self.track_color)
        p.drawRoundedRect(r, 1.5, 1.5)
        p.setBrush(self.fill_color)
        p.drawRoundedRect(QRectF(r.left(), r.top(), r.width() * self.fraction, r.height()), 1.5, 1.5)
