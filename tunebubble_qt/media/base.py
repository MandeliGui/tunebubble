"""What every platform's media source provides."""
import time
from dataclasses import dataclass, field

from PySide6.QtCore import QObject, Signal

# Players whose media can be YouTube Music: browsers (no way to tell the site
# apart on most platforms) and YouTube Music desktop clients.
BROWSER_HINTS = ("chrome", "brave", "msedge", "edge", "firefox", "opera", "vivaldi",
                 "safari", "arc", "chromium", "zen", "librewolf")
YTM_HINTS = ("youtube", "ytmusic", "ytmdesktop")


def looks_like_ytmusic(app_id, url=""):
    if url:
        return "music.youtube.com" in url
    app = (app_id or "").lower()
    return any(h in app for h in YTM_HINTS + BROWSER_HINTS)


@dataclass
class Track:
    title: str
    artist: str = ""
    album: str = ""
    playing: bool = False
    app_id: str = ""          # who is playing (AUMID / bundle id / MPRIS name)
    art: bytes = b""          # image bytes (PNG/JPEG), when available
    art_url: str = ""         # or a URL to fetch it from
    length: float = 0.0       # seconds
    position: float = 0.0     # seconds, at `stamp`
    stamp: float = field(default_factory=time.monotonic)

    def key(self):
        """Identity of what's shown; changes trigger a UI update."""
        return (self.title, self.artist, self.playing, self.app_id, self.art_url, len(self.art))

    def position_now(self):
        if not self.length:
            return None
        pos = self.position + (time.monotonic() - self.stamp if self.playing else 0)
        return max(0.0, min(pos, self.length))


class MediaSource(QObject):
    """Emits `changed` with a Track, or None when nothing (eligible) plays."""

    changed = Signal(object)

    def __init__(self, config):
        super().__init__()
        self.config = config
        self.current = None

    def _publish(self, track):
        if track is not None and self.config["source"] == "ytmusic" \
                and not looks_like_ytmusic(track.app_id):
            track = None
        if track is not None and not track.playing and self.config["hide_when_paused"]:
            track = None
        old = self.current
        self.current = track
        if (old is None) != (track is None) or (track and old and track.key() != old.key()):
            self.changed.emit(track)

    # Overridden per platform
    def start(self):
        pass

    def play_pause(self):
        pass

    def next(self):
        pass

    def previous(self):
        pass

    def raise_player(self):
        pass
