"""Top-bar icon via StatusNotifierItem + DBusMenu, implemented directly on D-Bus.

GTK4 has no tray API and libappindicator is GTK3-only, so this speaks the
protocol itself. Shown by GNOME's AppIndicator extension (default on Ubuntu),
KDE, XFCE, Cinnamon, etc. Without a StatusNotifierWatcher it simply does nothing.
"""
import os

from gi.repository import Gio, GLib, GObject

ICON_NAME = "io.github.MandeliGui.Tunebubble-symbolic"
_SRC_ICONS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "icons"))
_SYMBOLIC_FILE = os.path.join(_SRC_ICONS, "hicolor", "symbolic", "apps", ICON_NAME + ".svg")

SNI_PATH = "/StatusNotifierItem"
MENU_PATH = "/MenuBar"
WATCHER = "org.kde.StatusNotifierWatcher"

_XML = """
<node>
  <interface name="org.kde.StatusNotifierItem">
    <property name="Category" type="s" access="read"/>
    <property name="Id" type="s" access="read"/>
    <property name="Title" type="s" access="read"/>
    <property name="Status" type="s" access="read"/>
    <property name="WindowId" type="i" access="read"/>
    <property name="IconName" type="s" access="read"/>
    <property name="IconThemePath" type="s" access="read"/>
    <property name="IconPixmap" type="a(iiay)" access="read"/>
    <property name="OverlayIconName" type="s" access="read"/>
    <property name="AttentionIconName" type="s" access="read"/>
    <property name="ToolTip" type="(sa(iiay)ss)" access="read"/>
    <property name="ItemIsMenu" type="b" access="read"/>
    <property name="Menu" type="o" access="read"/>
    <method name="ContextMenu"><arg type="i" direction="in"/><arg type="i" direction="in"/></method>
    <method name="Activate"><arg type="i" direction="in"/><arg type="i" direction="in"/></method>
    <method name="SecondaryActivate"><arg type="i" direction="in"/><arg type="i" direction="in"/></method>
    <method name="Scroll"><arg type="i" direction="in"/><arg type="s" direction="in"/></method>
    <signal name="NewIcon"/>
    <signal name="NewTitle"/>
    <signal name="NewToolTip"/>
    <signal name="NewStatus"><arg type="s"/></signal>
  </interface>
  <interface name="com.canonical.dbusmenu">
    <property name="Version" type="u" access="read"/>
    <property name="TextDirection" type="s" access="read"/>
    <property name="Status" type="s" access="read"/>
    <property name="IconThemePath" type="as" access="read"/>
    <method name="GetLayout">
      <arg type="i" direction="in"/><arg type="i" direction="in"/><arg type="as" direction="in"/>
      <arg type="u" direction="out"/><arg type="(ia{sv}av)" direction="out"/>
    </method>
    <method name="GetGroupProperties">
      <arg type="ai" direction="in"/><arg type="as" direction="in"/>
      <arg type="a(ia{sv})" direction="out"/>
    </method>
    <method name="GetProperty">
      <arg type="i" direction="in"/><arg type="s" direction="in"/><arg type="v" direction="out"/>
    </method>
    <method name="Event">
      <arg type="i" direction="in"/><arg type="s" direction="in"/>
      <arg type="v" direction="in"/><arg type="u" direction="in"/>
    </method>
    <method name="EventGroup">
      <arg type="a(isvu)" direction="in"/><arg type="ai" direction="out"/>
    </method>
    <method name="AboutToShow"><arg type="i" direction="in"/><arg type="b" direction="out"/></method>
    <method name="AboutToShowGroup">
      <arg type="ai" direction="in"/><arg type="ai" direction="out"/><arg type="ai" direction="out"/>
    </method>
    <signal name="LayoutUpdated"><arg type="u"/><arg type="i"/></signal>
    <signal name="ItemsPropertiesUpdated"><arg type="a(ia{sv})"/><arg type="a(ias)"/></signal>
  </interface>
</node>
"""

# Menu item ids
_TOGGLE, _SEP, _PREFS, _QUIT, _UPDATE, _SEP2 = 1, 2, 3, 4, 5, 6


def _pixmaps():
    """White ARGB32 renderings: fallback when the shell can't find IconName
    (e.g. a Flatpak whose icon path is not visible on the host)."""
    try:
        import gi
        gi.require_version("GdkPixbuf", "2.0")
        from gi.repository import GdkPixbuf
    except (ImportError, ValueError):
        return []
    path = _SYMBOLIC_FILE
    if not os.path.exists(path):
        for base in ("/app/share", "/usr/share", os.path.expanduser("~/.local/share")):
            candidate = os.path.join(base, "icons", "hicolor", "symbolic", "apps", ICON_NAME + ".svg")
            if os.path.exists(candidate):
                path = candidate
                break
        else:
            return []
    out = []
    for size in (22, 44):
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file_at_size(path, size, size)
        except GLib.Error:
            continue
        if not pb.get_has_alpha():
            pb = pb.add_alpha(False, 0, 0, 0)
        w, h, stride = pb.get_width(), pb.get_height(), pb.get_rowstride()
        src = pb.get_pixels()
        argb = bytearray()
        for y in range(h):
            row = y * stride
            for x in range(w):
                a = src[row + x * 4 + 3]
                argb += bytes((a, 255, 255, 255))
        out.append((w, h, bytes(argb)))
    return out


class TrayIcon(GObject.Object):
    def __init__(self, app, window_getter):
        super().__init__()
        self.app = app
        self.get_window = window_getter
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.active = True
        self.revision = 1
        self._pixmaps = _pixmaps()
        node = Gio.DBusNodeInfo.new_for_xml(_XML)
        self._ids = [
            self.bus.register_object(SNI_PATH, node.lookup_interface("org.kde.StatusNotifierItem"),
                                     self._on_call, self._on_get, None),
            self.bus.register_object(MENU_PATH, node.lookup_interface("com.canonical.dbusmenu"),
                                     self._on_call, self._on_get, None),
        ]
        # Register now, and again whenever a watcher appears (shell restart).
        self.bus.signal_subscribe(
            "org.freedesktop.DBus", "org.freedesktop.DBus", "NameOwnerChanged",
            "/org/freedesktop/DBus", WATCHER, Gio.DBusSignalFlags.NONE,
            lambda *a: a[-1].unpack()[2] and self._register())
        self._register()

    def _register(self, *_):
        self.bus.call(WATCHER, "/StatusNotifierWatcher", WATCHER, "RegisterStatusNotifierItem",
                      GLib.Variant("(s)", (SNI_PATH,)), None, Gio.DBusCallFlags.NONE, -1,
                      None, None)

    # --- public ----------------------------------------------------------
    def set_active(self, active):
        if active == self.active:
            return
        self.active = active
        self._emit("org.kde.StatusNotifierItem", SNI_PATH, "NewStatus",
                   GLib.Variant("(s)", (self._status(),)))

    def refresh_menu(self):
        """Call when the bubble is shown/hidden, so the toggle label is right."""
        self.revision += 1
        self._emit("com.canonical.dbusmenu", MENU_PATH, "LayoutUpdated",
                   GLib.Variant("(ui)", (self.revision, 0)))

    # --- helpers ---------------------------------------------------------
    def _status(self):
        return "Active" if self.active else "Passive"

    def _emit(self, iface, path, name, params):
        try:
            self.bus.emit_signal(None, path, iface, name, params)
        except GLib.Error:
            pass

    def _toggle_bubble(self):
        window = self.get_window()
        if window is not None:
            window.toggle_from_tray()
        self.refresh_menu()

    def _items(self):
        window = self.get_window()
        shown = window is not None and window.get_visible()
        upd = getattr(self.app, "update", None)
        top = [(_UPDATE, {"label": GLib.Variant("s", f"⬆ Atualizar para {upd[0]}")}),
               (_SEP2, {"type": GLib.Variant("s", "separator")})] if upd else []
        return top + [
            (_TOGGLE, {"label": GLib.Variant("s", "Esconder balão" if shown else "Mostrar balão")}),
            (_SEP, {"type": GLib.Variant("s", "separator")}),
            (_PREFS, {"label": GLib.Variant("s", "Preferências")}),
            (_QUIT, {"label": GLib.Variant("s", "Sair")}),
        ]

    def _layout(self):
        children = [GLib.Variant("(ia{sv}av)", (i, props, [])) for i, props in self._items()]
        return (0, {"children-display": GLib.Variant("s", "submenu")}, children)

    # --- D-Bus -----------------------------------------------------------
    def _on_get(self, _conn, _sender, _path, iface, prop):
        if iface == "org.kde.StatusNotifierItem":
            values = {
                "Category": GLib.Variant("s", "ApplicationStatus"),
                "Id": GLib.Variant("s", "tunebubble"),
                "Title": GLib.Variant("s", "Tunebubble"),
                "Status": GLib.Variant("s", self._status()),
                "WindowId": GLib.Variant("i", 0),
                "IconName": GLib.Variant("s", ICON_NAME),
                "IconThemePath": GLib.Variant("s", _SRC_ICONS if os.path.isdir(_SRC_ICONS) else ""),
                "IconPixmap": GLib.Variant("a(iiay)", self._pixmaps),
                "OverlayIconName": GLib.Variant("s", ""),
                "AttentionIconName": GLib.Variant("s", ""),
                "ToolTip": GLib.Variant("(sa(iiay)ss)", ("", [], "Tunebubble", "")),
                "ItemIsMenu": GLib.Variant("b", False),
                "Menu": GLib.Variant("o", MENU_PATH),
            }
        else:
            values = {
                "Version": GLib.Variant("u", 3),
                "TextDirection": GLib.Variant("s", "ltr"),
                "Status": GLib.Variant("s", "normal"),
                "IconThemePath": GLib.Variant("as", []),
            }
        return values.get(prop)

    def _on_call(self, _conn, _sender, _path, iface, method, params, invocation):
        ret = None
        if iface == "org.kde.StatusNotifierItem":
            if method == "Activate":
                GLib.idle_add(lambda: self._toggle_bubble() and False)
        elif method == "GetLayout":
            ret = GLib.Variant("(u(ia{sv}av))", (self.revision, self._layout()))
        elif method == "GetGroupProperties":
            ids, _names = params.unpack()
            items = dict(self._items())
            ret = GLib.Variant("(a(ia{sv}))", ([(i, items[i]) for i in ids if i in items],))
        elif method == "GetProperty":
            item_id, name = params.unpack()
            value = dict(self._items()).get(item_id, {}).get(name, GLib.Variant("s", ""))
            ret = GLib.Variant("(v)", (value,))
        elif method == "Event":
            item_id, event, _data, _ts = params.unpack()
            if event == "clicked":
                GLib.idle_add(self._on_item, item_id)
        elif method == "EventGroup":
            for item_id, event, _data, _ts in params.unpack()[0]:
                if event == "clicked":
                    GLib.idle_add(self._on_item, item_id)
            ret = GLib.Variant("(ai)", ([],))
        elif method == "AboutToShow":
            ret = GLib.Variant("(b)", (True,))
        elif method == "AboutToShowGroup":
            ret = GLib.Variant("(aiai)", ([], []))
        invocation.return_value(ret)

    def _on_item(self, item_id):
        if item_id == _TOGGLE:
            self._toggle_bubble()
        elif item_id == _PREFS:
            self.app.activate_action("preferences", None)
        elif item_id == _QUIT:
            self.app.quit()
        elif item_id == _UPDATE:
            self.app.activate_action("open-update", None)
        return False
