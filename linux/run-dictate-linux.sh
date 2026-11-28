#!/usr/bin/env bash
# Запуск демона диктовки на Linux. Все аргументы прокидываются в dictate_linux.py.
# Разбор аргументов идёт ДО побочных эффектов (rules/cli-entry-point.md).
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$HERE/.venv-linux"
PY="$VENV/bin/python"

usage() {
  cat <<'USAGE'
run-dictate-linux.sh — запустить демон диктовки (Whisper, локально, CPU)

  ./run-dictate-linux.sh                 запустить демон в этом терминале
  ./run-dictate-linux.sh --background    запустить в фоне, лог в dictate-linux.log
  ./run-dictate-linux.sh --selftest      проверить микрофон и модель
  ./run-dictate-linux.sh --status        спросить состояние демона
  ./run-dictate-linux.sh --quit          остановить демон
  ./run-dictate-linux.sh --help          эта справка

Остальные ключи (--model, --language, --type…) уходят в dictate_linux.py как есть —
их список: ./run-dictate-linux.sh --help-python
USAGE
}

BACKGROUND=0
ARGS=()
# Свои ключи обрабатываем здесь; ВСЁ остальное (включая значения вида
# `--source 57`) уходит в dictate_linux.py как есть — незнакомый ключ и лишний
# позиционный аргумент отвергает его argparse, с названием и до побочных
# эффектов. Обёртка сама значения ключей не разбирает: 10.09.2026 такая
# самодеятельность отвергала «57» в `--source 57` и не давала запустить демон.
for a in "$@"; do
  case "$a" in
    --help|-h) usage; exit 0 ;;
    --help-python) exec "$PY" "$HERE/dictate_linux.py" --help ;;
    --background) BACKGROUND=1 ;;
    *) ARGS+=("$a") ;;
  esac
done

if [[ ! -x "$PY" ]]; then
  echo "нет окружения $VENV — создай его:" >&2
  echo "  python3 -m venv $VENV && $VENV/bin/pip install faster-whisper numpy" >&2
  echo "  затем включи системный gi: sed -i 's/^include-system-site-packages = false/include-system-site-packages = true/' $VENV/pyvenv.cfg" >&2
  exit 3
fi

if [[ "$BACKGROUND" == "1" ]]; then
  # stdout НЕ в лог-файл: программа пишет туда сама, и перенаправление удваивало
  # каждую строку (проверено 10.09.2026). В лог уходит только неожиданный stderr.
  nohup "$PY" "$HERE/dictate_linux.py" "${ARGS[@]+"${ARGS[@]}"}" >/dev/null 2>>"$HERE/dictate-linux.log" &
  echo "демон запущен в фоне, pid $!; лог: $HERE/dictate-linux.log"
else
  exec "$PY" "$HERE/dictate_linux.py" "${ARGS[@]+"${ARGS[@]}"}"
fi
