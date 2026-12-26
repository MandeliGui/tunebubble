"""Spectrum of what the computer is playing, for the visualizer bars.

Windows: WASAPI loopback of the default speakers (via `soundcard`).
Linux: PulseAudio/PipeWire monitor (same library; used when testing the Qt UI).
macOS: not available yet (needs ScreenCaptureKit audio capture).
"""
import sys
import threading

from PySide6.QtCore import QObject, Signal

RATE = 44100
BLOCK = 2048
BARS = 28
FLOOR_DB = -75.0


def available():
    if sys.platform == "darwin":
        return False
    try:
        import numpy  # noqa: F401
        import soundcard  # noqa: F401
        return True
    except Exception:
        return False


class Spectrum(QObject):
    levels = Signal(list)

    def __init__(self):
        super().__init__()
        self._thread = None
        self._running = False
        self._edges = None
        self._peak = 0.2

    def start(self):
        if self._running or not available():
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False

    def _bands(self, n_bins):
        """Log-spaced bin ranges from ~60 Hz to ~11 kHz."""
        import numpy as np
        hz_per_bin = RATE / 2 / n_bins
        lo, hi = 60 / hz_per_bin, 11000 / hz_per_bin
        edges = np.unique(np.geomspace(lo, hi, BARS + 1).astype(int))
        return [(int(a), int(max(b, a + 1))) for a, b in zip(edges[:-1], edges[1:])]

    def _run(self):
        import numpy as np
        import soundcard as sc
        try:
            speaker = sc.default_speaker()
            mic = sc.get_microphone(id=str(speaker.name), include_loopback=True)
        except Exception:
            self._running = False
            return
        window = np.hanning(BLOCK)
        with mic.recorder(samplerate=RATE, blocksize=BLOCK) as rec:
            while self._running:
                try:
                    data = rec.record(numframes=BLOCK)
                except Exception:
                    break
                mono = data.mean(axis=1) if data.ndim > 1 else data
                if len(mono) < BLOCK:
                    continue
                spectrum = np.abs(np.fft.rfft(mono[:BLOCK] * window)) / BLOCK
                db = 20 * np.log10(spectrum + 1e-9)
                if self._edges is None:
                    self._edges = self._bands(len(db))
                raw = []
                for i, (a, b) in enumerate(self._edges):
                    v = db[a:b].max() + 18 * i / max(1, len(self._edges) - 1)
                    raw.append(max(0.0, (v - FLOOR_DB) / -FLOOR_DB))
                self._peak = max(max(raw, default=0.0), self._peak * 0.992, 0.2)
                self.levels.emit([min(1.0, (v / self._peak) ** 1.4) for v in raw])
        self._running = False
