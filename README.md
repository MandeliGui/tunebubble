# Tunebubble

Mini player flutuante para Linux: um balão sempre por cima das janelas mostrando
música, artista e capa do que está tocando no YouTube Music (ou em qualquer
player compatível com MPRIS).

## Rodar em desenvolvimento

Precisa de Python 3, PyGObject, GTK 4 e libadwaita (no Ubuntu:
`sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1`).

    python3 -m tunebubble

- Arraste o balão para mover.
- Clique com o botão direito para abrir Preferências ou Sair.
- Configurações ficam em `~/.config/tunebubble/settings.json`.

## Como funciona

- Navegadores e players publicam o que está tocando via **MPRIS** (D-Bus).
  O app escuta `org.mpris.MediaPlayer2.*` e mostra o player que está tocando.
- Modo "Só YouTube Music": usa `xesam:url` quando o player informa. Brave/Chrome
  **não** informam a URL, então nesses navegadores qualquer aba tocando aparece
  (inclusive YouTube comum).
- "Sempre por cima": o GTK4 não tem isso no Wayland nativo, então o app roda via
  X11/XWayland e pede `_NET_WM_STATE_ABOVE` ao gerenciador de janelas.

## Flatpak

    flatpak install flathub org.gnome.Platform//51 org.gnome.Sdk//51 org.flatpak.Builder
    flatpak run org.flatpak.Builder --user --install --force-clean build-dir io.github.MandeliGui.Tunebubble.yml
    flatpak run io.github.MandeliGui.Tunebubble

Publicação no Flathub: https://docs.flathub.org/docs/for-app-authors/submission

## Licença

MIT — veja [LICENSE](LICENSE).
