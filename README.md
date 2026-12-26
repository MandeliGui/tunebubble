<p align="center">
  <img src="docs/banner.png" alt="Tunebubble" width="800">
</p>

Um mini player flutuante para **Linux, Windows e macOS**: um balãozinho **sempre por cima das janelas**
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

## 🐧 Linux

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

## 🪟 Windows (beta)

Windows 10 ou 11.

1. Baixe o [**Tunebubble-Setup.exe**](https://github.com/MandeliGui/tunebubble/releases/latest/download/Tunebubble-Setup.exe).
2. Abra o instalador. Como o app não é assinado, o Windows pode mostrar
   **"O Windows protegeu o computador"**: clique em **Mais informações → Executar assim mesmo**.
3. Instale (não precisa de administrador). Dá para marcar **"Abrir ao iniciar o Windows"**.

O ícone fica na **bandeja**, perto do relógio.

## 🍎 macOS (beta)

macOS 12 ou mais novo, Mac com chip Apple (M1 ou mais novo).

1. Baixe o [**Tunebubble-macOS.dmg**](https://github.com/MandeliGui/tunebubble/releases/latest/download/Tunebubble-macOS.dmg),
   abra e arraste o **Tunebubble** para **Aplicativos**.
2. Na primeira vez, o macOS avisa que não pode verificar o app (ele não é assinado pela Apple).
   Vá em **Ajustes do Sistema → Privacidade e Segurança**, role até o aviso do Tunebubble e
   clique em **Abrir mesmo assim**.
3. O ícone fica na **barra de menus**, no topo da tela (o app não aparece no Dock).

> O macOS não tem uma forma oficial de ler a música que está tocando. O Tunebubble usa o
> [MediaRemote Adapter](https://github.com/ungive/mediaremote-adapter) e, se ele parar de funcionar,
> recorre ao AppleScript (Spotify, Música e YouTube Music no Chrome/Brave/Edge). Nesse caso o macOS
> pede permissão de **Automação**, e no navegador é preciso ativar uma vez
> **Visualizar → Desenvolvedor → Permitir JavaScript de Eventos Apple**.
> O visualizador de áudio ainda não está disponível no macOS.

---

## 🔄 Como atualizar

O Tunebubble **avisa sozinho** quando sai uma versão nova: uma notificação com o botão
**Baixar**, um item no menu do ícone e uma linha nas preferências. Dá para desligar em
⚙️ → **Verificar atualizações**.

Para atualizar, feche o Tunebubble, baixe a versão nova e instale **por cima**:
suas configurações são mantidas.

- **Linux (.deb):** baixe o `tunebubble.deb` novo e dê dois cliques, ou
  `sudo apt install ./tunebubble.deb`
- **Windows:** rode o `Tunebubble-Setup.exe` novo
- **macOS:** arraste o app novo do `.dmg` para Aplicativos e substitua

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
sudo apt remove tunebubble        # Linux, se instalou pelo .deb
./install.sh --uninstall          # Linux, se instalou pelo script
```

- **Windows:** Configurações → Aplicativos → Tunebubble → Desinstalar
- **macOS:** arraste o Tunebubble de Aplicativos para o Lixo

---

## 🛠️ Desenvolvimento

```bash
git clone https://github.com/MandeliGui/tunebubble.git
cd tunebubble
python3 -m tunebubble                     # versão Linux (GTK)

pip install -r requirements-qt.txt        # versão Windows/macOS (Qt)
python -m tunebubble_qt                   # também roda no Linux, para testar
```

O projeto tem duas interfaces com o mesmo visual e as mesmas configurações:
**`tunebubble/`** (GTK, Linux) e **`tunebubble_qt/`** (Qt, Windows e macOS).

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
| `tunebubble/update.py` | Aviso de versão nova (compartilhado) |
| `tunebubble_qt/media/` | Fonte da música no Windows (GSMTC) e no macOS (MediaRemote/AppleScript) |
| `packaging/build-deb.sh` | Gera o `.deb` em `dist/` |
| `packaging/windows/`, `packaging/macos/` | Instalador do Windows e `.dmg` do macOS |
| `io.github.MandeliGui.Tunebubble.yml` | Manifesto do Flatpak |

**Gerar uma versão:** atualize `__version__` em `tunebubble/__init__.py` e a
`<release>` no metainfo, depois `git tag v0.1.0 && git push --tags`. O GitHub
Actions gera o `.deb`, o instalador do Windows e o `.dmg` do macOS e publica a Release.
Para testar os instaladores sem publicar versão, rode o workflow **Release** manualmente
(aba Actions → Release → Run workflow): eles ficam disponíveis para download na execução.

Contribuições são bem-vindas! Veja o [guia de contribuição](CONTRIBUTING.md).

---

## 📄 Licença

[MIT](LICENSE). Tunebubble não tem relação com o Google nem com o YouTube.
