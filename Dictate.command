#!/bin/bash
# Double-click: starts Dictate and waits until the models are loaded and it is ready to dictate.
APP="/Applications/Dictate.app"
LOG="$HOME/Library/Logs/dictate-mac.log"

if pgrep -x Dictate >/dev/null; then
    echo "Dictate is already running. Hold the hotkey and speak."
    sleep 2
    exit 0
fi
if [ ! -d "$APP" ]; then
    echo "$APP not found — install the app first (bash build-mac.sh)."
    read -r -p "Press Enter to close…"
    exit 1
fi

before=$(wc -l < "$LOG" 2>/dev/null || echo 0)
echo "Starting Dictate and loading the models…"
open "$APP"

for i in $(seq 1 240); do
    if tail -n +"$((before + 1))" "$LOG" 2>/dev/null | grep -q "\[ready\]"; then
        echo "Ready: hold the hotkey and speak (the capsule is at the bottom of the screen)."
        sleep 2
        exit 0
    fi
    sleep 0.5
done
echo "The models are taking longer than usual. Details: $LOG"
read -r -p "Press Enter to close…"
