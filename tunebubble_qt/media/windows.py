"""Windows: Global System Media Transport Controls (the media overlay API).

Chrome, Brave, Edge and Firefox publish what they play here, as do Spotify
and most players. Uses the `winrt-*` packages (pywinrt).
"""
import asyncio
import ctypes
import ctypes.wintypes as wt
import threading
import time

from .base import MediaSource, Track

try:
    from winrt.windows.media.control import (
        GlobalSystemMediaTransportControlsSessionManager as SessionManager,
        GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status,
    )
    from winrt.windows.storage.streams import Buffer, InputStreamOptions
except ImportError:  # pragma: no cover - only on Windows
    SessionManager = None

POLL_SECONDS = 0.7

# AUMID / app id hints -> executable name, to find the player's window
EXE_HINTS = (("brave", "brave.exe"), ("msedge", "msedge.exe"), ("edge", "msedge.exe"),
             ("chrome", "chrome.exe"), ("firefox", "firefox.exe"), ("308046b0af4a39cb", "firefox.exe"),
             ("opera", "opera.exe"), ("vivaldi", "vivaldi.exe"), ("spotify", "spotify.exe"))


class WindowsSource(MediaSource):
    def __init__(self, config):
        super().__init__(config)
        self._loop = None
        self._session = None
        self._art_key = None
        self._art = b""

    def start(self):
        if SessionManager is None:
            return
        self._loop = asyncio.new_event_loop()
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        asyncio.set_event_loop(self._loop)
        self._loop.run_until_complete(self._poll_forever())

    async def _poll_forever(self):
        manager = await SessionManager.request_async()
        while True:
            try:
                await self._poll(manager)
            except Exception:  # keep polling through transient COM errors
                pass
            await asyncio.sleep(POLL_SECONDS)

    def _pick(self, manager):
        sessions = list(manager.get_sessions())
        playing = [s for s in sessions
                   if s.get_playback_info().playback_status == Status.PLAYING]
        if playing:
            return playing[0]
        return manager.get_current_session()

    async def _poll(self, manager):
        session = self._pick(manager)
        self._session = session
        if session is None:
            self._publish(None)
            return
        props = await session.try_get_media_properties_async()
        if not props or not props.title:
            self._publish(None)
            return
        info = session.get_playback_info()
        timeline = session.get_timeline_properties()
        app_id = session.source_app_user_model_id or ""

        art_key = (app_id, props.title, props.artist)
        if art_key != self._art_key:
            self._art_key = art_key
            self._art = await self._read_thumbnail(props.thumbnail)

        length = position = 0.0
        try:
            length = timeline.end_time.total_seconds()
            position = timeline.position.total_seconds()
        except AttributeError:
            pass
        track = Track(title=props.title, artist=props.artist or "", album=props.album_title or "",
                      playing=info.playback_status == Status.PLAYING, app_id=app_id,
                      art=self._art, length=length, position=position, stamp=time.monotonic())
        self._publish(track)

    @staticmethod
    async def _read_thumbnail(ref):
        if ref is None:
            return b""
        try:
            stream = await ref.open_read_async()
            size = int(stream.size)
            buf = Buffer(size)
            await stream.read_async(buf, size, InputStreamOptions.READ_AHEAD)
            return bytes(memoryview(buf))[: buf.length]
        except Exception:
            return b""

    # --- controls --------------------------------------------------------
    def _call(self, name):
        session = self._session
        if session is None or self._loop is None:
            return

        async def run():
            await getattr(session, name)()

        asyncio.run_coroutine_threadsafe(run(), self._loop)

    def play_pause(self):
        self._call("try_toggle_play_pause_async")

    def next(self):
        self._call("try_skip_next_async")

    def previous(self):
        self._call("try_skip_previous_async")

    def raise_player(self):
        track = self.current
        if track is None:
            return
        app = track.app_id.lower()
        exe = next((e for hint, e in EXE_HINTS if hint in app), None)
        hwnd = _find_window(exe, [track.title, "YouTube Music"])
        if hwnd:
            _activate(hwnd)


# --- Win32 window lookup ------------------------------------------------------
_user32 = ctypes.windll.user32 if hasattr(ctypes, "windll") else None
_kernel32 = ctypes.windll.kernel32 if hasattr(ctypes, "windll") else None
_EnumProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM) if _user32 else None


def _process_exe(hwnd):
    pid = wt.DWORD()
    _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    handle = _kernel32.OpenProcess(0x1000, False, pid.value)  # QUERY_LIMITED_INFORMATION
    if not handle:
        return ""
    try:
        size = wt.DWORD(512)
        buf = ctypes.create_unicode_buffer(size.value)
        if _kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return buf.value.rsplit("\\", 1)[-1].lower()
        return ""
    finally:
        _kernel32.CloseHandle(handle)


def _find_window(exe, title_hints):
    if _user32 is None:
        return None
    best = [None, -1]

    def visit(hwnd, _):
        if not _user32.IsWindowVisible(hwnd):
            return True
        length = _user32.GetWindowTextLengthW(hwnd)
        if length == 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        _user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value.lower()
        if exe and _process_exe(hwnd) != exe:
            return True
        score = 0
        for rank, hint in enumerate(title_hints):
            if hint and hint.lower() in title:
                score = len(title_hints) - rank
                break
        if score > best[1] and (exe or score > 0):
            best[0], best[1] = hwnd, score
        return True

    _user32.EnumWindows(_EnumProc(visit), 0)
    return best[0]


def _activate(hwnd):
    if _user32.IsIconic(hwnd):
        _user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    _user32.SetForegroundWindow(hwnd)
