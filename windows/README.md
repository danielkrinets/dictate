# Dictate for Windows (not tested)

> ⚠️ This build has **not been tested** by the maintainer. It may need fixes on your machine.

Hold **Right Ctrl**, speak, release: the text is pasted into the active window. Recognition runs locally with faster-whisper (GPU with CUDA if available, otherwise CPU).

## Run

1. Install Python 3.12 from python.org (tick *Add Python to PATH*).
2. In this folder: `pip install -r requirements.txt`
3. Double-click `start-dictate.bat` (with a console) or `start-dictate-hidden.vbs` (no window). `stop-dictate.bat` stops it.

Settings (`HOTKEY`, `MODEL`, `LANGUAGE`) are at the top of `dictate.py`. Self-test: `python dictate.py --selftest`.

---

# Dictate для Windows (не протестировано)

> ⚠️ Эта версия **не проверялась** автором. На вашем компьютере может понадобиться доработка.

Держите **правый Ctrl**, говорите, отпустите — текст вставится в активное окно. Распознавание локальное (faster-whisper, на видеокарте с CUDA или на процессоре).

1. Установите Python 3.12 с python.org (галочка *Add Python to PATH*).
2. В этой папке: `pip install -r requirements.txt`
3. Запустите `start-dictate.bat` (с окном) или `start-dictate-hidden.vbs` (без окна). Остановить — `stop-dictate.bat`.
