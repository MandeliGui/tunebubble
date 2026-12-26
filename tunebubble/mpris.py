"""Watch MPRIS media players on the session bus and pick the one to show."""
import time
from dataclasses import dataclass

from gi.repository import Gio, GLib, GObject

PREFIX = "org.mpris.MediaPlayer2."
OBJ_PATH = "/org/mpris/MediaPlayer2"
PLAYER_IFACE = "org.mpris.MediaPlayer2.Player"
PROPS_IFACE = "org.freedesktop.DBus.Properties"

# Browsers publish MPRIS for any tab playing media (Media Session API).
BROWSERS = ("brave", "chromium", "chrome", "vivaldi", "edge", "opera", "firefox",
            "librewolf", "zen", "plasma-browser-integration")
# Desktop clients for YouTube Music (e.g. th-ch/youtube-music, ytmdesktop).
YTM_CLIENTS = ("youtube", "ytmusic", "ytmdesktop")


@dataclass
class Track:
    player: str
    title: str
    artist: str
    album: str
    art_url: str
    length_us: int
    status: str  # Playing | Paused | Stopped


class _Player:
    def __init__(self, name):
        self.name = name
        self.owner = None
        self.props = {}
        self.touched = 0.0

    @property
    def metadata(self):
        return self.props.get("Metadata", {}) or {}

    def track(self):
        md = self.metadata
        artist = md.get("xesam:artist") or []
        if isinstance(artist, str):
            artist = [artist]
        return Track(
            player=self.name,
            title=md.get("xesam:title", "") or "",
            artist=", ".join(a for a in artist if a),
            album=md.get("xesam:album", "") or "",
            art_url=md.get("mpris:artUrl", "") or "",
            length_us=int(md.get("mpris:length", 0) or 0),
            status=self.props.get("PlaybackStatus", "Stopped"),
        )


def looks_like_ytmusic(name, metadata):
    """Best-effort YouTube Music detection.

    Desktop clients and some browsers expose xesam:url, which is exact.
    Chromium-based browsers do not, so for them any playing tab is accepted.
    """
    url = metadata.get("xesam:url", "") or ""
    if url:
        return "music.youtube.com" in url
    short = name[len(PREFIX):].split(".")[0].lower()
    if any(c in short for c in YTM_CLIENTS):
        return True
    return any(b in short for b in BROWSERS)


class MprisWatcher(GObject.Object):
    """Emits "changed" with the current Track (or None) whenever it changes."""

    __gsignals__ = {"changed": (GObject.SignalFlags.RUN_FIRST, None, (object,))}

    def __init__(self, config):
        super().__init__()
        self.config = config
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.players = {}   # well-known name -> _Player
        self.owners = {}    # unique name -> well-known name
        self.current = None

        self.bus.signal_subscribe(
            "org.freedesktop.DBus", "org.freedesktop.DBus", "NameOwnerChanged",
            "/org/freedesktop/DBus", None, Gio.DBusSignalFlags.NONE,
            self._on_name_owner_changed)
        self.bus.signal_subscribe(
            None, PROPS_IFACE, "PropertiesChanged", OBJ_PATH, PLAYER_IFACE,
            Gio.DBusSignalFlags.NONE, self._on_props_changed)
        config.connect("changed", lambda *_: self._refresh())

        self.bus.call("org.freedesktop.DBus", "/org/freedesktop/DBus",
                      "org.freedesktop.DBus", "ListNames", None,
                      GLib.VariantType("(as)"), Gio.DBusCallFlags.NONE, -1,
                      None, self._on_list_names)

    # --- discovery -------------------------------------------------------
    def _on_list_names(self, bus, res):
        try:
            names = bus.call_finish(res).unpack()[0]
        except GLib.Error:
            return
        for name in names:
            if name.startswith(PREFIX):
                self._add(name)

    def _on_name_owner_changed(self, _bus, _sender, _path, _iface, _sig, params):
        name, old, new = params.unpack()
        if not name.startswith(PREFIX):
            return
        if old:
            self.owners.pop(old, None)
        if new:
            self._add(name)
        elif name in self.players:
            del self.players[name]
            self._refresh()

    def _add(self, name):
        player = self.players.setdefault(name, _Player(name))

        def got_owner(bus, res):
            try:
                player.owner = bus.call_finish(res).unpack()[0]
                self.owners[player.owner] = name
            except GLib.Error:
                pass

        self.bus.call("org.freedesktop.DBus", "/org/freedesktop/DBus",
                      "org.freedesktop.DBus", "GetNameOwner",
                      GLib.Variant("(s)", (name,)), GLib.VariantType("(s)"),
                      Gio.DBusCallFlags.NONE, -1, None, got_owner)

        def got_all(bus, res):
            try:
                player.props = bus.call_finish(res).unpack()[0]
            except GLib.Error:
                return
            player.touched = time.monotonic()
            self._refresh()

        self.bus.call(name, OBJ_PATH, PROPS_IFACE, "GetAll",
                      GLib.Variant("(s)", (PLAYER_IFACE,)),
                      GLib.VariantType("(a{sv})"), Gio.DBusCallFlags.NONE, -1,
                      None, got_all)

    def _on_props_changed(self, _bus, sender, _path, _iface, _sig, params):
        name = self.owners.get(sender)
        player = self.players.get(name) if name else None
        if player is None:
            return
        _iface_name, changed, _invalid = params.unpack()
        player.props.update(changed)
        player.touched = time.monotonic()
        self._refresh()

    # --- selection -------------------------------------------------------
    def _eligible(self, player):
        if not player.metadata.get("xesam:title"):
            return False
        if self.config["source"] == "ytmusic":
            return looks_like_ytmusic(player.name, player.metadata)
        return True

    def _refresh(self):
        candidates = [p for p in self.players.values() if self._eligible(p)]
        playing = [p for p in candidates if p.props.get("PlaybackStatus") == "Playing"]
        pool = playing or ([] if self.config["hide_when_paused"] else
                           [p for p in candidates if p.props.get("PlaybackStatus") == "Paused"])
        best = max(pool, key=lambda p: p.touched, default=None)
        track = best.track() if best else None
        if track != self.current:
            self.current = track
            self.emit("changed", track)

    # --- control ---------------------------------------------------------
    def command(self, method):
        if self.current:
            self.bus.call(self.current.player, OBJ_PATH, PLAYER_IFACE, method,
                          None, None, Gio.DBusCallFlags.NONE, -1, None, None)

    def get_position(self, callback):
        """Position is not signalled by MPRIS, so it has to be polled."""
        if not self.current:
            return

        def done(bus, res):
            try:
                callback(bus.call_finish(res).unpack()[0])
            except GLib.Error:
                pass

        self.bus.call(self.current.player, OBJ_PATH, PROPS_IFACE, "Get",
                      GLib.Variant("(ss)", (PLAYER_IFACE, "Position")),
                      GLib.VariantType("(v)"), Gio.DBusCallFlags.NONE, 1000,
                      None, done)

    def raise_player(self, fallback):
        """Bring the player to the front: MPRIS Raise when supported,
        otherwise fallback(player_name) (Chromium browsers can't Raise)."""
        if not self.current:
            return
        name = self.current.player

        def got(bus, res):
            try:
                can = bus.call_finish(res).unpack()[0]
            except GLib.Error:
                can = False
            if can:
                bus.call(name, OBJ_PATH, "org.mpris.MediaPlayer2", "Raise", None, None,
                         Gio.DBusCallFlags.NONE, -1, None, None)
            else:
                fallback(name)

        self.bus.call(name, OBJ_PATH, PROPS_IFACE, "Get",
                      GLib.Variant("(ss)", ("org.mpris.MediaPlayer2", "CanRaise")),
                      GLib.VariantType("(v)"), Gio.DBusCallFlags.NONE, 1000, None, got)
