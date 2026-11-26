#!/bin/bash
# Dictate installer for Apple Silicon Macs. Double-click in Finder, or run: bash Install.command
# Builds Dictate.app from this folder, puts it into /Applications, optionally starts it at login,
# and walks through the three permissions it needs. Nothing is deleted: an old copy goes to the Trash.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DEST="/Applications/Dictate.app"
AGENT="$HOME/Library/LaunchAgents/local.bo.dictate.plist"

say() { printf '\n\033[1m%s\033[0m\n' "$*"; }
fail() { printf '\n\033[31m%s\033[0m\n' "$*" >&2; read -r -p "Press Enter to close…" _; exit 1; }

say "1/5  Checking the Mac"
[[ "$(uname -s)" == "Darwin" ]] || fail "macOS is required."
[[ "$(uname -m)" == "arm64" ]] || fail "An Apple Silicon Mac (M1–M4) is required. Intel is not supported."
echo "Apple Silicon: ok"

say "2/5  Looking for Python 3.12 (arm64)"
PYTHON_BIN="${PYTHON_BIN:-}"
for candidate in python3.12 /opt/homebrew/bin/python3.12 /usr/local/bin/python3.12; do
    if [[ -z "$PYTHON_BIN" ]] && command -v "$candidate" >/dev/null 2>&1; then PYTHON_BIN="$candidate"; fi
done
if [[ -z "$PYTHON_BIN" ]]; then
    fail "Python 3.12 not found. Install it one of these ways and run the installer again:
  • from python.org (macOS installer 3.12, universal2)
  • or in Terminal: brew install python@3.12"
fi
"$PYTHON_BIN" -c 'import platform,sys; assert sys.version_info[:2]==(3,12) and platform.machine()=="arm64"' \
    || fail "$PYTHON_BIN does not fit: Python 3.12 for arm64 is required (check that Terminal is not running under Rosetta)."
echo "Found: $PYTHON_BIN"

say "3/5  Building the app (a few minutes, internet is needed for libraries)"
BUILD_OUT="$(mktemp -d "${TMPDIR:-/tmp}/dictate-dist.XXXXXX")"
PYTHON_BIN="$PYTHON_BIN" DIST_DIR="$BUILD_OUT" bash "$HERE/build-mac.sh"
BUILT="$BUILD_OUT/Dictate.app"
[[ -d "$BUILT" ]] || fail "The build did not produce Dictate.app. See the build log in the .build-mac.* folder next to the installer."

say "4/5  Installing into Applications"
if [[ -e "$APP_DEST" ]]; then
    stamp="$(date +%H%M%S)"
    mv "$APP_DEST" "$HOME/.Trash/Dictate-before-install-$stamp.app"
    echo "The old version was moved to the Trash: Dictate-before-install-$stamp.app"
fi
ditto "$BUILT" "$APP_DEST"
xattr -cr "$APP_DEST"
echo "Installed: $APP_DEST"

say "5/5  Launch at login"
read -r -p "Launch Dictate at login? [y/N] " autostart
if [[ "$autostart" =~ ^[Yy]$ ]]; then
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
    echo "Launch at login is on. To turn it off: rm \"$AGENT\""
else
    echo "Launch at login is off."
fi

cat <<'TEXT'

Next, grant three permissions (once). Dictate opens a setup window that shows each one live;
you can also use System Settings → Privacy & Security:
  • Microphone       — turn Dictate on
  • Input Monitoring — click "+", add /Applications/Dictate.app, turn it on
  • Accessibility    — the same (needed to paste text)
Then open Dictate (it appears in the menu bar and as a capsule at the bottom of the screen).
The first launch downloads the recognition and translation models (about 4 GB); it takes a few minutes.
TEXT

open "x-apple.systempreferences:com.apple.preference.security?Privacy_ListenEvent" || true
open "$APP_DEST" || true
read -r -p "Done. Press Enter to close…" _
