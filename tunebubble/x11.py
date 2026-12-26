"""Keep-above / sticky via EWMH, since GTK4 dropped gtk_window_set_keep_above.

Works on X11 sessions and on Wayland through XWayland (GDK_BACKEND=x11).
"""
import ctypes
import ctypes.util

_NET_WM_STATE_REMOVE, _NET_WM_STATE_ADD = 0, 1
_CLIENT_MESSAGE = 33
_SUBSTRUCTURE_NOTIFY = 1 << 19
_SUBSTRUCTURE_REDIRECT = 1 << 20


class _XClientMessageEvent(ctypes.Structure):
    _fields_ = [("type", ctypes.c_int), ("serial", ctypes.c_ulong),
                ("send_event", ctypes.c_int), ("display", ctypes.c_void_p),
                ("window", ctypes.c_ulong), ("message_type", ctypes.c_ulong),
                ("format", ctypes.c_int), ("data", ctypes.c_long * 5)]


class _XEvent(ctypes.Union):
    _fields_ = [("xclient", _XClientMessageEvent), ("pad", ctypes.c_long * 24)]


_lib = None


def _xlib():
    global _lib
    if _lib is None:
        path = ctypes.util.find_library("X11") or "libX11.so.6"
        lib = ctypes.CDLL(path)
        lib.XOpenDisplay.restype = ctypes.c_void_p
        lib.XOpenDisplay.argtypes = [ctypes.c_char_p]
        lib.XDefaultRootWindow.restype = ctypes.c_ulong
        lib.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
        lib.XInternAtom.restype = ctypes.c_ulong
        lib.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
        lib.XSendEvent.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int,
                                   ctypes.c_long, ctypes.POINTER(_XEvent)]
        lib.XFlush.argtypes = [ctypes.c_void_p]
        lib.XCloseDisplay.argtypes = [ctypes.c_void_p]
        lib.XTranslateCoordinates.restype = ctypes.c_int
        lib.XTranslateCoordinates.argtypes = [
            ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_int, ctypes.c_int,
            ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_ulong)]
        lib.XMoveWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_int]
        lib.XDefaultScreen.argtypes = [ctypes.c_void_p]
        lib.XDisplayWidth.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.XDisplayHeight.argtypes = [ctypes.c_void_p, ctypes.c_int]
        _lib = lib
    return _lib


_dpy = None


def _display():
    """A long-lived connection, used for the frequent position polling."""
    global _dpy
    if _dpy is None:
        try:
            _dpy = _xlib().XOpenDisplay(None) or None
        except OSError:
            _dpy = None
    return _dpy


def get_position(xid):
    """Absolute (x, y) of the window on the root window, or None."""
    dpy = _display()
    if not dpy:
        return None
    x = _xlib()
    ox, oy, child = ctypes.c_int(), ctypes.c_int(), ctypes.c_ulong()
    if not x.XTranslateCoordinates(dpy, xid, x.XDefaultRootWindow(dpy), 0, 0,
                                   ctypes.byref(ox), ctypes.byref(oy), ctypes.byref(child)):
        return None
    return ox.value, oy.value


def move(xid, px, py, width, height):
    """Move the window, keeping it fully inside the screen."""
    dpy = _display()
    if not dpy:
        return False
    x = _xlib()
    screen = x.XDefaultScreen(dpy)
    sw, sh = x.XDisplayWidth(dpy, screen), x.XDisplayHeight(dpy, screen)
    px = max(0, min(int(px), sw - width))
    py = max(0, min(int(py), sh - height))
    x.XMoveWindow(dpy, xid, px, py)
    x.XFlush(dpy)
    return True


def set_wm_state(xid, above, sticky):
    """Ask the window manager to set _NET_WM_STATE_ABOVE / _STICKY on xid."""
    try:
        x = _xlib()
    except OSError:
        return False
    dpy = x.XOpenDisplay(None)
    if not dpy:
        return False
    try:
        root = x.XDefaultRootWindow(dpy)
        wm_state = x.XInternAtom(dpy, b"_NET_WM_STATE", 0)
        for atom_name, on in ((b"_NET_WM_STATE_ABOVE", above),
                              (b"_NET_WM_STATE_STICKY", sticky)):
            ev = _XEvent()
            ev.xclient.type = _CLIENT_MESSAGE
            ev.xclient.send_event = 1
            ev.xclient.window = xid
            ev.xclient.message_type = wm_state
            ev.xclient.format = 32
            ev.xclient.data[0] = _NET_WM_STATE_ADD if on else _NET_WM_STATE_REMOVE
            ev.xclient.data[1] = x.XInternAtom(dpy, atom_name, 0)
            ev.xclient.data[3] = 1  # source: normal application
            x.XSendEvent(dpy, root, 0, _SUBSTRUCTURE_REDIRECT | _SUBSTRUCTURE_NOTIFY,
                         ctypes.byref(ev))
        x.XFlush(dpy)
        return True
    finally:
        x.XCloseDisplay(dpy)
