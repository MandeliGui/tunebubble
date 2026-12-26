"""macOS has no public "now playing" API.

1. MediaRemote Adapter (github.com/ungive/mediaremote-adapter, BSD-3), bundled
   in the app: runs the system's /usr/bin/perl, which macOS still lets use the
   private MediaRemote framework. Works with any player.
2. Fallback if the adapter stops working: AppleScript (public Apple Events)
   for Spotify, Music and YouTube Music tabs in Chromium browsers.
"""
import base64
import json
import os
import subprocess
import threading
import time

from PySide6.QtCore import QTimer

from .base import MediaSource, Track

import sys


def _adapter_dir():
    """Where the bundled adapter lives: next to the code in a source checkout,
    or inside the .app (Contents/Frameworks or Contents/Resources)."""
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    candidates = [os.path.join(here, "vendor", "mediaremote-adapter")]
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(os.path.join(meipass, "tunebubble_qt", "vendor", "mediaremote-adapter"))
        candidates.append(os.path.join(os.path.dirname(meipass), "Resources", "tunebubble_qt",
                                       "vendor", "mediaremote-adapter"))
    for c in candidates:
        if os.path.exists(os.path.join(c, "mediaremote-adapter.pl")):
            return c
    return candidates[0]


ADAPTER_DIR = _adapter_dir()
ADAPTER_SCRIPT = os.path.join(ADAPTER_DIR, "mediaremote-adapter.pl")
ADAPTER_FRAMEWORK = os.path.join(ADAPTER_DIR, "MediaRemoteAdapter.framework")
PERL = "/usr/bin/perl"

# MediaRemote command ids (MRMediaRemoteCommand)
CMD_TOGGLE, CMD_NEXT, CMD_PREVIOUS = 2, 4, 5

CHROMIUM_APPS = {  # bundle id -> AppleScript application name
    "com.google.Chrome": "Google Chrome",
    "com.brave.Browser": "Brave Browser",
    "com.microsoft.edgemac": "Microsoft Edge",
    "com.vivaldi.Vivaldi": "Vivaldi",
    "com.operasoftware.Opera": "Opera",
}


def _osascript(script, timeout=4):
    try:
        out = subprocess.run(["osascript", "-e", script], capture_output=True,
                             text=True, timeout=timeout)
        return out.stdout.strip() if out.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


class MacSource(MediaSource):
    def __init__(self, config):
        super().__init__(config)
        self._state = {}
        self._proc = None
        self._got_data = False
        self._fallback = None

    def start(self):
        if os.path.exists(ADAPTER_SCRIPT) and os.path.exists(PERL):
            threading.Thread(target=self._stream, daemon=True).start()
            # No output at all after a while: the adapter is broken -> fallback.
            QTimer.singleShot(6000, self._check_adapter)
        else:
            self._start_fallback()

    # --- MediaRemote Adapter ----------------------------------------------
    def _stream(self):
        try:
            self._proc = subprocess.Popen(
                [PERL, ADAPTER_SCRIPT, ADAPTER_FRAMEWORK, "stream"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
        except OSError:
            return
        for line in self._proc.stdout:
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            self._got_data = True
            payload = msg.get("payload") or {}
            if msg.get("diff"):
                for key, value in payload.items():
                    if value is None:
                        self._state.pop(key, None)
                    else:
                        self._state[key] = value
            else:
                self._state = dict(payload)
            self._publish(self._track_from_state())

    def _track_from_state(self):
        s = self._state
        if not s.get("title"):
            return None
        art = b""
        if s.get("artworkData"):
            try:
                art = base64.b64decode(s["artworkData"])
            except ValueError:
                pass
        app = s.get("parentApplicationBundleIdentifier") or s.get("bundleIdentifier") or ""
        return Track(title=s.get("title", ""), artist=s.get("artist") or "",
                     album=s.get("album") or "", playing=bool(s.get("playing")),
                     app_id=app, art=art, length=float(s.get("duration") or 0),
                     position=float(s.get("elapsedTime") or 0), stamp=time.monotonic())

    def _check_adapter(self):
        if not self._got_data:
            if self._proc:
                self._proc.terminate()
            self._start_fallback()

    def _send(self, command):
        if self._fallback is not None:
            self._fallback.command(command)
            return
        threading.Thread(target=subprocess.run, daemon=True, args=(
            [PERL, ADAPTER_SCRIPT, ADAPTER_FRAMEWORK, "send", str(command)],),
            kwargs={"capture_output": True, "timeout": 5}).start()

    # --- AppleScript fallback ---------------------------------------------
    def _start_fallback(self):
        self._fallback = _AppleScriptPoller(self._publish)
        self._fallback.start()

    # --- controls --------------------------------------------------------
    def play_pause(self):
        self._send(CMD_TOGGLE)

    def next(self):
        self._send(CMD_NEXT)

    def previous(self):
        self._send(CMD_PREVIOUS)

    def raise_player(self):
        track = self.current
        if track is None or not track.app_id:
            return
        app = CHROMIUM_APPS.get(track.app_id)
        if app:
            # Bring the browser forward on the YouTube Music tab.
            script = f'''
            tell application "{app}"
                activate
                repeat with w in windows
                    set i to 0
                    repeat with t in tabs of w
                        set i to i + 1
                        if URL of t starts with "https://music.youtube.com" then
                            set active tab index of w to i
                            set index of w to 1
                            return
                        end if
                    end repeat
                end repeat
            end tell'''
        else:
            script = f'tell application id "{track.app_id}" to activate'
        threading.Thread(target=_osascript, args=(script,), daemon=True).start()


class _AppleScriptPoller:
    """Polls Spotify, Music and YouTube Music tabs once a second."""

    JS_READ = ("JSON.stringify((()=>{const m=navigator.mediaSession.metadata;"
               "const v=document.querySelector('video');if(!m)return null;"
               "const a=(m.artwork||[]).slice(-1)[0];"
               "return {title:m.title,artist:m.artist,album:m.album,"
               "art:a?a.src:'',playing:v?!v.paused:false,"
               "length:v?v.duration||0:0,position:v?v.currentTime:0}})())")
    JS_CMD = {
        CMD_TOGGLE: "(()=>{const v=document.querySelector('video');if(v){v.paused?v.play():v.pause()}})()",
        CMD_NEXT: "document.querySelector('.next-button')?.click()",
        CMD_PREVIOUS: "document.querySelector('.previous-button')?.click()",
    }

    def __init__(self, publish):
        self.publish = publish
        self.where = None  # ("spotify"|"music"|browser app name)

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while True:
            self.publish(self._read())
            time.sleep(1)

    def _running(self, app):
        return _osascript(f'application "{app}" is running') == "true"

    def _read(self):
        for app, kind in (("Spotify", "spotify"), ("Music", "music")):
            if self._running(app):
                out = _osascript(f'''
                tell application "{app}"
                    if player state is stopped then return ""
                    set t to current track
                    set p to (player state is playing)
                    return (name of t) & "\\n" & (artist of t) & "\\n" & (album of t) & "\\n" & p ¬
                        & "\\n" & (duration of t) & "\\n" & (player position)
                end tell''')
                if out:
                    title, artist, album, playing, length, position = (out.split("\n") + [""] * 6)[:6]
                    length = float(length or 0) / (1000 if kind == "spotify" else 1)
                    art_url = ""
                    if kind == "spotify":
                        art_url = _osascript('tell application "Spotify" to artwork url of current track') or ""
                    self.where = app
                    return Track(title=title, artist=artist, album=album, playing=playing == "true",
                                 app_id=app, art_url=art_url, length=length,
                                 position=float(position or 0), stamp=time.monotonic())
        for bundle, app in CHROMIUM_APPS.items():
            if not self._running(app):
                continue
            out = _osascript(f'''
            tell application "{app}"
                repeat with w in windows
                    repeat with t in tabs of w
                        if URL of t starts with "https://music.youtube.com" then
                            return execute t javascript "{self.JS_READ}"
                        end if
                    end repeat
                end repeat
            end tell''')
            if out and out not in ("null", "missing value"):
                try:
                    d = json.loads(out)
                except ValueError:
                    continue
                self.where = app
                return Track(title=d.get("title", ""), artist=d.get("artist", ""),
                             album=d.get("album", ""), playing=bool(d.get("playing")),
                             app_id=bundle, art_url=d.get("art", ""),
                             length=float(d.get("length") or 0),
                             position=float(d.get("position") or 0), stamp=time.monotonic())
        self.where = None
        return None

    def command(self, command):
        app = self.where
        if app in ("Spotify", "Music"):
            verb = {CMD_TOGGLE: "playpause", CMD_NEXT: "next track", CMD_PREVIOUS: "previous track"}[command]
            script = f'tell application "{app}" to {verb}'
        elif app:
            script = f'''
            tell application "{app}"
                repeat with w in windows
                    repeat with t in tabs of w
                        if URL of t starts with "https://music.youtube.com" then
                            execute t javascript "{self.JS_CMD[command]}"
                            return
                        end if
                    end repeat
                end repeat
            end tell'''
        else:
            return
        threading.Thread(target=_osascript, args=(script,), daemon=True).start()
