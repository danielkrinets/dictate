# Dictate for Mac

**English** · [Русский](README.ru.md)

Local dictation for Apple Silicon. Hold a key, speak, release — the text appears in the active window. Recognition runs on your Mac with no internet. Translation is local too: no tokens, subscriptions or keys.

<p align="center">
  <img src="docs/screenshots/logo-icon-1024.png" width="200" alt="Dictate logo">
</p>

## Features

- **History.** The last 100 dictated texts are kept on this Mac only (`~/.config/dictate/history.json`, readable by you alone). The last ten are in the menu — click one to copy it; *Clear history* wipes them.
- **Pin to an app.** In the menu choose *Pin to app*: dictation is typed into that app even when it is minimised or in the background. Native apps get the keystrokes in the background; browsers and Electron apps are brought forward for a moment and your previous app comes back.
- **Typed, not pasted.** The text is typed into the active app as keyboard events, so your clipboard is left alone (it is only the fallback).
- **Structured text.** Tasks, steps and list items ("task 1 … task 2 …") go on separate lines; line breaks are typed as Shift+Return so chats do not send the message. Uses the chosen translation model (Claude or local Qwen); can be turned off in the menu.
- **Hold to dictate.** Hold Right Option (default), speak, release. The key can be changed in the menu.
- **Capsule at the bottom of the screen.** Red bars follow your voice, a white wave means processing, three dots mean ready.
- **Translate as you speak.** Text language: no translation, English, Russian or Hebrew.
- **Translate a selection.** Select text in any app and choose Translate selection → a language in the menu; the text is replaced by its translation.
- **Duck background sound.** While the key is held, system sound (a video, music) drops to a fifth of its volume and comes back afterwards. Can be turned off in the menu.
- **Model choice.** Recognition: Whisper Turbo, Small or Large v3. Translation: Qwen3 4B (recommended), Qwen2.5 3B or 7B.
- **Translate with your Claude or ChatGPT account.** For Macs that cannot run a local model: choose *Claude Haiku, Sonnet or Opus* or *ChatGPT (your account)* under translation models. Dictate calls the official `claude` / `codex` command-line tool, which is signed in with your own account (run `claude` or `codex login` once). No API key is needed and Dictate stores no credentials. A phrase takes about 2–3 seconds.
- **Right-click menu** on the capsule: microphone, language, models, hotkey, restart.
- **Auto restart.** Every 30 minutes the app quietly restarts so a long session never slows down. While you are recording, and for 20 seconds after, the restart is postponed.
- **Interface language** follows the system language (English or Russian).
- **Cancel on typing.** Pressing another key during the hold (for example typing a symbol with Option) cancels the recording and pastes nothing.

## Requirements

- A Mac with Apple Silicon (M1–M4). Intel is not supported.
- macOS the build was tested on: macOS 27.
- Python 3.12 for arm64 to build (python.org or `brew install python@3.12`).
- About 6 GB of free space: the app and libraries ~1 GB, models ~4 GB.
- Internet for the first build and the first model download. After that everything works offline.

## Install

**Disk image (easiest).** Build the app, pack it, open the image and drag Dictate to Applications:

```bash
bash build-mac.sh
bash make-dmg.sh
open Dictate.dmg
```

The first launch opens a setup window with the three permissions, a live status for each and a launch-at-login option.

**Installer from source.** Double-click `Install.command` in Finder (or run `bash Install.command`). It checks the Mac and Python, builds `Dictate.app`, puts it into `/Applications` (an old copy goes to the Trash, nothing is deleted), offers launch at login and opens the right System Settings pane.

## Permissions

Three permissions, in **System Settings → Privacy & Security**:

| Section | Why |
|---|---|
| Microphone | record your speech |
| Input Monitoring | notice the held key in any app |
| Accessibility | paste text (Cmd+V) and copy the selection (Cmd+C) |

Grant them to `/Applications/Dictate.app`. If they stop working after a rebuild, reset and grant again:

```bash
tccutil reset All local.bo.dictate
```

## Models

| Purpose | Model | Size | Note |
|---|---|---|---|
| Recognition | Whisper Turbo | 1.6 GB | default, fast |
| Recognition | Whisper Small | 0.5 GB | light, less accurate |
| Recognition | Whisper Large v3 | 3.1 GB | most accurate, slower |
| Translation | Qwen3 4B (recommended) | 2.3 GB | default, fast, good into English |
| Translation | Qwen2.5 3B | 1.7 GB | light |
| Translation | Qwen2.5 7B | 4.3 GB | more accurate, especially for Hebrew, needs more memory |

Models live in `~/.cache/huggingface`. You can delete them at any time; the app downloads them again when chosen.

## Troubleshooting

- **The key does nothing.** Check the Input Monitoring permission, then restart the app. The log should contain `listen_access=True post_access=True tap=True`.
- **Text is recognised but not pasted.** Check the Accessibility permission.
- **Translation does not work.** The log shows the reason. Translation needs a language to be chosen and the translation model downloaded.
- **Fn (Globe) opens emoji or macOS dictation.** That is system behaviour; turn it off in System Settings → Keyboard or choose another key.
- **Log.** `~/Library/Logs/dictate-mac.log`; follow it with `tail -f ~/Library/Logs/dictate-mac.log`.

## Platforms

| Platform | State |
|---|---|
| macOS, Apple Silicon | works, this build |
| Ubuntu / Fedora (Linux) | a port exists; tests run in CI |
| Windows | planned |

## Credits

The idea and the original dictation app belong to **[lamas51](https://github.com/lamas51)**. This Mac version is built on it.

## License

Not chosen yet. Until a license is chosen, all rights stay with the authors.
