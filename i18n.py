"""Interface language. The code holds English text; Russian is looked up from this table when the
system language is Russian. Any text missing from the table is shown in English."""
import os
import subprocess

RU = {
    # models and catalogues
    "Whisper Small (light)": "Whisper Small (лёгкая)",
    "Whisper Large v3 (accurate)": "Whisper Large v3 (точная)",
    "Qwen3 4B (recommended)": "Qwen3 4B (рекомендуется)",
    "Qwen2.5 3B (light)": "Qwen2.5 3B (лёгкая)",
    "Qwen2.5 7B (more accurate, for Hebrew)": "Qwen2.5 7B (точнее, для иврита)",
    "0.5 GB": "0,5 ГБ", "1.6 GB": "1,6 ГБ", "1.7 GB": "1,7 ГБ", "2.3 GB": "2,3 ГБ",
    "3.1 GB": "3,1 ГБ", "4.3 GB": "4,3 ГБ",
    "Right Option": "Правый Option", "Left Option": "Левый Option", "Right Command": "Правый Command",
    "No translation": "Без перевода",
    # menus
    "System default": "Системный по умолчанию",
    "Microphone": "Микрофон",
    "Text language": "Язык текста",
    "Duck sound while recording": "Приглушать звук при записи",
    "On": "Включено", "Off": "Выключено",
    "Translate selection": "Перевести выделенное",
    "Recognition model": "Модель распознавания",
    "Translation model": "Модель перевода",
    "Hotkey": "Горячая клавиша",
    "Setup and permissions…": "Настройка и разрешения…",
    "Restart dictation": "Перезапустить диктовку",
    "Quit": "Выйти",
    " · download": " · скачать",
    "Type into": "Печатать в", "Active app": "Активное приложение",
    "General": "Основное", "Translate to": "Перевод на", "Duck sound": "Приглушать звук", "Translation": "Перевод",
    "none": "нет", "{name} · idea lamas51": "{name} · идея lamas51", "Qwen · on this Mac": "Qwen · на этом Mac",
    "Whisper · on this Mac": "Whisper · на этом Mac",
    "Language": "Язык", "About": "О программе", "Microphone": "Микрофон", "Search history": "Поиск в истории",
    "Hold the hotkey, speak and release: the text is typed where your cursor is.": "Зажми клавишу, говори и отпусти: текст напечатается там, где курсор.",
    "Speak in any language. Dictate can type it translated into the language you choose.": "Говори на любом языке. Dictate может напечатать перевод на выбранный язык.",
    "Translation and structure use: {model}. Change it in Models.": "Перевод и структура используют: {model}. Поменять можно в «Моделях».",
    "Dictation goes to the pinned app even when it is minimised or in the background.": "Диктовка идёт в закреплённое приложение, даже если оно свёрнуто или в фоне.",
    "Browsers and Electron apps are brought forward for a moment, then your previous app comes back.": "Браузеры и Electron-приложения на миг выводятся вперёд, потом возвращается прежнее окно.",
    "Recognition always runs on this Mac. Translation can use a local model or your Claude / ChatGPT account.": "Распознавание всегда идёт на этом Mac. Перевод — локальной моделью или через твой аккаунт Claude / ChatGPT.",
    "The last 100 texts, stored only on this Mac. Click one to copy it.": "Последние 100 текстов, хранятся только на этом Mac. Нажми на текст, чтобы скопировать.",
    "Version {v} · local dictation for Mac": "Версия {v} · локальная диктовка для Mac",
    "Author": "Автор", "Idea and original app": "Идея и исходное приложение",
    "Saved": "Сохранено", "Pinned": "Закреплено", "Unpinned": "Откреплено", "Cleared": "Очищено",
    "Model selected": "Модель выбрана", "Click to copy": "Нажми, чтобы скопировать", "Permissions": "Разрешения",
    "Restart": "Перезапуск", "Close": "Закрыть", "Made by {name}": "Автор: {name}", "idea: lamas51": "идея: lamas51",
    "Alibaba Qwen · on this Mac": "Alibaba Qwen · на этом Mac", "OpenAI Whisper · on this Mac": "OpenAI Whisper · на этом Mac",
    "Dictation": "Диктовка", "Models": "Модели", "Behaviour": "Поведение", "Input": "Ввод",
    "Tasks and items on separate lines": "Задачи и пункты с новой строки",
    "Background audio gets quieter while you speak": "Фоновый звук тише, пока ты говоришь",
    "Dictation goes here, even in the background": "Диктовка идёт сюда, даже в фоне",
    "Not pinned — dictation goes to the active app": "Не закреплено — диктовка идёт в активное приложение",
    "No app yet": "Пока нет приложения", "Switch to an app, then right-click the capsule": "Переключись в приложение и нажми правой кнопкой на капсулу",
    "Pin": "Закрепить", "Hotkey": "Клавиша", "Recognition": "Распознавание", "Translation and structure": "Перевод и структура",
    "Search the last 100 texts": "Поиск по последним 100 текстам", "Stored only on this Mac": "Хранится только на этом Mac",
    "Nothing found": "Ничего не найдено", "Dictated texts appear here": "Здесь появятся надиктованные тексты",
    "Copied": "Скопировано", "just now": "только что", "{n} min ago": "{n} мин назад", "{n} h ago": "{n} ч назад",
    "not installed": "не установлено", "download": "скачать",
    "Pin to app": "Закрепить за приложением", "Pin to {name}": "Закрепить за {name}",
    "Pin to the current app": "Закрепить за текущим приложением", "Pinned: {name}": "Закреплено: {name}",
    "Unpin": "Открепить", "Switch to an app first": "Сначала переключись в нужное приложение",
    "History": "История", "Clear history": "Очистить историю", "Empty": "Пусто",
    "Dictate: pinned": "Dictate: закреплено", "Dictate: unpinned": "Dictate: откреплено",
    "Dictate: copied": "Dictate: скопировано", "The text is on the clipboard": "Текст в буфере обмена",
    "Dictate: pinned app is not running": "Dictate: закреплённое приложение не запущено",
    "Dictate: too quiet": "Dictate: слишком тихо",
    "Speak closer to the microphone or choose another microphone in the menu": "Говори ближе к микрофону или выбери другой микрофон в меню",
    "Structure text": "Структурировать текст",
    " · not installed": " · не установлено",
    "Claude Haiku (fast)": "Claude Haiku (быстрая)",
    "Claude Sonnet (balanced)": "Claude Sonnet (сбалансированная)",
    "Claude Opus (best, slower)": "Claude Opus (лучшая, медленнее)",
    "your account": "твой аккаунт",
    "ChatGPT (your account)": "ChatGPT (твой аккаунт)",
    "no download": "без загрузки",
    "Dictate: sign-in tool missing": "Dictate: нет программы для входа",
    "Install Claude Code (claude.com/claude-code) and run `claude` once to sign in":
        "Установи Claude Code (claude.com/claude-code) и один раз запусти `claude`, чтобы войти",
    "Install the Codex CLI (npm i -g @openai/codex) and run `codex login` to sign in with ChatGPT":
        "Установи Codex CLI (npm i -g @openai/codex) и выполни `codex login`, чтобы войти через ChatGPT",
    # notifications
    "Dictate: downloading model": "Dictate: скачиваю модель",
    "{title}, about {size}. Once; the capsule shows when it is ready.":
        "{title}, около {size}. Один раз; капсула покажет, когда будет готово.",
    "Dictate: model ready": "Dictate: модель готова",
    "Dictate: translation failed": "Dictate: перевод не удался",
    "the original was pasted without translation; details in dictate-mac.log":
        "вставлен оригинал без перевода; подробности в dictate-mac.log",
    "the selected text is unchanged; details in dictate-mac.log":
        "выделенный текст не изменён; подробности в dictate-mac.log",
    "details in dictate-mac.log": "подробности в dictate-mac.log",
    "Dictate: Accessibility needed": "Dictate: нужен Accessibility",
    "Allow Dictate in Accessibility and try again": "Разреши Dictate в Универсальном доступе и повтори",
    "Dictate: nothing to translate": "Dictate: нечего переводить",
    "Select some text and choose a language again": "Выдели текст и выбери язык ещё раз",
    "Dictate: already in this language": "Dictate: уже на этом языке",
    "The selected text was left as it is": "Выделенный текст оставлен как есть",
    "Dictate: paste failed": "Dictate: вставка не удалась",
    "Could not copy the text to the clipboard": "Не удалось скопировать текст в буфер обмена",
    "Dictate: text is on the clipboard": "Dictate: текст в буфере",
    "Release the hotkey, then press Cmd+V": "Отпусти горячую клавишу, затем нажми Cmd+V",
    "Press Cmd+V; check the Accessibility permission": "Нажми Cmd+V; проверь разрешение Accessibility",
    "Dictate: microphone unavailable": "Dictate: микрофон недоступен",
    "Check the Microphone permission and the microphone": "Проверь разрешение Microphone и микрофон",
    "Dictate: recording failed": "Dictate: запись не удалась",
    "Check the microphone and say it again": "Проверь микрофон; повтори фразу",
    "Dictate: recognition failed": "Dictate: распознавание не удалось",
    "Say it again; details in dictate-mac.log": "Повтори фразу; подробности в dictate-mac.log",
    "Dictate: language not saved": "Dictate: язык не сохранён",
    "Dictate: microphone not saved": "Dictate: микрофон не сохранён",
    "Dictate: model not saved": "Dictate: модель не сохранена",
    "Dictate: hotkey not saved": "Dictate: клавиша не сохранена",
    "Check access to {path}": "Проверь доступ к {path}",
    "Dictate: hotkey": "Dictate: горячая клавиша",
    "Now hold: {key}": "Теперь удерживай: {key}",
    "Record your own…": "Своя клавиша…",
    "On this Mac": "На этом Mac",
    "Provider": "Провайдер",
    "Model": "Модель",
    "Access": "Доступ",
    "Get a key: {page}": "Ключ можно взять на {page}",
    "Your account": "Мой аккаунт",
    "API key": "API-ключ",
    "saved": "сохранён",
    "Paste key": "Вставь ключ",
    "Saved in Keychain": "Сохранён в Связке ключей",
    "Signed in through the {tool} app": "Вход через программу {tool}",
    "Install: {hint}": "Установи: {hint}",
    "Extended recording": "Расширенная запись",
    "Press keys…": "Нажми клавиши…",
    "Press and release the keys you want to hold": "Нажми и отпусти клавиши, которые хочешь удерживать",
    "Press and release the keys or mouse button you want to hold": "Нажми и отпусти клавиши или кнопку мыши, которую хочешь удерживать",
    "Double press of the main key": "Двойное нажатие основной клавиши",
    "Middle mouse button": "Средняя кнопка мыши",
    "The text is on the clipboard and in History; press Cmd+V": "Текст в буфере и в истории — нажми Cmd+V",
    "Left Command": "Левый Command", "Right Control": "Правый Control", "Left Control": "Левый Control", "Fn": "Fn",
    "Dictate: allow the hotkey": "Dictate: разреши горячую клавишу",
    "Turn on Accessibility and Input Monitoring for Dictate":
        "Включи Accessibility и Input Monitoring для Dictate",
    "Dictate: restarting": "Dictate: перезапуск",
    # setup window
    "Dictate — setup": "Dictate — настройка",
    "Welcome to Dictate": "Добро пожаловать в Dictate",
    "Hold the hotkey and speak — the text appears where your cursor is. macOS needs three permissions for this.":
        "Удерживай горячую клавишу и говори — текст появится там, где стоит курсор. Для этого macOS нужно три разрешения.",
    "Microphone ": "Микрофон ",
    "Input Monitoring": "Мониторинг ввода",
    "Accessibility": "Универсальный доступ",
    "To hear you while the hotkey is held.": "Слышать твою речь, пока удерживается клавиша.",
    "To notice the hotkey in any app.": "Заметить нажатие горячей клавиши в любом приложении.",
    "To paste text and replace the selection (Cmd+V / Cmd+C).":
        "Вставить текст и заменить выделенное (Cmd+V / Cmd+C).",
    "Grant…": "Выдать…",
    "Launch Dictate at login": "Запускать Dictate при входе в систему",
    "Done": "Готово",
}


def detect():
    """'ru' when the first preferred system language is Russian, otherwise 'en'."""
    forced = os.environ.get("DICTATE_LANG")
    if forced:
        return "ru" if forced.startswith("ru") else "en"
    try:
        out = subprocess.run(["/usr/bin/defaults", "read", "-g", "AppleLanguages"], capture_output=True,
                             text=True, timeout=3).stdout
        first = next((line.strip().strip('",()') for line in out.splitlines()
                      if line.strip().strip('",()')), "en")
        return "ru" if first.lower().startswith("ru") else "en"
    except Exception:
        return "en"


LANGUAGE = detect()


def t(text, **kw):
    out = RU.get(text, text) if LANGUAGE == "ru" else text
    return out.format(**kw) if kw else out
