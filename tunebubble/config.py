"""Persistent user settings stored as JSON in the user config dir."""
import json
import os

from gi.repository import GLib, GObject

DEFAULTS = {
    "bg_color": "rgba(24,24,28,0.88)",
    "fg_color": "rgba(255,255,255,1)",
    "accent_color": "rgba(255,64,64,1)",
    "opacity": 100,  # whole window, percent
    "pos_x": None,   # last position (X11/XWayland only)
    "pos_y": None,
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
    "source": "ytmusic",  # "ytmusic" | "any"
}


def _path():
    return os.path.join(GLib.get_user_config_dir(), "tunebubble", "settings.json")


class Config(GObject.Object):
    __gsignals__ = {"changed": (GObject.SignalFlags.RUN_FIRST, None, (str,))}

    def __init__(self):
        super().__init__()
        self._data = dict(DEFAULTS)
        try:
            with open(_path(), encoding="utf-8") as f:
                stored = json.load(f)
            self._data.update({k: v for k, v in stored.items() if k in DEFAULTS})
        except (OSError, ValueError):
            pass

    def __getitem__(self, key):
        return self._data[key]

    def set(self, key, value):
        if self._data.get(key) == value:
            return
        self._data[key] = value
        self._save()
        self.emit("changed", key)

    def set_many(self, **values):
        changed = [k for k, v in values.items() if self._data.get(k) != v]
        if not changed:
            return
        self._data.update(values)
        self._save()
        for key in changed:
            self.emit("changed", key)

    def _save(self):
        path = _path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2)
        os.replace(tmp, path)
