#!/usr/bin/env bash
# Pack a built Dictate.app into a styled Dictate.dmg: background, arrow, icons in place.
# Usage: bash make-dmg.sh [path/to/Dictate.app] [output.dmg]
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP="${1:-$HERE/dist/Dictate.app}"
OUT="${2:-$HERE/Dictate.dmg}"
PYTHON_BIN="${PYTHON_BIN:-python3.12}"
[[ -d "$APP" ]] || { echo "$APP not found — build first: bash build-mac.sh" >&2; exit 1; }
[[ ! -e "$OUT" ]] || { echo "$OUT already exists — move it away and run again." >&2; exit 1; }

VENV="$HERE/.venv-dmg"
if [[ ! -x "$VENV/bin/python" ]]; then
    "$PYTHON_BIN" -m venv "$VENV"
    "$VENV/bin/python" -m pip install -q dmgbuild pillow
fi
WORK="$(mktemp -d "${TMPDIR:-/tmp}/dictate-dmg.XXXXXX")"
"$VENV/bin/python" "$HERE/dmg/make_background.py" "$WORK/background.tiff"
"$VENV/bin/python" -m dmgbuild -s "$HERE/dmg/settings.py" \
    -D app="$APP" -D background="$WORK/background.tiff" -D icon="$HERE/logo/dictate.icns" \
    "Dictate" "$OUT"
echo "Done: $OUT"
