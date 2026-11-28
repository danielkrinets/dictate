#!/usr/bin/env python3
"""
dictate.py — локальная диктовка на Whisper (замена Wispr Flow).

Hold-to-talk: держишь HOTKEY → говоришь → отпускаешь → распознанный текст
вставляется в активное окно (через буфер обмена, буфер восстанавливается).
Всё локально: faster-whisper на GPU (RTX 4050), без облака и подписки.

Запуск:   python dictate.py
Селф-тест: python dictate.py --selftest   (запишет 2с с микро, распознает, вставит тест)
Модель:    python dictate.py --model small (переопределить)
Выход:     Ctrl+C  (или закрыть окно)
"""
import sys, time, argparse, os, glob, site, ctypes, threading, math
import tkinter as tk
import numpy as np
import sounddevice as sd
import keyboard
import pyperclip

def _add_cuda_dll_dirs():
    # faster-whisper (ctranslate2) ищет cublas64_12.dll/cudnn на PATH; pip-пакеты
    # nvidia-cublas-cu12/nvidia-cudnn-cu12 кладут их в site-packages/nvidia/*/bin —
    # регистрируем эти папки в поиске DLL ДО импорта faster_whisper (иначе CUDA падает).
    dirs = []
    for base in list(site.getsitepackages()) + [site.getusersitepackages()]:
        dirs += glob.glob(os.path.join(base, "nvidia", "*", "bin"))
    for d in dirs:
        try:
            os.add_dll_directory(d)
        except Exception:
            pass
    if dirs:  # PATH — надёжнее (ctranslate2 грузит cublas/cudnn через PATH, не user-dirs)
        os.environ["PATH"] = os.pathsep.join(dirs) + os.pathsep + os.environ.get("PATH", "")
_add_cuda_dll_dirs()
from faster_whisper import WhisperModel

try:  # чтобы кириллица в print не падала в cmd (UnicodeEncodeError)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# ─────────── КОНФИГ (правь под себя) ───────────
HOTKEY   = ["right ctrl", "right alt"]  # держать ОБЕ (правый Ctrl + правый Alt) для записи
MODEL    = "large-v3"     # качество RU+EN; на 6GB ок в int8_float16. Дешевле: medium/small
LANGUAGE = None           # None = автоопределение; "ru"/"en" — зафиксировать
DEVICE   = "cuda"         # cuda -> при провале авто-фолбэк на cpu
COMPUTE  = "int8_float16" # для cpu станет int8
SR       = 16000          # Whisper работает на 16кГц моно
MIN_SEC  = 0.3            # короче — игнор (случайное нажатие); считается по УДЕРЖАНИЮ клавиш
RING_SEC = 3.0            # глубина кольцевого буфера для pre-roll (сек)
PREROLL_SEC = 0.6         # сколько звука ДО нажатия попадает в запись (сек)
BEAM     = 5
# ────────────────────────────────────────────────

LOGFILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dictate.log")

def log(m):
    line = time.strftime("[%H:%M:%S] ") + m
    try:  # под pythonw (скрытый режим) stdout=None -> print падает; глушим
        print(line, flush=True)
    except Exception:
        pass
    try:  # дублируем в файл — единственный способ увидеть статус в скрытом режиме
        with open(LOGFILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass

def _log_exception(exc_type, exc_value, exc_tb):
    import traceback
    tb_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    log(f"[ИСКЛЮЧЕНИЕ]\n{tb_text}")

def _thread_excepthook(args):
    _log_exception(args.exc_type, args.exc_value, args.exc_traceback)

def _install_exception_hooks():
    """Иначе исключение в GUI-цикле или фоновом потоке под pythonw уходит в никуда
    (sys.stderr is None) — вылеты остаются без улик."""
    sys.excepthook = _log_exception
    threading.excepthook = _thread_excepthook

def _rss_mb():
    """RSS процесса в МБ через WinAPI (без внешних зависимостей вроде psutil)."""
    try:
        import ctypes
        from ctypes import wintypes

        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        # restype по умолчанию — c_int (32 бита); без явного HANDLE псевдо-хэндл
        # процесса обрезается на 64-бит Python, и вызов ниже тихо проваливается.
        ctypes.windll.kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        ctypes.windll.psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        ctypes.windll.psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
        h = ctypes.windll.kernel32.GetCurrentProcess()
        if ctypes.windll.psapi.GetProcessMemoryInfo(h, ctypes.byref(counters), counters.cb):
            return counters.WorkingSetSize / (1024 * 1024)
    except Exception:
        pass
    return -1.0

_state = "idle"  # питает heartbeat — текущее состояние воркера

def _heartbeat_loop():
    while not _quit:
        log(f"[heartbeat] rss={_rss_mb():.1f}МБ состояние={_state}")
        time.sleep(300)

_quit = False

def _request_quit():
    global _quit
    _quit = True
    log("выход по Ctrl+Alt+Q")

def _single_instance():
    """Один экземпляр: второй запуск сразу выходит (иначе оба ловят хоткей = двойная запись)."""
    ctypes.windll.kernel32.CreateMutexW(None, False, "Global\\dictate_whisper")
    if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        log("dictate уже запущен — выход.")
        sys.exit(0)

def load_model(name):
    """Пробуем GPU, при провале (нет cuDNN/CUDA) — CPU."""
    for dev, ct in [(DEVICE, COMPUTE), ("cpu", "int8")]:
        try:
            t = time.time()
            m = WhisperModel(name, device=dev, compute_type=ct)
            log(f"Модель {name} на {dev}/{ct} (загрузка {time.time()-t:.1f}с)")
            return m
        except Exception as e:
            log(f"  {dev} недоступен: {str(e)[:90]}")
    raise RuntimeError("не удалось загрузить модель ни на GPU, ни на CPU")

class RingBuffer:
    """Кольцевой буфер аудио фиксированной глубины (секунды при заданном SR).
    write() — вызывается из аудио-callback. mark()/extract() читают под тем же
    lock'ом, так что запись из callback и чтение из воркер-потока не гонятся."""

    def __init__(self, seconds, sr, channels=1):
        self.sr = sr
        self.n = max(1, int(seconds * sr))
        self.buf = np.zeros((self.n, channels), dtype=np.float32)
        self.pos = 0  # монотонный счётчик записанных сэмплов (не по модулю)
        self.lock = threading.Lock()

    def write(self, chunk):
        chunk = np.asarray(chunk, dtype=np.float32)
        if chunk.ndim == 1:
            chunk = chunk.reshape(-1, 1)
        with self.lock:
            self._write_locked(chunk)

    def _write_locked(self, chunk):
        """Ядро write() без захвата lock'а — для вызова из кода, который уже
        держит self.lock (см. _feed_audio: атомарность записи в кольцо и
        решения «копить ли в аккумулятор» относительно одного и того же чанка)."""
        m = len(chunk)
        if m == 0:
            return
        if m >= self.n:
            self.buf[:] = chunk[-self.n:]
            self.pos += m
            return
        start = self.pos % self.n
        end = start + m
        if end <= self.n:
            self.buf[start:end] = chunk
        else:
            first = self.n - start
            self.buf[start:] = chunk[:first]
            self.buf[: end - self.n] = chunk[first:]
        self.pos += m

    def mark(self):
        """Текущая позиция записи — вызывается в момент нажатия хоткея."""
        with self.lock:
            return self.pos

    def extract(self, start_pos, end_pos=None):
        """Отрезок [start_pos, end_pos) из кольца. start_pos клэмпится к глубине
        кольца — попросить больше, чем есть, не ошибка, а урезанный результат."""
        with self.lock:
            return self._extract_locked(start_pos, end_pos)

    def _extract_locked(self, start_pos, end_pos=None):
        """Ядро extract() без захвата lock'а — для вызова из кода, который уже
        держит self.lock (см. start_rec: pre-roll нужно снять В МОМЕНТ нажатия,
        пока запись во время удержания его физически не перезаписала)."""
        end = self.pos if end_pos is None else end_pos
        # клэмп — по ТЕКУЩЕЙ позиции кольца (физическая глубина хранения),
        # а не по запрошенному end: end может указывать в прошлое, и тогда
        # именно self.pos определяет, что физически ещё не перезаписано.
        start = max(start_pos, self.pos - self.n, 0)
        length = end - start
        if length <= 0:
            return np.zeros((0, self.buf.shape[1]), dtype=np.float32)
        s = start % self.n
        e = s + length
        if e <= self.n:
            return self.buf[s:e].copy()
        first = self.n - s
        return np.concatenate([self.buf[s:], self.buf[: e - self.n]], axis=0)


_ring = RingBuffer(RING_SEC, SR)   # кольцо теперь только под pre-roll — глубины RING_SEC достаточно
stream = None
_level = 0.0   # живой уровень звука 0..1 (питает реактивную волну индикатора)
_press_pos = 0
_press_time = 0.0
_recording = False   # True между start_rec() и _finish_recording() — читается/пишется под _ring.lock
_accum = []           # чанки записи с момента нажатия (неограниченно, как в исходном коде)
_preroll_audio = np.zeros((0, 1), dtype=np.float32)  # снят В МОМЕНТ нажатия — см. start_rec()

def _feed_audio(chunk):
    """Общий путь для реального аудио-callback'а и тестов: пишет в кольцо и,
    если идёт запись, копит в _accum — атомарно относительно одного и того же
    чанка (один lock на оба решения), иначе на границе нажатия/отпускания
    возможен разрыв или задвоение сэмплов между кольцом и накопителем."""
    chunk = np.asarray(chunk, dtype=np.float32)
    if chunk.ndim == 1:
        chunk = chunk.reshape(-1, 1)
    with _ring.lock:
        _ring._write_locked(chunk)
        if _recording:
            _accum.append(chunk.copy())
    return chunk

def _cb(indata, n, t, status):
    chunk = _feed_audio(indata)
    global _level
    try:
        amp = float(np.sqrt(np.mean(np.square(chunk))))   # RMS чанка
    except Exception:
        amp = 0.0
    _level = 0.75 * _level + 0.25 * min(1.0, amp * 14.0)   # сглаженный, ~0..1 на речи

def open_stream():
    global stream
    stream = sd.InputStream(samplerate=SR, channels=1, dtype="float32", callback=_cb)
    stream.start()
    log("[аудио] поток открыт")

def ensure_stream():
    """Поток живёт один раз на весь процесс — если PortAudio его уронил
    (отвалился микрофон), переоткрываем и пишем в лог, а не молчим."""
    global stream
    if stream is None or not stream.active:
        log("[аудио] поток недоступен — переоткрываю")
        try:
            if stream is not None:
                stream.close()
        except Exception:
            pass
        open_stream()

def _mark_press():
    """Часть start_rec() без обращения к аудио-устройству — отдельно, чтобы
    тесты могли воспроизвести ровно тот же код без реального микрофона."""
    global _press_pos, _press_time, _recording, _preroll_audio
    preroll_samples = int(PREROLL_SEC * SR)
    with _ring.lock:
        _accum.clear()
        _recording = True
        _press_pos = _ring.pos   # та же критическая секция, что и в _feed_audio — без гонки на границе
        # pre-roll снимаем СЕЙЧАС, а не при отпускании: при длинной записи (> RING_SEC)
        # кольцо к моменту отпускания уже физически перезапишет этот отрезок тем, что
        # льётся во время удержания (оно тоже пишется в кольцо — см. _feed_audio).
        _preroll_audio = _ring._extract_locked(_press_pos - preroll_samples, _press_pos)
    _press_time = time.time()

def start_rec():
    ensure_stream()
    _mark_press()
    log("[REC] запись...")

def _finish_recording():
    """Останавливает накопление и собирает итоговый звук: pre-roll, снятый в
    start_rec() (строго ДО _press_pos), + всё накопленное с момента нажатия
    (строго С неё) — без стыка/дублирования сэмплов на границе. Вынесено
    отдельно от stop_and_transcribe(), чтобы тестировать без модели и микрофона."""
    global _recording
    hold = time.time() - _press_time
    with _ring.lock:
        _recording = False
        accum_chunks = list(_accum)
        _accum.clear()
    if hold < MIN_SEC:
        return hold, np.zeros(0, dtype=np.float32)
    accum_audio = (np.concatenate(accum_chunks, axis=0) if accum_chunks
                   else np.zeros((0, _preroll_audio.shape[1]), dtype=np.float32))
    audio = np.concatenate([_preroll_audio, accum_audio], axis=0).flatten().astype(np.float32)
    return hold, audio

def stop_and_transcribe(model):
    hold, audio = _finish_recording()
    if hold < MIN_SEC:
        log(f"(коротко: удержание {hold:.2f}с)"); return
    seg_dur = len(audio) / SR
    log(f"[REC] удержание={hold:.2f}с отрезок={seg_dur:.2f}с")
    if len(audio) == 0:
        log("(пусто)"); return
    log(f"... распознаю ({seg_dur:.1f}с)…")
    segs, info = model.transcribe(audio, language=LANGUAGE, beam_size=BEAM)
    text = "".join(s.text for s in segs).strip()
    if not text:
        log("(тишина)"); return
    log(f"-> {text}")
    paste(text)
    return text

def paste(text):
    """Вставка через буфер обмена (надёжно для кириллицы), буфер восстанавливаем."""
    try:
        prev = pyperclip.paste()
    except Exception:
        prev = ""
    pyperclip.copy(text + " ")
    time.sleep(0.05)
    keyboard.send("ctrl+v")
    time.sleep(0.12)
    try:
        pyperclip.copy(prev)
    except Exception:
        pass

def selftest(model):
    log("СЕЛФ-ТЕСТ: пишу 2с с микрофона (скажи что-нибудь)…")
    local_frames = []
    def _local_cb(indata, n, t, status):
        local_frames.append(indata.copy())
    with sd.InputStream(samplerate=SR, channels=1, dtype="float32", callback=_local_cb):
        time.sleep(2.0)
    audio = (np.concatenate(local_frames, axis=0).flatten().astype(np.float32)
             if local_frames else np.zeros(0, dtype=np.float32))
    log(f"  записано {len(audio)/SR:.1f}с, пик={np.abs(audio).max():.3f}")
    segs, info = model.transcribe(audio, language=LANGUAGE, beam_size=BEAM)
    text = "".join(s.text for s in segs).strip()
    log(f"  язык={info.language} ({info.language_probability:.2f}) → «{text or '(тишина)'}»")
    log("  тест вставки буфера (не трогаю активное окно):")
    old = ""
    try: old = pyperclip.paste()
    except Exception: pass
    pyperclip.copy("тест-вставки-123")
    got = pyperclip.paste()
    try: pyperclip.copy(old)
    except Exception: pass
    log(f"  буфер set/get: {'OK' if got=='тест-вставки-123' else 'СБОЙ'}")
    log("СЕЛФ-ТЕСТ завершён.")

class Indicator:
    """Индикатор в стиле Wispr Flow: в покое — крошечный пузырёк, при записи
    разворачивается в живую звуковую волну от РЕАЛЬНОГО голоса, при распознавании —
    узкая янтарная пульсация. Ширина окна плавно морфит между состояниями."""
    KEY = "#010203"           # ключ прозрачности → скруглённые углы пилюли
    H   = 22                  # высота постоянна — меняется только ширина
    W_IDLE, W_REC, W_WORK = 34, 132, 76       # ширина по состоянию
    A_IDLE, A_REC, A_WORK  = 0.72, 0.96, 0.90 # прозрачность по состоянию
    PAD  = 9                  # отступ до полосок при записи
    GAP  = 6                  # шаг между полосками (их число = от ширины)
    BARW = 3                  # толщина полоски
    EASE = 0.28               # скорость морфинга ширины/альфы
    BG     = "#202124"        # тёмная пилюля
    C_IDLE = "#6b7079"        # тусклые точки в покое
    C_REC  = "#eff0f3"        # яркая волна при записи
    C_WORK = "#f0a63a"        # янтарная при распознавании

    def __init__(self):
        self.state = "idle"
        self.phase = 0.0
        self.root = tk.Tk()
        self.root.overrideredirect(True)          # без рамки/заголовка
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", self.A_IDLE)
        try:
            self.root.attributes("-transparentcolor", self.KEY)   # прозрачные углы вокруг пилюли
        except Exception:
            pass
        self.root.configure(bg=self.KEY)
        self.sw = self.root.winfo_screenwidth()
        self.sh = self.root.winfo_screenheight()
        self.y  = self.sh - self.H - 70               # снизу по центру
        self.cw = float(self.W_IDLE); self.tw = float(self.W_IDLE)   # текущая/целевая ширина
        self.ca = self.A_IDLE;        self.ta = self.A_IDLE          # текущая/целевая альфа
        x = (self.sw - self.W_IDLE) // 2
        self.root.geometry(f"{self.W_IDLE}x{self.H}+{x}+{self.y}")
        self.cv = tk.Canvas(self.root, width=self.W_REC, height=self.H,
                            bg=self.KEY, highlightthickness=0, bd=0)
        self.cv.pack(fill="both", expand=True)
        self.root.update_idletasks()
        self._no_activate()
        self.root.report_callback_exception = self._report_callback_exception
        self._idle_drawn = False
        self._tick()

    def _report_callback_exception(self, exc_type, exc_value, exc_tb):
        # по умолчанию Tk печатает в stderr — под pythonw stderr=None, исключение
        # из GUI-колбэка (напр. _tick) молча пропадает; перенаправляем в log().
        _log_exception(exc_type, exc_value, exc_tb)

    def _no_activate(self):
        # окно НЕ должно воровать фокус (иначе вставка уйдёт не в то окно) + прятать из alt-tab
        try:
            GWL_EXSTYLE, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW = -20, 0x08000000, 0x00000080
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id()) or self.root.winfo_id()
            cur = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, cur | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW)
        except Exception:
            pass

    def _round_rect(self, x0, y0, x1, y1, r, **kw):
        pts = [x0+r,y0, x1-r,y0, x1,y0, x1,y0+r, x1,y1-r, x1,y1,
               x1-r,y1, x0+r,y1, x0,y1, x0,y1-r, x0,y0+r, x0,y0]
        return self.cv.create_polygon(pts, smooth=True, **kw)

    def _bars(self, w):
        """Полоски [0..1] по состоянию для текущей ширины w (число полосок = от ширины)."""
        inner = max(1.0, w - 2 * self.PAD)
        nb  = max(3, int(inner / self.GAP) + 1)
        mid = (nb - 1) / 2.0
        out = []
        for i in range(nb):
            env = 1.0 - 0.5 * (abs(i - mid) / mid if mid else 0.0)  # центр выше краёв
            if self.state == "recording":
                osc = 0.5 + 0.5 * math.sin(self.phase * 0.9 + i * 0.7)
                h = _level * env * (0.35 + 0.65 * osc)             # пляшет от голоса, плоско в тишине
            else:                                                  # working — бегущая янтарная волна
                h = 0.18 + 0.32 * env * (0.5 + 0.5 * math.sin(self.phase * 0.7 - i * 0.55))
            out.append(max(0.0, min(1.0, h)))
        return out

    def _tick(self):
        if _quit:
            try: self.root.destroy()
            except Exception: pass
            return
        # плавный морфинг ширины и прозрачности к целям текущего состояния
        self.cw += (self.tw - self.cw) * self.EASE
        self.ca += (self.ta - self.ca) * self.EASE
        if abs(self.cw - self.tw) < 0.5: self.cw = self.tw
        settled = self.state == "idle" and self.cw == self.tw and abs(self.ca - self.ta) < 0.004
        if settled and self._idle_drawn:
            # покой без морфинга: картинка статична (три неподвижные точки) —
            # редкий тик вместо 33мс, ничего не перерисовываем.
            self.root.after(500, self._tick)
            return
        w = int(round(self.cw))
        if w != getattr(self, "_lw", -1):                          # двигаем окно только при смене ширины
            x = (self.sw - w) // 2
            self.root.geometry(f"{w}x{self.H}+{x}+{self.y}")
            self._lw = w
        if abs(self.ca - getattr(self, "_la", -1.0)) > 0.004:
            try: self.root.attributes("-alpha", round(self.ca, 3))
            except Exception: pass
            self._la = self.ca
        self.phase += 1.0
        cv = self.cv
        cv.delete("all")
        self._round_rect(1, 1, w - 1, self.H - 1, self.H // 2, fill=self.BG, outline="")
        cy = self.H / 2.0
        if self.state == "idle":
            for dx in (-6.0, 0.0, 6.0):                            # три тусклые точки — «спит»
                px = w / 2.0 + dx
                cv.create_line(px, cy - 1.3, px, cy + 1.3, width=self.BARW,
                               fill=self.C_IDLE, capstyle="round")
        else:
            col  = self.C_REC if self.state == "recording" else self.C_WORK
            bars = self._bars(w)
            nb   = len(bars)
            step = (w - 2 * self.PAD) / (nb - 1) if nb > 1 else 0.0
            maxh = (self.H - 8) / 2.0
            for i, h in enumerate(bars):
                bx = self.PAD + i * step
                bh = max(1.2, h * maxh)
                cv.create_line(bx, cy - bh, bx, cy + bh, width=self.BARW,
                               fill=col, capstyle="round")
        self._idle_drawn = settled
        self.root.after(33, self._tick)

    def set(self, s):
        self.state = s
        self._idle_drawn = False   # состояние сменилось — форсируем 33мс до нового settle
        if s == "recording":
            self.tw, self.ta = float(self.W_REC),  self.A_REC
        elif s == "working":
            self.tw, self.ta = float(self.W_WORK), self.A_WORK
        else:
            self.tw, self.ta = float(self.W_IDLE), self.A_IDLE

    def run(self):
        self.root.mainloop()


def _worker(model, ind):
    """Фоновый поток: хоткей → запись → распознавание → вставка. Обновляет индикатор."""
    global _state
    rec = False
    while not _quit:
        try:
            ensure_stream()
            pressed = all(keyboard.is_pressed(k) for k in HOTKEY)  # ОБЕ клавиши комбо
            if pressed and not rec:
                rec = True; _state = "recording"; ind.set("recording"); start_rec()
            elif not pressed and rec:
                rec = False; _state = "working"; ind.set("working")
                stop_and_transcribe(model)
                _state = "idle"; ind.set("idle")
        except Exception as e:      # один сбой не должен ронять процесс
            log(f"[ошибка цикла, продолжаю]: {str(e)[:140]}")
            rec = False; _state = "idle"; ind.set("idle")
            try:
                if stream is not None: stream.close()
            except Exception: pass
        time.sleep(0.02)


def main():
    _install_exception_hooks()
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if not a.selftest:
        _single_instance()
    model = load_model(a.model)
    if a.selftest:
        selftest(model); return
    try:
        keyboard.add_hotkey("ctrl+alt+q", _request_quit)
    except Exception:
        pass
    open_stream()                                         # один раз на весь процесс — не на каждое нажатие
    threading.Thread(target=_heartbeat_loop, daemon=True).start()
    ind = Indicator()                                    # GUI на главном потоке (до лога — лог подтвердит, что поднялся)
    log("Готов. Держи [ПРАВЫЙ CTRL + ПРАВЫЙ ALT] → говори → отпусти = вставка. Индикатор снизу по центру. Выход: Ctrl+Alt+Q.")
    threading.Thread(target=_worker, args=(model, ind), daemon=True).start()
    ind.run()                                            # mainloop блокирует до выхода
    log("выход")

if __name__ == "__main__":
    main()
