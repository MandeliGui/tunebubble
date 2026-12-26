"""Audio spectrum bars: listens to what the computer is playing (the default
output's monitor) with GStreamer's `spectrum` element and draws animated bars.
"""
import math
import re

from gi.repository import Gdk, GLib, GObject, Gtk

try:
    import gi
    gi.require_version("Gst", "1.0")
    from gi.repository import Gst
except (ImportError, ValueError):
    Gst = None

FFT_BANDS = 96          # linear bands from GStreamer, 0..RATE/2
RATE = 22050
THRESHOLD = -75         # dB; anything quieter counts as silence
_MAG_RE = re.compile(r"magnitude=\(float\)\{([^}]*)\}")


def available():
    return Gst is not None and Gst.init_check(None)[0] and all(
        Gst.ElementFactory.find(e) for e in ("pulsesrc", "spectrum", "audioconvert"))


class Spectrum(GObject.Object):
    """Emits "levels" with a list of n floats in 0..1, ~30 times per second."""

    __gsignals__ = {"levels": (GObject.SignalFlags.RUN_FIRST, None, (object,))}

    def __init__(self, n_bars):
        super().__init__()
        self.pipeline = None
        self._peak = 0.2
        self._groups = self._log_groups(n_bars)

    @staticmethod
    def _log_groups(n):
        """Split the linear FFT bands into n groups spaced logarithmically
        (like hearing), from ~60 Hz to the top."""
        lo, hi = 1, FFT_BANDS
        edges = [lo * (hi / lo) ** (i / n) for i in range(n + 1)]
        groups, start = [], lo
        for i in range(n):
            end = max(start + 1, int(round(edges[i + 1])))
            groups.append((start, min(end, FFT_BANDS)))
            start = min(end, FFT_BANDS - 1)
        return groups

    def start(self):
        if self.pipeline is not None or not available():
            return
        try:
            self.pipeline = Gst.parse_launch(
                "pulsesrc device=@DEFAULT_MONITOR@ client-name=Tunebubble "
                "! audioconvert ! audioresample "
                f"! audio/x-raw,rate={RATE},channels=1 "
                f"! spectrum bands={FFT_BANDS} threshold={THRESHOLD} interval=33333333 "
                "post-messages=true message-magnitude=true "
                "! fakesink sync=false")
        except GLib.Error:
            self.pipeline = None
            return
        bus = self.pipeline.get_bus()
        bus.add_signal_watch()
        bus.connect("message", self._on_message)
        self.pipeline.set_state(Gst.State.PLAYING)

    def stop(self):
        if self.pipeline is None:
            return
        self.pipeline.set_state(Gst.State.NULL)
        self.pipeline.get_bus().remove_signal_watch()
        self.pipeline = None

    def _on_message(self, _bus, msg):
        if msg.type == Gst.MessageType.ELEMENT:
            s = msg.get_structure()
            if s is None or s.get_name() != "spectrum":
                return
            m = _MAG_RE.search(s.to_string())
            if not m:
                return
            mags = [float(v) for v in m.group(1).split(",")]
            raw = []
            for i, (a, b) in enumerate(self._groups):
                db = max(mags[a:b] or [THRESHOLD])
                # Music has less energy up high: tilt so the right side moves too.
                db += 18 * i / max(1, len(self._groups) - 1)
                raw.append(max(0.0, (db - THRESHOLD) / -THRESHOLD))
            # Automatic gain: scale to the recent peak, so quiet and loud
            # songs both use the full height. The peak decays slowly.
            self._peak = max(max(raw, default=0.0), self._peak * 0.992, 0.2)
            levels = [min(1.0, (v / self._peak) ** 1.4) for v in raw]
            self.emit("levels", levels)
        elif msg.type == Gst.MessageType.ERROR:
            self.stop()


class Visualizer(Gtk.DrawingArea):
    BARS = 28

    def __init__(self, config):
        super().__init__()
        self.config = config
        self.set_content_height(26)
        self.set_hexpand(True)
        self.add_css_class("visualizer")
        self.target = [0.0] * self.BARS
        self.shown = [0.0] * self.BARS
        self.spectrum = Spectrum(self.BARS)
        self.spectrum.connect("levels", self._on_levels)
        self._anim = 0
        self.set_draw_func(self._draw)

    # --- control ---------------------------------------------------------
    def set_running(self, running):
        if running:
            self.spectrum.start()
            self._ensure_anim()
        else:
            self.spectrum.stop()
            self.target = [0.0] * self.BARS  # bars fall smoothly to zero

    def _on_levels(self, _s, levels):
        self.target = levels
        self._ensure_anim()

    def _ensure_anim(self):
        if not self._anim:
            self._anim = GLib.timeout_add(33, self._step)

    def _step(self):
        moving = False
        for i, t in enumerate(self.target):
            s = self.shown[i]
            s = t if t > s else max(t, s - 0.045)  # instant rise, gentle fall
            self.shown[i] = s
            moving = moving or s > 0.001 or t > 0
        self.queue_draw()
        if not moving and self.spectrum.pipeline is None:
            self._anim = 0
            return False
        return True

    # --- drawing ---------------------------------------------------------
    def _draw(self, _area, cr, width, height):
        rgba = Gdk.RGBA()
        if not rgba.parse(self.config["accent_color"]):
            rgba.parse("#e5303a")
        n = self.BARS
        gap = 3
        bar_w = max(1.0, (width - gap * (n - 1)) / n)
        r = min(bar_w / 2, 2.0)
        for i, level in enumerate(self.shown):
            h = max(2.0, level * height)
            x = i * (bar_w + gap)
            y = height - h
            # Rounded-top bar
            cr.new_sub_path()
            cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
            cr.arc(x + bar_w - r, y + r, r, 1.5 * math.pi, 2 * math.pi)
            cr.line_to(x + bar_w, height)
            cr.line_to(x, height)
            cr.close_path()
            alpha = rgba.alpha * (0.55 + 0.45 * level)
            cr.set_source_rgba(rgba.red, rgba.green, rgba.blue, alpha)
            cr.fill()
