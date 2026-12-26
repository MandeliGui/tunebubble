"""Linux (development/testing of the Qt UI): reuses the GTK version's MPRIS
watcher. Qt on Linux runs the GLib main loop, so its D-Bus callbacks fire."""
import time

from .base import MediaSource, Track


class _ConfigShim:
    """Gives the GObject-based watcher the bits of config it reads."""

    def __init__(self, config):
        self.config = config

    def __getitem__(self, key):
        # Filtering (YT Music / paused) is done by MediaSource._publish.
        return {"source": "any", "hide_when_paused": False}.get(key, self.config[key])

    def connect(self, _signal, callback):
        self.config.changed.connect(lambda key: callback(self, key))


class LinuxSource(MediaSource):
    def start(self):
        from tunebubble.mpris import MprisWatcher
        self.watcher = MprisWatcher(_ConfigShim(self.config))
        self.watcher.connect("changed", lambda _w, t: self._on_track(t))
        self._position = 0.0
        self._on_track(self.watcher.current)
        from PySide6.QtCore import QTimer
        self._timer = QTimer(self, interval=1000, timeout=self._poll_position)
        self._timer.start()

    def _on_track(self, t):
        if t is None:
            self._publish(None)
            return
        self._publish(Track(title=t.title, artist=t.artist, album=t.album,
                            playing=t.status == "Playing", app_id=t.player,
                            art_url=t.art_url, length=t.length_us / 1e6,
                            position=self._position, stamp=time.monotonic()))

    def _poll_position(self):
        def got(pos_us):
            self._position = pos_us / 1e6
            if self.current:
                self.current.position = self._position
                self.current.stamp = time.monotonic()
        self.watcher.get_position(got)

    def play_pause(self):
        self.watcher.command("PlayPause")

    def next(self):
        self.watcher.command("Next")

    def previous(self):
        self.watcher.command("Previous")

    def raise_player(self):
        from tunebubble import x11
        from tunebubble.mpris import PREFIX
        t = self.current
        if t is None:
            return

        def focus(bus_name):
            short = bus_name[len(PREFIX):].split(".")[0].lower()
            xid = x11.find_window([short], [t.title, "youtube music"])
            if xid:
                x11.activate(xid)

        self.watcher.raise_player(focus)
