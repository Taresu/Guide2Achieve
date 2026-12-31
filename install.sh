#!/bin/sh
# Installs Guide2Achieve on Linux (or updates it) and opens it. No administrator rights needed.
#   curl -LsSf https://raw.githubusercontent.com/Taresu/Guide2Achieve/main/install.sh | sh
# What it does: 1) installs uv, which brings Python, if missing; 2) installs the latest release of the app;
# 3) adds it to the applications menu; 4) opens it.
# Remove: uv tool uninstall guide2achieve; rm ~/.local/share/applications/guide2achieve.desktop
set -eu

REPO="Taresu/Guide2Achieve"
UV_VERSION="0.14.0" # fixed, so a new uv installer never reaches this script unseen

say() { # English, Portuguese
  case "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}" in
    pt*) printf '%s\n' "$2" ;;
    *) printf '%s\n' "$1" ;;
  esac
}

find_uv() {
  if command -v uv >/dev/null 2>&1; then
    command -v uv
  elif [ -x "$HOME/.local/bin/uv" ]; then
    echo "$HOME/.local/bin/uv"
  fi
}

app_source() {
  if [ -n "${GUIDE2ACHIEVE_SOURCE:-}" ]; then # tests: a folder or another zip
    echo "$GUIDE2ACHIEVE_SOURCE"
    return
  fi
  tag=$(curl -LsSf "https://api.github.com/repos/$REPO/releases?per_page=1" 2>/dev/null |
    sed -n 's/.*"tag_name": *"\([^"]*\)".*/\1/p' | head -n 1) || tag=""
  if [ -n "$tag" ]; then
    echo "https://github.com/$REPO/archive/refs/tags/$tag.zip"
  else
    echo "https://github.com/$REPO/archive/refs/heads/main.zip"
  fi
}

main() {
  if [ "$(uname -s)" != "Linux" ]; then
    say "This installer is for Linux. On Windows, see https://github.com/$REPO" \
      "Este instalador é para Linux. No Windows, veja https://github.com/$REPO"
    exit 1
  fi

  uv=$(find_uv)
  if [ -z "$uv" ]; then
    say "[1/3] Installing uv, which brings Python..." "[1/3] Instalando o uv, que traz o Python..."
    curl -LsSf "https://astral.sh/uv/$UV_VERSION/install.sh" | sh >/dev/null 2>&1 || true
    uv=$(find_uv)
    if [ -z "$uv" ]; then
      say "Could not install uv. Install it from https://docs.astral.sh/uv/ and run this again." \
        "Não foi possível instalar o uv. Instale por https://docs.astral.sh/uv/ e rode este comando de novo."
      exit 1
    fi
  else
    say "[1/3] uv is already installed." "[1/3] O uv já está instalado."
  fi

  say "[2/3] Installing Guide2Achieve. The first time can take a few minutes..." \
    "[2/3] Instalando o Guide2Achieve. Na primeira vez, pode levar alguns minutos..."
  # pynput only needs evdev for a backend this app doesn't use, and building it needs a C compiler
  overrides=$(mktemp)
  echo "evdev ; sys_platform == 'never'" >"$overrides"
  "$uv" tool install --quiet --force --reinstall --python 3.13 --overrides "$overrides" "guide2achieve @ $(app_source)"
  rm -f "$overrides"
  bin="$("$uv" tool dir --bin)/guide2achieve"
  python="$("$uv" tool dir)/guide2achieve/bin/python"

  say "[3/3] Adding it to the applications menu..." "[3/3] Criando o atalho no menu de aplicativos..."
  data="${XDG_DATA_HOME:-$HOME/.local/share}"
  icon="$data/icons/hicolor/256x256/apps/guide2achieve.png"
  mkdir -p "$data/applications" "$(dirname "$icon")"
  cp "$("$python" -c 'import guide2achieve, pathlib; print(pathlib.Path(guide2achieve.__file__).parent / "assets" / "app.png")')" "$icon" 2>/dev/null || true # the icon is optional
  cat >"$data/applications/guide2achieve.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Guide2Achieve
Comment=Trophy notifications for your Steam achievements
Comment[pt_BR]=Notificações de troféu para suas conquistas da Steam
Exec="$bin"
Icon=$icon
Terminal=false
Categories=Game;Utility;
DESKTOP

  if [ "${XDG_SESSION_TYPE:-}" = "wayland" ]; then
    say "Note: Wayland isn't supported yet. Log in with an X11 (Xorg) session to use the app." \
      "Aviso: o Wayland ainda não é suportado. Entre com uma sessão X11 (Xorg) para usar o app."
  fi
  if ! PATH="$PATH:/sbin:/usr/sbin" ldconfig -p 2>/dev/null | grep -q libxcb-cursor; then
    say "Note: the app needs libxcb-cursor. On Ubuntu, Mint or Debian: sudo apt install libxcb-cursor0" \
      "Aviso: o app precisa da libxcb-cursor. No Ubuntu, Mint ou Debian: sudo apt install libxcb-cursor0"
  fi

  if [ -z "${GUIDE2ACHIEVE_NO_START:-}" ]; then
    nohup "$bin" >/dev/null 2>&1 </dev/null &
  fi
  say "Done! Look for the trophy in the system tray. Next time, open Guide2Achieve from the applications menu." \
    "Pronto! Procure o troféu na bandeja do sistema. Da próxima vez, abra o Guide2Achieve pelo menu de aplicativos."
}

main # last line: an interrupted download runs nothing
