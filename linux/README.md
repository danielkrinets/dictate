# Dictate for Linux — Ubuntu and Arch (not tested)

> ⚠️ This build has **not been tested** on a clean Ubuntu or Arch install. It may need fixes.

Press the hotkey to start dictating, press again to finish; the text goes to the clipboard (or is typed with `ydotool`). Recognition is local (faster-whisper on CPU). Made for GNOME on Wayland.

## Install

**Ubuntu / Debian**

```bash
sudo apt install python3-venv python3-gi pipewire-bin wl-clipboard
```

**Arch**

```bash
sudo pacman -S python python-gobject pipewire wl-clipboard
```

Then, in this folder:

```bash
python3 -m venv --system-site-packages .venv-linux
.venv-linux/bin/pip install faster-whisper numpy
./setup-hotkey-linux.sh            # Super+Alt+D by default
./run-dictate-linux.sh --background
```

Check the microphone and model: `./run-dictate-linux.sh --selftest`.

---

# Dictate для Linux — Ubuntu и Arch (не протестировано)

> ⚠️ На чистой Ubuntu и Arch эта версия **не проверялась**. Может понадобиться доработка.

Нажмите горячую клавишу — запись, нажмите ещё раз — готово. Текст попадает в буфер обмена (или печатается через `ydotool`). Распознавание локальное. Рассчитано на GNOME с Wayland. Установка — команды выше: пакеты для Ubuntu (`apt`) или Arch (`pacman`), затем окружение и запуск.
