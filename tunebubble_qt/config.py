"""Settings, same keys and JSON format as the Linux (GTK) version."""
import json
import os
import re
import sys

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QColor

DEFAULTS = {
    "opacity": 100,
    "pos_x": None,
    "pos_y": None,
    "bg_color": "rgba(24,24,28,0.88)",
    "fg_color": "rgba(255,255,255,1)",
    "accent_color": "rgba(255,64,64,1)",
    "corner_radius": 18,
    "art_size": 64,
    "width": 340,
    "show_art": True,
    "show_progress": True,
    "show_controls": True,
    "show_visualizer": False,
    "show_tray": True,
    "check_updates": True,
    "update_notified": "",  # last version we notified about
    "keep_above": True,
    "hide_when_paused": False,
    "source": "ytmusic",
}


def config_dir():
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~\\AppData\\Roaming")
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "tunebubble")


def parse_color(text, fallback="#ffffff"):
    """Accepts rgba(r,g,b,a), rgb(r,g,b) (as written by GTK) or #hex."""
    m = re.fullmatch(r"\s*rgba?\(([^)]*)\)\s*", text or "")
    if m:
        parts = [p.strip() for p in m.group(1).split(",")]
        try:
            r, g, b = (int(float(v)) for v in parts[:3])
            a = float(parts[3]) if len(parts) > 3 else 1.0
            return QColor(r, g, b, int(round(a * 255)))
        except (ValueError, IndexError):
            pass
    color = QColor(text or "")
    return color if color.isValid() else QColor(fallback)


def color_to_string(color):
    return f"rgba({color.red()},{color.green()},{color.blue()},{round(color.alphaF(), 3)})"


class Config(QObject):
    changed = Signal(str)

    def __init__(self):
        super().__init__()
        self._data = dict(DEFAULTS)
        try:
            with open(self.path, encoding="utf-8") as f:
                stored = json.load(f)
            self._data.update({k: v for k, v in stored.items() if k in DEFAULTS})
        except (OSError, ValueError):
            pass

    @property
    def path(self):
        return os.path.join(config_dir(), "settings.json")

    def __getitem__(self, key):
        return self._data[key]

    def color(self, key):
        return parse_color(self._data[key], DEFAULTS[key])

    def set(self, key, value):
        self.set_many(**{key: value})

    def set_many(self, **values):
        changed = [k for k, v in values.items() if self._data.get(k) != v]
        if not changed:
            return
        self._data.update(values)
        os.makedirs(config_dir(), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2)
        os.replace(tmp, self.path)
        for key in changed:
            self.changed.emit(key)
