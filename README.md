<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo-dark.svg">
    <img src="docs/logo-light.svg" alt="Tunebubble" width="420">
  </picture>
</p>

Um mini player flutuante para Linux: um balãozinho **sempre por cima das janelas**
mostrando a **música, o artista e a capa** do que está tocando no **YouTube Music**
(ou em qualquer player compatível, como Spotify, VLC, Rhythmbox…).

- ⏯️ Botões de voltar, play/pause e avançar
- 📊 Barra de progresso
- 🎚️ Visualizador de áudio opcional: barras que dançam com a música
- 🔝 Ícone na barra superior para mostrar/esconder o balão
- 🎨 Personalizável: cores, opacidade, tamanho, arredondamento e o que aparece
- 📌 Lembra onde você deixou o balão
- 🙈 Some sozinho quando nada está tocando

---

## 📸 Como fica

<p align="center">
  <img src="docs/screenshots/demo.gif" alt="Demonstração: arrastar o balão, ajustar opacidade, cores, cantos, largura e tamanho da capa" width="800">
</p>

<p align="center">
  <img src="docs/screenshots/bubble.png" alt="O balão do Tunebubble com capa, música, artista, botões e visualizador de áudio" width="360">
</p>

O balão fica por cima de qualquer janela, enquanto você trabalha:

<p align="center">
  <img src="docs/screenshots/desktop.png" alt="Tunebubble flutuando sobre o editor de código" width="800">
</p>

<details>
<summary>⚙️ Tela de preferências</summary>
<p align="center">
  <img src="docs/screenshots/preferences.png" alt="Preferências do Tunebubble: opacidade, cores, tamanho, visualizador e comportamento" width="420">
</p>
</details>

---

## 📦 Instalação

### Requisitos

Ubuntu **24.04** ou mais novo, Debian **13**, Linux Mint **22**, Pop!_OS **24.04**,
ou outra distro com GTK 4.10+ e libadwaita 1.4+.

### Opção 1: pacote `.deb` com apt (Ubuntu, Debian, Mint, Pop!_OS)

**Jeito mais fácil:** baixe o
[**tunebubble.deb**](https://github.com/MandeliGui/tunebubble/releases/latest/download/tunebubble.deb)
e dê dois cliques nele. A Central de Aplicativos abre e é só clicar em **Instalar**.

Ou pelo terminal, com o apt, que já puxa as dependências:

```bash
wget https://github.com/MandeliGui/tunebubble/releases/latest/download/tunebubble.deb
sudo apt install ./tunebubble.deb
```

Pronto: procure **Tunebubble** no menu de aplicativos.

> Ao atualizar, repita os dois comandos com a nova versão.

### Opção 2: script de instalação (sem sudo, qualquer distro)

```bash
# 1. dependências (Ubuntu/Debian/Mint)
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 git

# 2. baixar e instalar só para o seu usuário
git clone https://github.com/MandeliGui/tunebubble.git
cd tunebubble
./install.sh
```

Para abrir junto com o sistema, use `./install.sh --autostart`.

<details>
<summary>Dependências em outras distros</summary>

| Distro | Comando |
|---|---|
| Fedora | `sudo dnf install python3-gobject gtk4 libadwaita` |
| Arch / Manjaro | `sudo pacman -S python-gobject gtk4 libadwaita` |
| openSUSE | `sudo zypper install python3-gobject typelib-1_0-Gtk-4_0 typelib-1_0-Adw-1` |

</details>

### Opção 3: Flathub

Em breve.

---

## ▶️ Como usar

1. Abra o **Tunebubble** pelo menu de aplicativos.
2. Dê play no [YouTube Music](https://music.youtube.com) no navegador.
3. O balão aparece com a música atual.

- **Mover:** arraste o balão para onde quiser. Ele volta pro mesmo lugar na próxima vez.
- **Configurar:** clique na ⚙️ engrenagem no canto do balão.
- **Fechar:** ⚙️ → **Sair**, ou `Ctrl+Q` com o balão selecionado.

### Preferências

| Opção | O que faz |
|---|---|
| Opacidade da janela | Deixa o balão inteiro mais transparente |
| Cores | Fundo, texto/botões e cor da barra de progresso |
| Arredondamento, largura, capa | Tamanho e formato do balão |
| Mostrar capa / botões / progresso | Esconde o que você não quer ver |
| Visualizador de áudio | Barras com as frequências da música (desligado por padrão) |
| Ícone na barra superior | Mostrar/esconder o balão, preferências e sair (ligado por padrão) |
| Sempre por cima | Mantém o balão acima das outras janelas |
| Esconder quando pausado | Some ao pausar, volta ao dar play |
| Mostrar música de | Só YouTube Music, ou qualquer player |

As configurações ficam em `~/.config/tunebubble/settings.json`.

---

## ❓ Problemas comuns

**O balão não aparece.**
Confirme que tem música tocando *agora*. Com nada tocando, o app mostra
"Nada tocando" ao ser aberto e depois some.

**Aparece vídeo do YouTube normal, não só do YouTube Music.**
Brave, Chrome e outros navegadores baseados no Chromium não informam qual site
está tocando, então qualquer aba com mídia é aceita. No Firefox e nos apps de
desktop do YouTube Music a detecção é exata.

**Não fica por cima das janelas (Wayland).**
O app usa XWayland para isso. Verifique se "Sempre por cima" está ligado e reabra o app.

**Apareceu um ícone de microfone na barra superior.**
É o visualizador de áudio: para desenhar as barras ele "escuta" o som que sai do
computador (não o microfone), e o GNOME mostra esse aviso para qualquer captura de
áudio. Desligue o visualizador nas preferências para o ícone sumir.

**O ícone na barra superior não aparece.**
No GNOME ele precisa da extensão AppIndicator, que já vem no Ubuntu. Em outras distros:
`sudo apt install gnome-shell-extension-appindicator` (ou instale pelo site de extensões).

**A capa não aparece.**
Algumas páginas não mandam a capa para o sistema. Troque de música para testar.

---

## 🗑️ Desinstalar

```bash
sudo apt remove tunebubble        # se instalou pelo .deb
./install.sh --uninstall          # se instalou pelo script
```

---

## 🛠️ Desenvolvimento

```bash
git clone https://github.com/MandeliGui/tunebubble.git
cd tunebubble
python3 -m tunebubble
```

Como funciona: navegadores e players publicam o que está tocando via **MPRIS**
(D-Bus). O Tunebubble escuta `org.mpris.MediaPlayer2.*` e mostra o player ativo.
O "sempre por cima" usa `_NET_WM_STATE_ABOVE` via X11/XWayland, já que o GTK4 não
oferece isso no Wayland.

| Arquivo | Papel |
|---|---|
| `tunebubble/mpris.py` | Descobre o que está tocando |
| `tunebubble/window.py` | O balão (layout, estilo, capa, controles) |
| `tunebubble/prefs.py` | Tela de preferências |
| `tunebubble/x11.py` | Sempre por cima e posição |
| `tunebubble/tray.py` | Ícone na barra superior (StatusNotifierItem) |
| `tunebubble/visualizer.py` | Visualizador de áudio (GStreamer) |
| `packaging/build-deb.sh` | Gera o `.deb` em `dist/` |
| `io.github.MandeliGui.Tunebubble.yml` | Manifesto do Flatpak |

**Gerar uma versão:** atualize `__version__` em `tunebubble/__init__.py` e a
`<release>` no metainfo, depois `git tag v0.1.0 && git push --tags`. O GitHub
Actions gera o `.deb` e publica a Release.

Contribuições são bem-vindas: abra uma issue ou um pull request.

---

## 📄 Licença

[MIT](LICENSE). Tunebubble não tem relação com o Google nem com o YouTube.
