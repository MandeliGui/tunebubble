"""Application entry point."""
import os
import sys

APP_ID = "io.github.MandeliGui.Tunebubble"


def _choose_backend():
    # GTK4 cannot keep a native Wayland window above others; XWayland can.
    if "GDK_BACKEND" in os.environ or not os.environ.get("WAYLAND_DISPLAY"):
        return
    from gi.repository import GLib  # noqa: E402  (no GDK import yet)
    import json
    path = os.path.join(GLib.get_user_config_dir(), "tunebubble", "settings.json")
    try:
        with open(path, encoding="utf-8") as f:
            keep_above = json.load(f).get("keep_above", True)
    except (OSError, ValueError):
        keep_above = True
    if keep_above and os.environ.get("DISPLAY"):
        os.environ["GDK_BACKEND"] = "x11"


def main():
    import gi
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    _choose_backend()

    from gi.repository import Adw, Gio, GLib

    from . import update

    from .config import Config
    from .mpris import MprisWatcher
    from .prefs import PreferencesWindow
    from .window import BubbleWindow

    class App(Adw.Application):
        def __init__(self):
            super().__init__(application_id=APP_ID,
                             flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
            self.window = None
            self.prefs_window = None
            self.tray = None
            self.update = None  # (version, url) when a newer release exists

        def do_startup(self):
            Adw.Application.do_startup(self)
            Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.PREFER_DARK)
            self.config = Config()
            self.watcher = MprisWatcher(self.config)
            for name, cb in (("preferences", self._prefs), ("quit", lambda *_: self.quit()),
                             ("open-update", self._open_update)):
                action = Gio.SimpleAction.new(name, None)
                action.connect("activate", cb)
                self.add_action(action)
            self.set_accels_for_action("app.quit", ["<Control>q"])
            self.hold()  # stay alive while hidden (nothing playing)

            from .tray import TrayIcon
            self.tray = TrayIcon(self, lambda: self.window)
            self.tray.set_active(self.config["show_tray"])
            self.config.connect("changed", lambda _c, key: key == "show_tray"
                                and self.tray.set_active(self.config["show_tray"]))

            if not update.managed_by_store():
                GLib.timeout_add_seconds(update.FIRST_CHECK_SECONDS, self._check_update)
                GLib.timeout_add_seconds(update.CHECK_EVERY_SECONDS, self._check_update)

        # --- updates ----------------------------------------------------
        def _check_update(self):
            if self.config["check_updates"]:
                update.check_async(lambda v, url: GLib.idle_add(self._on_update, v, url))
            return GLib.SOURCE_CONTINUE

        def _on_update(self, version, url):
            self.update = (version, url)
            self.tray.refresh_menu()
            if self.prefs_window is not None:
                self.prefs_window.show_update(version)
            if self.config["update_notified"] != version:  # notify once per version
                self.config.set("update_notified", version)
                n = Gio.Notification.new(f"Tunebubble {version} disponível")
                n.set_body(f"Você está na versão {update.__version__}. Baixe a nova e instale por cima.")
                n.add_button("Baixar", "app.open-update")
                n.set_default_action("app.open-update")
                self.send_notification("update", n)
            return False

        def _open_update(self, *_):
            url = self.update[1] if self.update else update.RELEASES_PAGE
            Gio.AppInfo.launch_default_for_uri(url, None)

        def do_activate(self):
            if self.window is None:
                self.window = BubbleWindow(self, self.config, self.watcher)
                self.window.connect("notify::visible", lambda *_: self.tray.refresh_menu())
            self.window.reveal()

        def do_shutdown(self):
            if self.window is not None:
                self.window.save_position()
            Adw.Application.do_shutdown(self)

        def _prefs(self, *_):
            if self.prefs_window is None:
                self.prefs_window = PreferencesWindow(None, self.config)
                if self.update:
                    self.prefs_window.show_update(self.update[0])
                self.prefs_window.set_application(self)
                self.prefs_window.connect("close-request", self._prefs_closed)
            self.prefs_window.present()

        def _prefs_closed(self, *_):
            self.prefs_window = None
            return False

    return App().run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
