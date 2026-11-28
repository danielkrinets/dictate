#!/usr/bin/env bash
# Вешает горячую клавишу GNOME на команду «dictate --toggle».
# Перехватить клавишу самой программой на Wayland нельзя без root (/dev/input),
# поэтому клавишу держит GNOME, а программа получает команду по сокету.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Ctrl+Alt+D в Ubuntu занят системой (show-desktop, проверено 10.09.2026),
# поэтому по умолчанию берём Super+Alt+D — свободна.
KEY="<Super><Alt>d"
NAME="dictate toggle"
SLOT="custom-dictate"

usage() {
  cat <<USAGE
setup-hotkey-linux.sh — назначить клавишу для диктовки (GNOME)

  ./setup-hotkey-linux.sh                     назначить $KEY
  ./setup-hotkey-linux.sh --key "<Super>d"    назначить свою клавишу
  ./setup-hotkey-linux.sh --show              показать, что назначено сейчас
  ./setup-hotkey-linux.sh --remove            снять назначение
  ./setup-hotkey-linux.sh --help              эта справка
USAGE
}

ACTION=set
while [[ $# -gt 0 ]]; do
  case "$1" in
    --help|-h) usage; exit 0 ;;
    --key) KEY="${2:-}"; [[ -n "$KEY" ]] || { echo "--key требует значение, например \"<Super>d\"" >&2; exit 2; }; shift 2 ;;
    --show) ACTION=show; shift ;;
    --remove) ACTION=remove; shift ;;
    *) echo "setup-hotkey-linux.sh: не понимаю аргумент «$1» (см. --help)" >&2; exit 2 ;;
  esac
done

command -v gsettings >/dev/null || { echo "gsettings не найден — это не GNOME?" >&2; exit 3; }

BASE=org.gnome.settings-daemon.plugins.media-keys
PATHK="/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/$SLOT/"
LIST="$(gsettings get $BASE custom-keybindings)"

case "$ACTION" in
  show)
    echo "список привязок: $LIST"
    if [[ "$LIST" == *"$SLOT"* ]]; then
      gsettings get "$BASE.custom-keybinding:$PATHK" name
      gsettings get "$BASE.custom-keybinding:$PATHK" command
      gsettings get "$BASE.custom-keybinding:$PATHK" binding
    else
      echo "привязки dictate нет"
    fi
    ;;
  remove)
    NEW="$(python3 - "$LIST" "$PATHK" <<'PY'
import ast, sys
lst = ast.literal_eval(sys.argv[1]) if sys.argv[1] not in ("@as []", "[]") else []
print(repr([p for p in lst if p != sys.argv[2]]))
PY
)"
    gsettings set $BASE custom-keybindings "$NEW"
    echo "привязка снята; список теперь: $(gsettings get $BASE custom-keybindings)"
    ;;
  set)
    CMD="$HERE/.venv-linux/bin/python $HERE/dictate_linux.py --toggle"
    gsettings set "$BASE.custom-keybinding:$PATHK" name "$NAME"
    gsettings set "$BASE.custom-keybinding:$PATHK" command "$CMD"
    gsettings set "$BASE.custom-keybinding:$PATHK" binding "$KEY"
    NEW="$(python3 - "$LIST" "$PATHK" <<'PY'
import ast, sys
raw = sys.argv[1]
lst = [] if raw in ("@as []", "[]") else ast.literal_eval(raw)
if sys.argv[2] not in lst: lst.append(sys.argv[2])
print(repr(lst))
PY
)"
    gsettings set $BASE custom-keybindings "$NEW"
    echo "назначено: $KEY → $CMD"
    ;;
esac
