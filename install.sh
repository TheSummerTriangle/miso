#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
[[ $EUID != 0 ]] || { echo 'Run as your desktop user, not root.'; exit 1; }
# Ubuntu/Kubuntu packages; install only missing runtime support.
if ! /usr/bin/python3 -c 'from PySide6.QtQuick import QQuickView; from PySide6.QtWidgets import QApplication' >/dev/null 2>&1 || ! dpkg -s qml6-module-qtcore qml6-module-qtquick-controls python3-dbus >/dev/null 2>&1; then
  sudo apt install -y python3-pyside6.qtquick python3-pyside6.qtwidgets qml6-module-qtcore qml6-module-qtquick qml6-module-qtquick-controls qml6-module-qtquick-window qml6-module-qtqml-workerscript qml6-module-qtquick-templates python3-dbus
fi
base="$HOME/.local/share/miso-companion"
mkdir -p "$HOME/.local/bin" "$HOME/.local/share/applications" "$base"
if [[ -f "$base/miso.py" ]]; then
  backup=$(mktemp -d "$HOME/.local/share/miso-companion-backup.XXXXXX")
  cp -a "$base/." "$backup/"
  printf 'Previous application backed up to %s\n' "$backup"
fi
cp -a contents miso.py awareness.py LICENSE README.md VERSION "$base/"
cat > "$HOME/.local/bin/miso" <<'LAUNCH'
#!/usr/bin/env bash
exec /usr/bin/python3 "$HOME/.local/share/miso-companion/miso.py" "$@"
LAUNCH
chmod +x "$HOME/.local/bin/miso"
cat > "$HOME/.local/share/applications/org.thesummertriangle.miso-companion.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Miso Companion
Exec="$HOME/.local/bin/miso"
Icon=$base/contents/images/idle.svg
Terminal=false
Categories=Utility;
DESKTOP
if [[ ${1:-} == --autostart ]]; then
  mkdir -p "$HOME/.config/autostart"
  cp "$HOME/.local/share/applications/org.thesummertriangle.miso-companion.desktop" "$HOME/.config/autostart/"
fi
printf 'Installed. Launch Miso Companion from the application menu or run %s\n' "$HOME/.local/bin/miso"
