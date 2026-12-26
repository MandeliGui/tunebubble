"""A label that scrolls its text once when it doesn't fit, then rests at the
start; hovering it scrolls it again."""
from gi.repository import GLib, Gtk


class Marquee(Gtk.Stack):
    GAP = 48        # px between the end of the text and its repeat
    SPEED = 32      # px per second
    DELAY = 2500    # ms to wait before scrolling a new title

    def __init__(self, css_class):
        super().__init__(hexpand=True, hhomogeneous=True, vhomogeneous=True,
                         transition_type=Gtk.StackTransitionType.NONE)
        # Resting state: normal label with "…"
        self.rest = Gtk.Label(xalign=0, ellipsize=3)  # Pango.EllipsizeMode.END
        self.rest.add_css_class(css_class)
        # Moving state: text + gap + text, scrolled so the end wraps to the start
        self.first = Gtk.Label(xalign=0)
        self.second = Gtk.Label(xalign=0)
        for lbl in (self.first, self.second):
            lbl.add_css_class(css_class)
        strip = Gtk.Box(spacing=self.GAP)
        strip.append(self.first)
        strip.append(self.second)
        self.scroller = Gtk.ScrolledWindow(child=strip, propagate_natural_height=True,
                                           hscrollbar_policy=Gtk.PolicyType.EXTERNAL,
                                           vscrollbar_policy=Gtk.PolicyType.NEVER)
        self.scroller.set_can_target(False)  # no wheel scrolling / scrollbars
        self.add_named(self.rest, "rest")
        self.add_named(self.scroller, "move")
        self.set_visible_child_name("rest")

        hover = Gtk.EventControllerMotion()
        hover.connect("enter", lambda *_: self.play())
        self.add_controller(hover)

        self._delay_id = 0
        self._tick_id = 0
        self._start = None

    def set_text(self, text):
        if text == self.rest.get_label():
            return
        for lbl in (self.rest, self.first, self.second):
            lbl.set_label(text)
        self.stop()
        if self._delay_id:
            GLib.source_remove(self._delay_id)
        self._delay_id = GLib.timeout_add(self.DELAY, self._delayed_play)

    def _delayed_play(self):
        self._delay_id = 0
        self.play()
        return False

    def _text_width(self):
        return self.first.measure(Gtk.Orientation.HORIZONTAL, -1)[1]

    def play(self):
        if self._tick_id or self.get_width() <= 0 or self._text_width() <= self.get_width():
            return
        self.set_visible_child_name("move")
        self.scroller.get_hadjustment().set_value(0)
        self._start = None
        self._tick_id = self.add_tick_callback(self._tick)

    def _tick(self, _widget, clock):
        now = clock.get_frame_time() / 1_000_000
        if self._start is None:
            self._start = now
        distance = self._text_width() + self.GAP
        x = (now - self._start) * self.SPEED
        if x >= distance:  # the repeat reached the start: rest there
            self._tick_id = 0
            self.stop()
            return GLib.SOURCE_REMOVE
        self.scroller.get_hadjustment().set_value(x)
        return GLib.SOURCE_CONTINUE

    def stop(self):
        if self._tick_id:
            self.remove_tick_callback(self._tick_id)
            self._tick_id = 0
        self.scroller.get_hadjustment().set_value(0)
        self.set_visible_child_name("rest")
