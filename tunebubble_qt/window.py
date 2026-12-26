"""The floating bubble (Qt)."""
import sys
import threading
import urllib.request

from PySide6.QtCore import QPoint, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel,
                               QVBoxLayout, QWidget)

from . import audio
from .widgets import IconButton, Marquee, Progress, Visualizer

SHADOW = 8  # transparent margin around the card for the drop shadow


class ArtLabel(QLabel):
    clicked = Signal()

    def __init__(self):
        super().__init__()
        self.radius = 10
        self.image = None

    def set_image(self, image):
        self.image = image
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit()

    def paintEvent(self, _e):
        if self.image is None or self.image.isNull():
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), self.radius, self.radius)
        p.setClipPath(path)
        # cover-fit
        img = self.image.scaled(self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        x = (img.width() - self.width()) // 2
        y = (img.height() - self.height()) // 2
        p.drawImage(0, 0, img, x, y, self.width(), self.height())


class BubbleWindow(QWidget):
    art_loaded = Signal(int, QImage)

    def __init__(self, config, source, open_prefs):
        super().__init__()
        self.config = config
        self.source = source
        self.open_prefs = open_prefs
        self.track = None
        self.user_hidden = False
        self._art_token = 0
        self._art_ref = None
        self._restored = False

        self.setWindowTitle("Tunebubble")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_MacAlwaysShowToolWindow)  # don't hide when inactive (macOS)
        self._apply_flags()

        self._build()
        self.spectrum = audio.Spectrum()
        self.spectrum.levels.connect(self.visualizer.set_levels)
        self.art_loaded.connect(self._on_art_loaded)

        self._hide_timer = QTimer(self, singleShot=True, interval=2500, timeout=self._hide_now)
        self._save_timer = QTimer(self, singleShot=True, interval=500, timeout=self._save_position)
        self._tick = QTimer(self, interval=500, timeout=self._update_progress)
        self._tick.start()

        config.changed.connect(self._on_config_changed)
        source.changed.connect(self._show_track)
        self._apply_style()

    # --- layout ----------------------------------------------------------
    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(SHADOW, SHADOW, SHADOW, SHADOW)
        self.card = QFrame()
        self.card.setObjectName("card")
        shadow = QGraphicsDropShadowEffect(blurRadius=16, offset=QPoint(0, 2), color=QColor(0, 0, 0, 90))
        self.card.setGraphicsEffect(shadow)
        outer.addWidget(self.card)

        self.art = ArtLabel()
        self.art.clicked.connect(self.source.raise_player)
        self.title = Marquee()
        f = QFont(self.font())
        f.setBold(True)
        f.setPointSizeF(f.pointSizeF() * 1.05)
        self.title.setFont(f)
        self.title.clicked.connect(self.source.raise_player)
        self.artist = QLabel()
        self.artist.setTextFormat(Qt.PlainText)

        self.prev_btn = IconButton("prev")
        self.play_btn = IconButton("play")
        self.next_btn = IconButton("next")
        self.prev_btn.clicked.connect(self.source.previous)
        self.play_btn.clicked.connect(self.source.play_pause)
        self.next_btn.clicked.connect(self.source.next)
        self.controls = QWidget()
        cl = QHBoxLayout(self.controls)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(2)
        for b in (self.prev_btn, self.play_btn, self.next_btn):
            cl.addWidget(b)
        cl.addStretch(1)

        text = QVBoxLayout()
        text.setSpacing(2)
        text.addStretch(1)
        text.addWidget(self.title)
        text.addWidget(self.artist)
        text.addWidget(self.controls)
        text.addStretch(1)

        row = QHBoxLayout()
        row.setSpacing(12)
        row.addWidget(self.art, 0, Qt.AlignVCenter)
        row.addLayout(text, 1)

        self.visualizer = Visualizer()
        self.progress = Progress()

        lay = QVBoxLayout(self.card)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(8)
        lay.addLayout(row)
        lay.addWidget(self.visualizer)
        lay.addWidget(self.progress)

        self.gear = IconButton("gear", size=18, icon=12, parent=self.card)
        self.gear.setToolTip("Preferências")
        self.gear.clicked.connect(self.open_prefs)
        self.title.setContentsMargins(0, 0, 18, 0)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.gear.move(self.card.width() - self.gear.width() - 10, 10)

    # --- window behaviour --------------------------------------------------
    def _apply_flags(self):
        flags = Qt.FramelessWindowHint | Qt.Tool
        if self.config["keep_above"]:
            flags |= Qt.WindowStaysOnTopHint
        visible = self.isVisible()
        self.setWindowFlags(flags)
        if visible:
            self.show()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.windowHandle():
            self.windowHandle().startSystemMove()  # drag anywhere to move

    def moveEvent(self, e):
        super().moveEvent(e)
        if self._restored:
            self._save_timer.start()

    def _save_position(self):
        if self.isVisible():
            self.config.set_many(pos_x=self.x(), pos_y=self.y())

    def _restore_position(self):
        x, y = self.config["pos_x"], self.config["pos_y"]
        screen = self.screen().availableVirtualGeometry() if self.screen() else None
        if x is not None and y is not None and screen is not None:
            x = max(screen.left(), min(int(x), screen.right() - self.width()))
            y = max(screen.top(), min(int(y), screen.bottom() - self.height()))
            self.move(x, y)
        elif screen is not None:  # first run: top-right corner
            self.move(screen.right() - self.width() - 24, screen.top() + 48)
        self._restored = True

    def showEvent(self, e):
        super().showEvent(e)
        if not self._restored:
            QTimer.singleShot(0, self._restore_position)
        self._sync_audio()

    def reveal(self):
        self.user_hidden = False
        if self.source.current is not None:
            self._show_track(self.source.current)
        elif self.track is None:
            self._show_placeholder()
        self.show()
        self.raise_()

    def toggle_from_tray(self):
        if self.isVisible():
            self.user_hidden = True
            self._save_position()
            self.hide()
            self._sync_audio()
        else:
            self.reveal()

    # --- state -----------------------------------------------------------
    def _show_placeholder(self):
        self.title.set_text("Nada tocando")
        self.artist.setText("Dê play no YouTube Music")
        self._set_art(None)
        self._update_visibility()

    def _show_track(self, track):
        if track is None:
            if not self._hide_timer.isActive():
                self._hide_timer.start()
            return
        self._hide_timer.stop()
        self.track = track
        self._update_visibility()
        self.title.set_text(track.title)
        self.artist.setText(track.artist)
        self.artist.setVisible(bool(track.artist))
        self.play_btn.set_kind("pause" if track.playing else "play")
        ref = (track.title, track.art_url, len(track.art))
        if ref != self._art_ref:
            self._art_ref = ref
            self._load_art(track)
        if not self.isVisible() and not self.user_hidden:
            self.show()
        self._sync_audio()

    def _hide_now(self):
        self._save_position()
        self.track = None
        self.hide()
        self._sync_audio()

    def _update_visibility(self):
        has = self.track is not None
        self.controls.setVisible(has and self.config["show_controls"])
        self.progress.setVisible(has and self.config["show_progress"])
        self.art.setVisible(has and self.config["show_art"])
        self.visualizer.setVisible(has and self.config["show_visualizer"] and audio.available())
        self.adjustSize()

    def _sync_audio(self):
        run = (self.config["show_visualizer"] and self.isVisible()
               and self.track is not None and self.track.playing)
        if run:
            self.spectrum.start()
        else:
            self.spectrum.stop()
            self.visualizer.clear()

    def _update_progress(self):
        t = self.source.current
        if t is not None and t.length and self.progress.isVisible():
            pos = t.position_now()
            if pos is not None:
                self.progress.set_fraction(pos / t.length)

    # --- cover art ---------------------------------------------------------
    def _set_art(self, image):
        self.art.set_image(image)

    def _load_art(self, track):
        self._art_token += 1
        token = self._art_token
        if track.art:
            img = QImage.fromData(track.art)
            self._set_art(img if not img.isNull() else None)
            return
        url = track.art_url
        if not url:
            self._set_art(None)
            return
        if url.startswith("file://"):
            path = url[7:]
            if sys.platform == "win32" and path.startswith("/"):
                path = path[1:]
            self._set_art(QImage(urllib.request.url2pathname(path)))
            return

        def fetch():
            try:
                with urllib.request.urlopen(url, timeout=8) as resp:
                    data = resp.read(5_000_000)
            except Exception:
                return
            self.art_loaded.emit(token, QImage.fromData(data))

        threading.Thread(target=fetch, daemon=True).start()

    def _on_art_loaded(self, token, image):
        if token == self._art_token:
            self._set_art(image if not image.isNull() else None)

    # --- appearance ------------------------------------------------------
    def _on_config_changed(self, key):
        if key in ("pos_x", "pos_y"):
            return
        if key == "keep_above":
            self._apply_flags()
        if key in ("source", "hide_when_paused"):
            return
        self._apply_style()
        self._sync_audio()

    def _apply_style(self):
        c = self.config
        fg, bg, accent = c.color("fg_color"), c.color("bg_color"), c.color("accent_color")
        radius = int(c["corner_radius"])
        self.setWindowOpacity(max(10, min(100, int(c["opacity"]))) / 100)
        self.card.setStyleSheet(
            f"#card {{ background-color: rgba({bg.red()},{bg.green()},{bg.blue()},{bg.alpha()});"
            f" border-radius: {radius}px; }}")
        size = int(c["art_size"])
        self.art.setFixedSize(size, size)
        self.art.radius = max(0, radius - 8)
        self.title.set_color(fg)
        artist_color = QColor(fg)
        artist_color.setAlphaF(fg.alphaF() * 0.75)
        self.artist.setStyleSheet(f"color: {artist_color.name(QColor.HexArgb)};")
        for b in (self.prev_btn, self.play_btn, self.next_btn, self.gear):
            b.set_color(fg)
        self.visualizer.set_color(accent)
        self.progress.fill_color = accent
        track_color = QColor(fg)
        track_color.setAlphaF(0.2)
        self.progress.track_color = track_color
        self.setFixedWidth(int(c["width"]) + 2 * SHADOW)
        self._update_visibility()
