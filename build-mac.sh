#!/usr/bin/env bash
# Run on the target Mac. Cross-compiling an MLX .app from Linux is unsupported.
set -euo pipefail

if [[ "$(uname -s)" != "Darwin" || "$(uname -m)" != "arm64" ]]; then
    echo "Нужен Mac с Apple Silicon и Terminal без Rosetta." >&2
    exit 1
fi

PYTHON_BIN="${PYTHON_BIN:-python3.12}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    echo "Установи Python 3.12 arm64; команда python3.12 должна работать в Terminal." >&2
    exit 1
fi

"$PYTHON_BIN" - <<'PY'
import platform
import sys

if sys.version_info[:2] != (3, 12) or platform.machine() != "arm64":
    raise SystemExit("Нужен Python 3.12 arm64. Проверь установку и отключи Rosetta.")
PY

SCRIPT_DIR="$("$PYTHON_BIN" -c 'import pathlib,sys; print(pathlib.Path(sys.argv[1]).resolve().parent)' "${BASH_SOURCE[0]}")"
VENV_DIR="$SCRIPT_DIR/.venv-mac"
DIST_DIR="${DIST_DIR:-$SCRIPT_DIR/dist}"
APP_PATH="$DIST_DIR/Dictate.app"
if [[ -e "$APP_PATH" || -e "$DIST_DIR/Dictate" ]]; then
    echo "В dist уже есть сборка. Перемести её в другую папку и повтори команду." >&2
    exit 1
fi

"$PYTHON_BIN" -m venv "$VENV_DIR"
BUILD_PYTHON="$VENV_DIR/bin/python"
"$BUILD_PYTHON" -m pip install --upgrade pip
"$BUILD_PYTHON" -m pip install -r "$SCRIPT_DIR/requirements-mac.txt"

# A fresh build workspace preserves earlier logs and never cleans existing files.
BUILD_DIR="$(mktemp -d "$SCRIPT_DIR/.build-mac.XXXXXXXX")"
# App icon (logo/dictate.icns); the build still works without it.
ICON_ARGS=()
if [[ -f "$SCRIPT_DIR/logo/dictate.icns" ]]; then
    ICON_ARGS=(--icon "$SCRIPT_DIR/logo/dictate.icns")
fi
"$BUILD_PYTHON" -m PyInstaller \
    ${ICON_ARGS[@]+"${ICON_ARGS[@]}"} \
    --windowed --target-arch arm64 --name Dictate \
    --osx-bundle-identifier local.bo.dictate \
    --distpath "$DIST_DIR" --workpath "$BUILD_DIR/work" --specpath "$BUILD_DIR" \
    --collect-all mlx_whisper --collect-all mlx --collect-all mlx_lm \
    --collect-submodules transformers \
    --collect-all tiktoken --collect-submodules tiktoken_ext \
    --copy-metadata mlx-whisper --copy-metadata mlx --copy-metadata mlx-lm --copy-metadata huggingface-hub \
    --copy-metadata transformers --copy-metadata tokenizers --copy-metadata safetensors \
    --copy-metadata regex --copy-metadata tqdm --copy-metadata packaging --copy-metadata filelock \
    --copy-metadata pyyaml --copy-metadata requests --copy-metadata numpy \
    --add-data "$SCRIPT_DIR/logo/menubar.png:logo" \
    "$SCRIPT_DIR/dictate_mac.py"

# sounddevice's PyInstaller hook bundles PortAudio from its macOS wheel.
# collect-all above also bundles Whisper tokenizer assets and MLX Metal libraries.
"$BUILD_PYTHON" - "$APP_PATH" <<'PY'
from pathlib import Path
import plistlib
import sys

plist_path = Path(sys.argv[1]) / "Contents" / "Info.plist"
with plist_path.open("rb") as stream:
    info = plistlib.load(stream)
info.update({
    "NSMicrophoneUsageDescription": "Dictate записывает речь, пока удерживается горячая клавиша.",
    "LSUIElement": True,
    "CFBundleDisplayName": "Dictate",
    "CFBundleShortVersionString": "1.0.0",
})
with plist_path.open("wb") as stream:
    plistlib.dump(info, stream)
PY

# The plist change invalidates PyInstaller's ad-hoc signature; sign again locally.
# The requirement pins the bundle id instead of the per-build cdhash, so macOS keeps
# the Microphone / Input Monitoring / Accessibility grants across rebuilds.
/usr/bin/codesign --force --sign - \
    -r='designated => identifier "local.bo.dictate"' "$APP_PATH"
/usr/bin/codesign --verify --deep --strict "$APP_PATH"
/usr/bin/lipo -verify_arch arm64 "$APP_PATH/Contents/MacOS/Dictate"
echo "Сборка готова: $APP_PATH"
echo "Перемести Dictate.app в Applications, затем открой и выдай разрешения."
