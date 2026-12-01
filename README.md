# Dictate

**English** · [Русский](README.ru.md)

Local dictation for Apple Silicon. Hold a key, speak, release — the text appears in the active window. Recognition runs on your Mac with no internet. Translation is local too: no tokens, subscriptions or keys.

<p align="center">
  <img src="docs/screenshots/logo-icon-1024.png" width="160" alt="Dictate logo">
</p>

<p align="center">
  <img src="docs/screenshots/panel-0-general.png" width="270" alt="General settings">
  <img src="docs/screenshots/panel-1-models.png" width="270" alt="Model choice">
  <img src="docs/screenshots/panel-2-history.png" width="270" alt="History">
</p>

<p align="center">
  <img src="docs/screenshots/capsule-states.png" width="560" alt="Capsule: recording, processing, ready">
</p>

## Features

- **History.** The last 100 dictated texts are kept on this Mac only (`~/.config/dictate/history.json`, readable by you alone). The last ten are in the menu — click one to copy it; *Clear history* wipes them.
- **Pin to an app.** In the menu choose *Pin to app*: dictation is typed into that app even when it is minimised or in the background. Native apps get the keystrokes in the background; browsers and Electron apps are brought forward for a moment and your previous app comes back.
- **Typed, not pasted.** The text is typed into the active app as keyboard events, so your clipboard is left alone (it is only the fallback).
- **Structured text.** Tasks, steps and list items ("task 1 … task 2 …") go on separate lines; line breaks are typed as Shift+Return so chats do not send the message. Uses the chosen translation model (Claude or local Qwen); can be turned off in the menu.
- **Hold to dictate.** Hold Right Option (default), speak, release. Pick another key or record your own combination in the settings.
- **Mouse buttons.** A mouse button can be the hotkey too. Buttons that only send a quick tap work as a toggle: tap to start, tap to finish.
- **Extended recording.** Hands-free dictation that keeps going while you switch windows. Give it its own key, or double-tap the main one. Text for a pinned app in the background is typed once, at the end.
- **"Dictate it!"** Say it at the end and the text is sent with Return.
- **Dictionary, style, shorten.** Fix words Whisper gets wrong, rewrite every message in a style of up to three words, or cut the water out of long dictations.
- **Double Ctrl** switches between three languages you choose. **Ctrl+Option+V** pastes the last text again.
- **Stats** with activity rings and trophies from 10K to 1B words.
- **Quota guard.** When Claude hits its limit, translation moves to the local Qwen for an hour.
- **Capsule** you can drag, reshape and center; the settings morph out of it like the Dynamic Island ([demo](docs/screenshots/animation-demo.mp4)).
- **No text field, no beep.** When nothing can take the text, it goes to the clipboard with a notification.
- **Capsule at the bottom of the screen.** Red bars follow your voice, a white wave means processing, three dots mean ready.
- **Translate as you speak.** Text language: no translation, English, Russian or Hebrew.
- **Translate a selection.** Select text in any app and choose Translate selection → a language in the menu; the text is replaced by its translation.
- **Duck background sound.** While the key is held, system sound (a video, music) drops to a fifth of its volume and comes back afterwards. Can be turned off in the menu.
- **Model choice.** Recognition: Whisper Turbo, Small or Large v3. Translation: Qwen3 4B (recommended), Qwen2.5 3B or 7B.
- **Cloud translation.** Providers: Claude, ChatGPT, Gemini, Grok, Mistral, DeepSeek, Groq and OpenRouter, each with its own model list. Access is either **your account** (the official `claude` / `codex` / `gemini` command-line tool, signed in by you) or **an API key**, which is kept in the macOS Keychain and never written to disk by Dictate.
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
| macOS, Apple Silicon | ✅ works, tested — `Dictate.dmg` in [Releases](https://github.com/danielkrinets/dictate/releases) |
| Windows | ⚠️ **not tested** — [`windows/`](windows/) |
| Linux: Ubuntu, Arch | ⚠️ **not tested** — [`linux/`](linux/) |

## Credits

The idea and the original dictation app belong to **[lamas51](https://github.com/lamas51)**. This Mac version is built on it.

## License

Not chosen yet. Until a license is chosen, all rights stay with the authors.
