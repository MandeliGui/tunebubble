"""Preferences dialog (same options as the Linux version)."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDialog, QFormLayout,
                               QGroupBox, QHBoxLayout, QLabel, QPushButton, QSlider,
                               QSpinBox, QVBoxLayout, QWidget)

from . import audio
from .config import color_to_string


class PreferencesDialog(QDialog):
    def __init__(self, config, quit_app, updates, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("Preferências")
        self.setMinimumWidth(420)
        root = QVBoxLayout(self)

        look = QGroupBox("Aparência")
        form = QFormLayout(look)
        form.addRow("Opacidade da janela", self._slider("opacity", 10, 100))
        form.addRow("Cor de fundo", self._color("bg_color"))
        form.addRow("Cor do texto", self._color("fg_color"))
        form.addRow("Cor de destaque", self._color("accent_color"))
        form.addRow("Arredondamento", self._spin("corner_radius", 0, 40))
        form.addRow("Largura", self._spin("width", 220, 640, 10))
        form.addRow("Tamanho da capa", self._spin("art_size", 32, 160, 4))
        form.addRow(self._check("Mostrar capa", "show_art"))
        form.addRow(self._check("Mostrar botões", "show_controls"))
        form.addRow(self._check("Mostrar progresso", "show_progress"))
        viz = self._check("Visualizador de áudio (barras que dançam com a música)", "show_visualizer")
        if not audio.available():
            viz.setEnabled(False)
            viz.setText("Visualizador de áudio (indisponível neste sistema)")
        form.addRow(viz)
        root.addWidget(look)

        behavior = QGroupBox("Comportamento")
        form = QFormLayout(behavior)
        form.addRow(self._check("Sempre por cima", "keep_above"))
        form.addRow(self._check("Esconder quando pausado", "hide_when_paused"))
        form.addRow(self._check("Ícone na bandeja / barra de menus", "show_tray"))
        combo = QComboBox()
        options = [("ytmusic", "Só YouTube Music"), ("any", "Qualquer player")]
        for _, label in options:
            combo.addItem(label)
        keys = [k for k, _ in options]
        combo.setCurrentIndex(keys.index(config["source"]) if config["source"] in keys else 0)
        combo.currentIndexChanged.connect(lambda i: config.set("source", keys[i]))
        form.addRow("Mostrar música de", combo)
        root.addWidget(behavior)

        from tunebubble import __version__
        upd_box = QGroupBox("Atualizações")
        form = QFormLayout(upd_box)
        row = QHBoxLayout()
        self.version_label = QLabel(f"Versão {__version__}: você está na mais recente")
        self.update_btn = QPushButton("Baixar")
        self.update_btn.clicked.connect(updates.open_page)
        self.update_btn.setVisible(False)
        row.addWidget(self.version_label, 1)
        row.addWidget(self.update_btn)
        form.addRow(row)
        form.addRow(self._check("Verificar atualizações (consulta o GitHub ao abrir e 1x por dia)",
                                "check_updates"))
        root.addWidget(upd_box)
        if updates.available:
            self.show_update(updates.available[0])

        quit_row = QHBoxLayout()
        quit_row.addWidget(QLabel("Fechar o Tunebubble"))
        quit_row.addStretch(1)
        quit_btn = QPushButton("Sair")
        quit_btn.setStyleSheet("QPushButton { background: #c01c28; color: white; padding: 4px 14px; border-radius: 4px; }")
        quit_btn.clicked.connect(quit_app)
        quit_row.addWidget(quit_btn)
        root.addLayout(quit_row)

    def show_update(self, version):
        from tunebubble import __version__
        self.version_label.setText(f"Versão {__version__}: nova versão {version} disponível")
        self.update_btn.setVisible(True)

    def _check(self, label, key):
        box = QCheckBox(label)
        box.setChecked(bool(self.config[key]))
        box.toggled.connect(lambda v: self.config.set(key, v))
        return box

    def _spin(self, key, lo, hi, step=1):
        spin = QSpinBox()
        spin.setRange(lo, hi)
        spin.setSingleStep(step)
        spin.setValue(int(self.config[key]))
        spin.valueChanged.connect(lambda v: self.config.set(key, v))
        return spin

    def _slider(self, key, lo, hi):
        box = QWidget()
        lay = QHBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        label = QLabel(f"{self.config[key]}%")
        label.setMinimumWidth(40)
        slider = QSlider(Qt.Horizontal)
        slider.setRange(lo, hi)
        slider.setValue(int(self.config[key]))

        def changed(v):
            label.setText(f"{v}%")
            self.config.set(key, v)

        slider.valueChanged.connect(changed)
        lay.addWidget(label)
        lay.addWidget(slider, 1)
        return box

    def _color(self, key):
        button = QPushButton()
        button.setFixedSize(44, 26)

        def paint():
            c = self.config.color(key)
            button.setStyleSheet(
                f"QPushButton {{ background: rgba({c.red()},{c.green()},{c.blue()},{c.alpha()});"
                " border: 1px solid #777; border-radius: 4px; }")

        def pick():
            color = QColorDialog.getColor(self.config.color(key), self, "Escolha uma cor",
                                          QColorDialog.ShowAlphaChannel)
            if color.isValid():
                self.config.set(key, color_to_string(color))
                paint()

        paint()
        button.clicked.connect(pick)
        return button
