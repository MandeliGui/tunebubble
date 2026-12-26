"""Checks GitHub for a newer release. Pure Python: shared by the GTK (Linux)
and Qt (Windows/macOS) versions. The only data sent is a request to the
public GitHub API with the app version in the User-Agent."""
import json
import os
import re
import threading
import urllib.request

from . import __version__

API = "https://api.github.com/repos/MandeliGui/tunebubble/releases/latest"
RELEASES_PAGE = "https://github.com/MandeliGui/tunebubble/releases/latest"
CHECK_EVERY_SECONDS = 24 * 60 * 60
FIRST_CHECK_SECONDS = 10


def parse_version(text):
    nums = re.findall(r"\d+", text or "")
    return tuple(int(n) for n in nums[:3]) or (0,)


def is_newer(latest, current=None):
    return parse_version(latest) > parse_version(current or __version__)


def managed_by_store():
    """Flatpak (and similar) update themselves: no need to nag."""
    return os.path.exists("/.flatpak-info") or "SNAP" in os.environ


def fetch_latest():
    """Returns (version, url) of the latest release, or None on any error."""
    req = urllib.request.Request(API, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": f"Tunebubble/{__version__}",
    })
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.load(resp)
    except Exception:
        return None
    if data.get("draft") or data.get("prerelease"):
        return None
    tag = data.get("tag_name") or ""
    return tag.lstrip("v"), data.get("html_url") or RELEASES_PAGE


def check_async(callback):
    """Runs fetch_latest in a thread; calls callback(version, url) only when
    a newer version exists. The callback runs in that thread: hand it over
    to the UI thread (GLib.idle_add / a Qt signal)."""
    def run():
        result = fetch_latest()
        if result and is_newer(result[0]):
            callback(*result)

    threading.Thread(target=run, daemon=True).start()
