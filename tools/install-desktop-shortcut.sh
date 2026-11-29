#!/usr/bin/env bash
set -euo pipefail
APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET="$HOME/.local/share/applications"
mkdir -p "$TARGET"
cat > "$TARGET/cform.desktop" <<EOD
[Desktop Entry]
Version=1.0
Type=Application
Name=C Foundry — Vim + GCC
Comment=Real Vim + GCC, offline C programming progress
Exec=/usr/bin/env bash "$APP_DIR/start.sh"
Icon=$APP_DIR/web/assets/icon.svg
Terminal=true
Categories=Education;Development;
StartupNotify=false
EOD
chmod +x "$TARGET/cform.desktop"
echo "Installed desktop shortcut: $TARGET/cform.desktop"
echo "Find 'C Foundry — Vim + GCC' in Ubuntu's application launcher."
