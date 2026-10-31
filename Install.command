#!/bin/bash
# Dictate installer for Apple Silicon Macs. Double-click in Finder, or run: bash Install.command
# Builds Dictate.app from this folder, puts it into /Applications, optionally starts it at login,
# and walks through the three permissions it needs. Nothing is deleted: an old copy goes to the Trash.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DEST="/Applications/Dictate.app"
AGENT="$HOME/Library/LaunchAgents/local.bo.dictate.plist"

say() { printf '\n\033[1m%s\033[0m\n' "$*"; }
fail() { printf '\n\033[31m%s\033[0m\n' "$*" >&2; read -r -p "Нажми Enter, чтобы закрыть…" _; exit 1; }

say "1/5  Проверяю Mac"
[[ "$(uname -s)" == "Darwin" ]] || fail "Нужен macOS."
[[ "$(uname -m)" == "arm64" ]] || fail "Нужен Mac с Apple Silicon (M1–M4). Intel не поддерживается."
echo "Apple Silicon: ок"

say "2/5  Ищу Python 3.12 (arm64)"
PYTHON_BIN="${PYTHON_BIN:-}"
for candidate in python3.12 /opt/homebrew/bin/python3.12 /usr/local/bin/python3.12; do
    if [[ -z "$PYTHON_BIN" ]] && command -v "$candidate" >/dev/null 2>&1; then PYTHON_BIN="$candidate"; fi
done
if [[ -z "$PYTHON_BIN" ]]; then
    fail "Не найден Python 3.12. Установи его одним из способов и запусти установщик снова:
  • с сайта python.org (macOS installer 3.12, universal2)
  • или в Terminal: brew install python@3.12"
fi
"$PYTHON_BIN" -c 'import platform,sys; assert sys.version_info[:2]==(3,12) and platform.machine()=="arm64"' \
    || fail "$PYTHON_BIN не подходит: нужен Python 3.12 для arm64 (проверь, что Terminal не запущен через Rosetta)."
echo "Найден: $PYTHON_BIN"

say "3/5  Собираю приложение (несколько минут, нужен интернет для библиотек)"
BUILD_OUT="$(mktemp -d "${TMPDIR:-/tmp}/dictate-dist.XXXXXX")"
PYTHON_BIN="$PYTHON_BIN" DIST_DIR="$BUILD_OUT" bash "$HERE/build-mac.sh"
BUILT="$BUILD_OUT/Dictate.app"
[[ -d "$BUILT" ]] || fail "Сборка не создала Dictate.app. Журнал сборки смотри в папке .build-mac.* рядом с установщиком."

say "4/5  Ставлю в Applications"
if [[ -e "$APP_DEST" ]]; then
    stamp="$(date +%H%M%S)"
    mv "$APP_DEST" "$HOME/.Trash/Dictate-before-install-$stamp.app"
    echo "Старая версия перенесена в Корзину: Dictate-before-install-$stamp.app"
fi
ditto "$BUILT" "$APP_DEST"
xattr -cr "$APP_DEST"
echo "Установлено: $APP_DEST"

say "5/5  Автозапуск при входе в систему"
read -r -p "Запускать Dictate при входе в систему? [y/N] " autostart
if [[ "$autostart" =~ ^[YyДд]$ ]]; then
    mkdir -p "$HOME/Library/LaunchAgents"
    cat > "$AGENT" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key><string>local.bo.dictate</string>
    <key>ProgramArguments</key>
    <array><string>/usr/bin/open</string><string>-a</string><string>$APP_DEST</string></array>
    <key>RunAtLoad</key><true/>
</dict>
</plist>
PLIST
    echo "Автозапуск включён. Выключить: rm \"$AGENT\""
else
    echo "Автозапуск не включён."
fi

cat <<'TEXT'

Дальше нужно выдать три разрешения (один раз):
  System Settings → Privacy & Security:
  • Microphone      — включи Dictate
  • Input Monitoring — нажми «+», добавь /Applications/Dictate.app, включи
  • Accessibility    — то же самое (нужно для вставки текста)
Затем открой Dictate (он появится в строке меню и внизу экрана капсулой).
Первый запуск скачает модели распознавания и перевода (около 4 ГБ), это займёт несколько минут.
TEXT

open "x-apple.systempreferences:com.apple.preference.security?Privacy_ListenEvent" || true
open "$APP_DEST" || true
read -r -p "Готово. Нажми Enter, чтобы закрыть…" _
