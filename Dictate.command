#!/bin/bash
# Double-click: starts Dictate and waits until the models are loaded and it is ready to dictate.
APP="/Applications/Dictate.app"
LOG="$HOME/Library/Logs/dictate-mac.log"

if pgrep -x Dictate >/dev/null; then
    echo "Dictate уже запущен. Удерживай горячую клавишу и говори."
    sleep 2
    exit 0
fi
if [ ! -d "$APP" ]; then
    echo "Не найдено $APP — сначала установи приложение (bash build-mac.sh)."
    read -r -p "Нажми Enter, чтобы закрыть…"
    exit 1
fi

before=$(wc -l < "$LOG" 2>/dev/null || echo 0)
echo "Запускаю Dictate и загружаю модели…"
open "$APP"

for i in $(seq 1 240); do
    if tail -n +"$((before + 1))" "$LOG" 2>/dev/null | grep -q "\[готово\]"; then
        echo "Готово: удерживай горячую клавишу и говори (капсула внизу экрана)."
        sleep 2
        exit 0
    fi
    sleep 0.5
done
echo "Модели грузятся дольше обычного. Подробности: $LOG"
read -r -p "Нажми Enter, чтобы закрыть…"
