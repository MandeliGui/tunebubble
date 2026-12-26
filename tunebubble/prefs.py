"""Preferences window."""
from gi.repository import Adw, Gdk, Gtk


class PreferencesWindow(Adw.PreferencesWindow):
    def __init__(self, parent, config):
        super().__init__(title="Preferências", modal=False, search_enabled=False)
        if parent is not None:
            self.set_transient_for(parent)
        self.config = config
        page = Adw.PreferencesPage()
        self.add(page)

        look = Adw.PreferencesGroup(title="Aparência")
        page.add(look)
        look.add(self._scale_row("Opacidade da janela", "opacity", 10, 100))
        look.add(self._color_row("Cor de fundo", "bg_color"))
        look.add(self._color_row("Cor do texto", "fg_color"))
        look.add(self._color_row("Cor de destaque", "accent_color"))
        look.add(self._spin_row("Arredondamento", "corner_radius", 0, 40))
        look.add(self._spin_row("Largura", "width", 220, 640, step=10))
        look.add(self._spin_row("Tamanho da capa", "art_size", 32, 160, step=4))
        look.add(self._switch_row("Mostrar capa", "show_art"))
        look.add(self._switch_row("Mostrar botões", "show_controls"))
        look.add(self._switch_row("Mostrar progresso", "show_progress"))
        from .visualizer import available
        viz = self._switch_row("Visualizador de áudio", "show_visualizer",
                               "Barras que dançam com a música" if available()
                               else "Indisponível: instale o GStreamer (gstreamer1.0-plugins-good)")
        viz.set_sensitive(available())
        look.add(viz)

        behavior = Adw.PreferencesGroup(title="Comportamento")
        page.add(behavior)
        behavior.add(self._switch_row(
            "Sempre por cima", "keep_above",
            "No Wayland, só vale depois de reabrir o app"))
        behavior.add(self._switch_row("Esconder quando pausado", "hide_when_paused"))
        behavior.add(self._switch_row("Ícone na barra superior", "show_tray",
                                      "Mostrar/esconder o balão, preferências e sair"))
        behavior.add(self._source_row())

        from . import __version__
        from .update import managed_by_store
        updates = Adw.PreferencesGroup(title="Atualizações")
        page.add(updates)
        self.version_row = Adw.ActionRow(title=f"Versão {__version__}",
                                         subtitle="Você está na versão mais recente")
        self.update_btn = Gtk.Button(label="Baixar", valign=Gtk.Align.CENTER,
                                     action_name="app.open-update", visible=False)
        self.update_btn.add_css_class("suggested-action")
        self.version_row.add_suffix(self.update_btn)
        updates.add(self.version_row)
        if managed_by_store():
            self.version_row.set_subtitle("Atualizado pela loja de aplicativos")
        else:
            updates.add(self._switch_row("Verificar atualizações", "check_updates",
                                         "Consulta o GitHub ao abrir e uma vez por dia"))

        app_group = Adw.PreferencesGroup()
        page.add(app_group)
        quit_btn = Gtk.Button(label="Sair", valign=Gtk.Align.CENTER,
                              action_name="app.quit")
        quit_btn.add_css_class("destructive-action")
        quit_row = Adw.ActionRow(title="Fechar o Tunebubble",
                                 subtitle="O balão some até você abrir o app de novo")
        quit_row.add_suffix(quit_btn)
        app_group.add(quit_row)

    def show_update(self, version):
        self.version_row.set_subtitle(f"Nova versão disponível: {version}")
        self.update_btn.set_visible(True)

    def _switch_row(self, title, key, subtitle=None):
        row = Adw.SwitchRow(title=title, active=self.config[key])
        if subtitle:
            row.set_subtitle(subtitle)
        row.connect("notify::active", lambda r, _p: self.config.set(key, r.get_active()))
        return row

    def _spin_row(self, title, key, lo, hi, step=1):
        row = Adw.SpinRow.new_with_range(lo, hi, step)
        row.set_title(title)
        row.set_value(self.config[key])
        row.connect("notify::value", lambda r, _p: self.config.set(key, int(r.get_value())))
        return row

    def _scale_row(self, title, key, lo, hi):
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, lo, hi, 1)
        scale.set_value(self.config[key])
        scale.set_draw_value(True)
        scale.set_value_pos(Gtk.PositionType.LEFT)
        scale.set_format_value_func(lambda _s, v: f"{int(v)}%")
        scale.set_hexpand(True)
        scale.set_size_request(180, -1)
        scale.connect("value-changed", lambda s: self.config.set(key, int(s.get_value())))
        row = Adw.ActionRow(title=title)
        row.add_suffix(scale)
        return row

    def _color_row(self, title, key):
        rgba = Gdk.RGBA()
        rgba.parse(self.config[key])
        button = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog(with_alpha=True),
                                       rgba=rgba, valign=Gtk.Align.CENTER)
        button.connect("notify::rgba",
                       lambda b, _p: self.config.set(key, b.get_rgba().to_string()))
        row = Adw.ActionRow(title=title)
        row.add_suffix(button)
        row.set_activatable_widget(button)
        return row

    def _source_row(self):
        options = [("ytmusic", "Só YouTube Music"), ("any", "Qualquer player")]
        row = Adw.ComboRow(title="Mostrar música de",
                           model=Gtk.StringList.new([label for _, label in options]))
        keys = [k for k, _ in options]
        row.set_selected(keys.index(self.config["source"]) if self.config["source"] in keys else 0)
        row.connect("notify::selected",
                    lambda r, _p: self.config.set("source", keys[r.get_selected()]))
        return row
