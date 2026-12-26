"""The floating bubble window."""
import os
import threading
import urllib.request

from gi.repository import Gdk, Gio, GLib, Gtk

from . import x11
from .marquee import Marquee
from .mpris import PREFIX
from .visualizer import Visualizer

try:
    import gi
    gi.require_version("GdkX11", "4.0")
    from gi.repository import GdkX11
except (ImportError, ValueError):
    GdkX11 = None


GEAR_ICON = "io.github.MandeliGui.Tunebubble.gear-symbolic"
# Running from the source tree: icons live in data/icons/hicolor/....
# Installed (Flatpak): they are in the hicolor theme already.
_SRC_ICONS = os.path.join(os.path.dirname(__file__), "..", "data", "icons")


class BubbleWindow(Gtk.ApplicationWindow):
    def __init__(self, app, config, watcher):
        super().__init__(application=app, title="Tunebubble")
        self.config = config
        self.watcher = watcher
        self.track = None
        self._art_token = 0
        self._art_url = None
        self._hide_id = 0
        self.user_hidden = False  # hidden from the top-bar menu
        self._placed = False  # saved position restored since the last map?
        self._css = Gtk.CssProvider()
        if os.path.isdir(_SRC_ICONS):
            Gtk.IconTheme.get_for_display(Gdk.Display.get_default()).add_search_path(
                os.path.abspath(_SRC_ICONS))
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), self._css,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)

        self.set_decorated(False)
        self.set_resizable(False)
        self.add_css_class("tunebubble")
        self._build()
        self._apply_style()

        config.connect("changed", self._on_config_changed)
        watcher.connect("changed", lambda _w, t: self._show_track(t))
        self.connect("map", self._on_map)
        GLib.timeout_add_seconds(1, self._tick)

    # --- layout ----------------------------------------------------------
    def _build(self):
        self.art = Gtk.Picture(content_fit=Gtk.ContentFit.COVER)
        self.art.add_css_class("art")
        self.art.set_overflow(Gtk.Overflow.HIDDEN)
        self.art.set_valign(Gtk.Align.CENTER)

        self.title_lbl = Marquee("title")
        self.title_lbl.set_margin_end(18)  # keep clear of the settings gear

        # Clicking the title or the cover brings the player's window forward.
        for widget in (self.title_lbl, self.art):
            widget.set_cursor_from_name("pointer")
            widget.set_tooltip_text("Abrir onde está tocando")
            click = Gtk.GestureClick(button=Gdk.BUTTON_PRIMARY)
            click.connect("released", lambda *_: self._open_player())
            widget.add_controller(click)
        self.artist_lbl = Gtk.Label(xalign=0, ellipsize=3)
        self.artist_lbl.add_css_class("artist")

        self.play_btn = self._button("media-playback-start-symbolic", "PlayPause")
        self.controls = Gtk.Box(spacing=2, halign=Gtk.Align.START)
        self.controls.append(self._button("media-skip-backward-symbolic", "Previous"))
        self.controls.append(self.play_btn)
        self.controls.append(self._button("media-skip-forward-symbolic", "Next"))

        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2,
                       hexpand=True, valign=Gtk.Align.CENTER)
        text.append(self.title_lbl)
        text.append(self.artist_lbl)
        text.append(self.controls)

        row = Gtk.Box(spacing=12)
        row.append(self.art)
        row.append(text)

        self.visualizer = Visualizer(self.config)

        self.progress = Gtk.ProgressBar()
        self.progress.add_css_class("progress")

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        card.add_css_class("card")
        card.append(row)
        card.append(self.visualizer)
        card.append(self.progress)

        # Settings gear in the top-right corner.
        self.gear = Gtk.Button(icon_name=GEAR_ICON,
                               action_name="app.preferences",
                               tooltip_text="Preferências",
                               halign=Gtk.Align.END, valign=Gtk.Align.START)
        for cls in ("flat", "circular", "gear"):
            self.gear.add_css_class(cls)
        overlay = Gtk.Overlay(child=card)
        overlay.add_overlay(self.gear)

        handle = Gtk.WindowHandle(child=overlay)  # drag anywhere to move
        self.set_child(handle)

    def _button(self, icon, method):
        btn = Gtk.Button(icon_name=icon)
        btn.add_css_class("flat")
        btn.add_css_class("circular")
        btn.connect("clicked", lambda *_: self.watcher.command(method))
        return btn

    # --- state -----------------------------------------------------------
    def reveal(self):
        """Show the bubble even with nothing playing (app launched/activated)."""
        if self.watcher.current is not None:
            self._show_track(self.watcher.current)
        elif self.track is None:
            self._show_placeholder()
        self.present()
        self._sync_visualizer()

    def _show_placeholder(self):
        self.title_lbl.set_text("Nada tocando")
        self.artist_lbl.set_label("Dê play no YouTube Music")
        self.artist_lbl.set_visible(True)
        self._art_url = None
        self._load_art("")
        self._update_visibility()

    def _update_visibility(self):
        has_track = self.track is not None
        self.controls.set_visible(has_track and self.config["show_controls"])
        self.progress.set_visible(has_track and self.config["show_progress"])
        self.art.set_visible(has_track and self.config["show_art"])
        self.visualizer.set_visible(has_track and self.config["show_visualizer"])
        self._sync_visualizer()

    def _sync_visualizer(self):
        t = self.track
        self.visualizer.set_running(
            self.config["show_visualizer"] and self.get_visible()
            and t is not None and t.status == "Playing")

    def toggle_from_tray(self):
        if self.get_visible():
            self.user_hidden = True
            self.save_position()
            self.set_visible(False)
            self._sync_visualizer()
        else:
            self.user_hidden = False
            self.reveal()

    def _show_track(self, track):
        if track is None:
            # Players briefly report "nothing" between songs: wait before hiding,
            # otherwise the window is re-mapped and the WM places it elsewhere.
            if not self._hide_id:
                self._hide_id = GLib.timeout_add(2500, self._hide_now)
            return
        if self._hide_id:
            GLib.source_remove(self._hide_id)
            self._hide_id = 0
        self.track = track
        self._update_visibility()
        self.title_lbl.set_text(track.title)
        self.artist_lbl.set_label(track.artist)
        self.artist_lbl.set_visible(bool(track.artist))
        self.play_btn.set_icon_name("media-playback-pause-symbolic"
                                    if track.status == "Playing"
                                    else "media-playback-start-symbolic")
        if track.art_url != self._art_url:
            self._art_url = track.art_url
            self._load_art(track.art_url)
        if not self.get_visible() and not self.user_hidden:
            self.present()
        self._sync_visualizer()

    def _open_player(self):
        if self.track is None:
            return
        title = self.track.title

        def focus_window(bus_name):
            short = bus_name[len(PREFIX):].split(".")[0].lower()
            hints = [short] + (["google-chrome"] if short == "chrome" else [])
            xid = x11.find_window(hints, [title, "youtube music"])
            if xid:
                x11.activate(xid)

        self.watcher.raise_player(focus_window)

    def _hide_now(self):
        self._hide_id = 0
        self.save_position()
        self.track = None
        self.set_visible(False)
        self._sync_visualizer()
        return False

    # --- position (X11/XWayland) ----------------------------------------
    def _xid(self):
        surface = self.get_surface()
        if GdkX11 and isinstance(surface, GdkX11.X11Surface):
            return surface.get_xid()
        return None

    def _on_map(self, *_):
        self._placed = False
        GLib.timeout_add(120, self._after_map)

    def _after_map(self):
        self._apply_wm_state()
        xid = self._xid()
        px, py = self.config["pos_x"], self.config["pos_y"]
        if xid and px is not None and py is not None:
            x11.move(xid, px, py, self.get_width(), self.get_height())
        # Let the move settle before polling, so the WM's own placement
        # never overwrites the saved position.
        GLib.timeout_add(400, self._mark_placed)
        return False

    def _mark_placed(self):
        self._placed = True
        return False

    def save_position(self):
        xid = self._xid()
        if not (xid and self._placed and self.get_mapped()):
            return
        pos = x11.get_position(xid)
        if pos and pos != (self.config["pos_x"], self.config["pos_y"]):
            self.config.set_many(pos_x=pos[0], pos_y=pos[1])

    def _load_art(self, url):
        self._art_token += 1
        token = self._art_token
        if not url:
            self.art.set_paintable(None)
            return
        if url.startswith("file://"):
            try:
                path = Gio.File.new_for_uri(url).get_path()
                self.art.set_paintable(Gdk.Texture.new_from_filename(path))
            except GLib.Error:
                self.art.set_paintable(None)
            return

        def fetch():
            try:
                with urllib.request.urlopen(url, timeout=8) as resp:
                    data = resp.read(5_000_000)
            except Exception:
                return
            GLib.idle_add(apply, data)

        def apply(data):
            if token == self._art_token:
                try:
                    self.art.set_paintable(Gdk.Texture.new_from_bytes(GLib.Bytes.new(data)))
                except GLib.Error:
                    pass
            return False

        threading.Thread(target=fetch, daemon=True).start()

    def _tick(self):
        self.save_position()  # catches drags (no "moved" signal in GTK4)
        t = self.track
        if t and self.config["show_progress"] and t.length_us > 0 and self.get_visible():
            self.watcher.get_position(
                lambda pos: self.progress.set_fraction(max(0.0, min(1.0, pos / t.length_us))))
        return True

    # --- appearance ------------------------------------------------------
    def _on_config_changed(self, _cfg, key):
        if key in ("pos_x", "pos_y"):
            return
        self._apply_style()
        if key == "keep_above":
            self._apply_wm_state()

    def _apply_wm_state(self):
        surface = self.get_surface()
        if GdkX11 and isinstance(surface, GdkX11.X11Surface):
            surface.set_skip_taskbar_hint(True)
            surface.set_skip_pager_hint(True)
            on = self.config["keep_above"]
            x11.set_wm_state(surface.get_xid(), above=on, sticky=on)
        return False

    def _apply_style(self):
        c = self.config
        self.set_opacity(max(10, min(100, int(c["opacity"]))) / 100)
        size = int(c["art_size"])
        self.art.set_size_request(size, size)
        self._update_visibility()
        self.set_default_size(int(c["width"]), -1)
        self.set_size_request(int(c["width"]), -1)
        radius = int(c["corner_radius"])
        css = f"""
        window.tunebubble, window.tunebubble.background, window.tunebubble.csd,
        window.tunebubble > * {{
            background: none; background-color: transparent;
            box-shadow: none; border: none; outline: none;
        }}
        window.tunebubble .card {{
            background-color: {c["bg_color"]};
            color: {c["fg_color"]};
            border-radius: {radius}px;
            padding: 12px;
            margin: 6px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.35);
        }}
        window.tunebubble .art {{ border-radius: {max(0, radius - 8)}px; }}
        window.tunebubble .title {{ font-weight: 700; font-size: 1.05em; }}
        window.tunebubble .artist {{ opacity: 0.75; font-size: 0.92em; }}
        window.tunebubble .card button {{ color: {c["fg_color"]}; min-width: 28px; min-height: 28px; padding: 2px; }}
        window.tunebubble button.gear {{
            color: {c["fg_color"]};
            margin: 12px; min-width: 18px; min-height: 18px; padding: 0;
            -gtk-icon-size: 12px;
        }}
        window.tunebubble .progress trough {{ min-height: 3px; background-color: alpha({c["fg_color"]}, 0.2); }}
        window.tunebubble .progress progress {{ min-height: 3px; background-color: {c["accent_color"]}; }}
        """
        if hasattr(self._css, "load_from_string"):
            self._css.load_from_string(css)
        else:
            self._css.load_from_data(css, -1)
