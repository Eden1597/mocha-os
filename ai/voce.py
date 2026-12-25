#!/usr/bin/env python3
"""Mocha OS — dettatura vocale (tutto sul PC: niente audio in rete).

Registra dal microfono finché parli (si ferma da sola dopo un attimo di silenzio) e trascrive in italiano
con whisper.cpp (libwhisper del pacchetto Fedora «whisper-cpp», chiamata via ctypes).

    voce.py stato            -> JSON {"pronta": bool, "motivo": "..."}
    voce.py ascolta          -> righe JSON: {"stato": "ascolto"}, {"livello": 0..1}, {"stato": "trascrivo"},
                                poi {"testo": "..."} oppure {"errore": "..."}
    voce.py ascolta --testo  -> stampa solo il testo finale (per Hover)
    voce.py ferma            -> chiude l'ascolto in corso (come un silenzio)
    voce.py scarica [nome]   -> scarica il modello (small di default) in ~/.local/share/mochaglass-ai/voce
    voce.py prova FILE.wav   -> trascrive un file (16 kHz mono)
"""
import array
import ctypes
import json
import math
import os
import signal
import subprocess
import sys
import time
import urllib.request

HOME = os.path.expanduser("~")
DIR = os.path.join(HOME, ".local/share/mochaglass-ai/voce")
STOP = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "mocha-voce.stop")
PID = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "mocha-voce.pid")
RATE = 16000
GPU_PROVA = os.path.join(DIR, ".grafica-in-prova")
MODELS = {   # nome -> (file, dimensione indicativa)
    "small": ("ggml-small.bin", "466 MB"),
    "base": ("ggml-base.bin", "142 MB"),
    "turbo": ("ggml-large-v3-turbo-q5_0.bin", "547 MB"),
}
URL = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/"
SILENCE_END = float(os.environ.get("MOCHA_VOCE_PAUSA", 1.3))     # secondi di silenzio dopo aver parlato
MAX_LEN = float(os.environ.get("MOCHA_VOCE_MASSIMO", 45))
NO_SPEECH = 8.0          # se non dici niente per 8 s si chiude


def out(obj):
    print(json.dumps(obj, ensure_ascii=False), flush=True)


def model_path():
    for name in ("turbo", "small", "base"):
        p = os.path.join(DIR, MODELS[name][0])
        if os.path.exists(p) and os.path.getsize(p) > 10_000_000:
            return p
    return None


def lib_path():
    for p in ("libwhisper.so.1", "/usr/lib64/libwhisper.so.1"):
        try:
            ctypes.CDLL(p)
            return p
        except OSError:
            continue
    return None


def status():
    if not lib_path():
        return {"pronta": False, "motivo": "manca il motore: sudo dnf install whisper-cpp"}
    if not model_path():
        return {"pronta": False, "motivo": "manca il modello della voce: python3 ~/.local/share/mochaglass-ai/voce.py scarica"}
    return {"pronta": True, "motivo": ""}


# ------------------------------------------------------------------ registrazione
def record(on_level=None):
    """Registra PCM s16 mono a 16 kHz finché c'è voce; ritorna i campioni (array 'h')."""
    try:
        os.remove(STOP)
    except OSError:
        pass
    with open(PID, "w") as fh:
        fh.write(str(os.getpid()))
    p = subprocess.Popen(["pw-record", "--rate", str(RATE), "--channels", "1", "--format", "s16", "--raw", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    pcm = array.array("h")
    chunk = RATE // 10 * 2          # 100 ms
    noise, spoke, last_voice, t0 = None, False, 0.0, time.time()
    try:
        while True:
            b = p.stdout.read(chunk)
            if not b:
                break
            a = array.array("h", b[: len(b) // 2 * 2])
            pcm.extend(a)
            rms = math.sqrt(sum(x * x for x in a) / max(1, len(a)))
            now = time.time() - t0
            if noise is None or (not spoke and now < 0.6):
                noise = rms if noise is None else 0.7 * noise + 0.3 * rms
            thr = max(450.0, noise * 2.6)
            if rms > thr:
                spoke, last_voice = True, now
            if on_level:
                on_level(min(1.0, rms / 6000.0))
            if os.path.exists(STOP):
                break
            if spoke and now - last_voice > SILENCE_END:
                break
            if not spoke and now > NO_SPEECH:
                break
            if now > MAX_LEN:
                break
    finally:
        p.terminate()
        for f in (STOP, PID):
            try:
                os.remove(f)
            except OSError:
                pass
    return pcm if spoke else array.array("h")


# ------------------------------------------------------------------ trascrizione (libwhisper via ctypes)
def _maps(libname="libwhisper"):
    ranges = []
    with open("/proc/self/maps") as fh:
        for line in fh:
            if libname in line:
                a, b = line.split()[0].split("-")
                ranges.append((int(a, 16), int(b, 16)))
    return ranges


def _usable(ptr):
    libc = ctypes.CDLL("libc.so.6")
    libc.malloc_usable_size.restype = ctypes.c_size_t
    libc.malloc_usable_size.argtypes = [ctypes.c_void_p]
    return libc.malloc_usable_size(ptr)


def _blob(ptr):
    """Copia la struttura dei parametri (allocata da whisper) in un tipo ctypes passabile per valore."""
    n = _usable(ptr)
    n -= n % 8
    T = type("Params%d" % n, (ctypes.Structure,), {"_fields_": [("b", ctypes.c_uint64 * (n // 8))]})
    v = T()
    ctypes.memmove(ctypes.addressof(v), ptr, n)
    return v, n


def gpu_ok():
    """La grafica si usa se c'è e se l'ultima volta non ha fatto cadere il programma (si riprova dopo un giorno)."""
    if not os.path.exists("/dev/kfd"):
        return False
    try:
        return time.time() - os.path.getmtime(GPU_PROVA) > 86400
    except OSError:
        return True


class Motore:
    """Il modello caricato una volta e tenuto pronto (i sottotitoli lo usano di continuo). lang «auto» = la riconosce."""
    def __init__(self, lang="it"):
        self.lib = lib = ctypes.CDLL(lib_path())
        self.ctx = None
        model = model_path()
        if not model:
            raise RuntimeError("manca il modello della voce")
        # contesto: use_gpu è il primo campo bool. Con la grafica una frase richiede 1-2 secondi, col solo processore
        # anche un minuto (la libreria di Fedora è compilata senza le istruzioni veloci).
        lib.whisper_context_default_params_by_ref.restype = ctypes.c_void_p
        cparams, _ = _blob(lib.whisper_context_default_params_by_ref())
        self.gpu = gpu_ok()
        ctypes.memset(ctypes.addressof(cparams), 1 if self.gpu else 0, 1)
        lib.whisper_init_from_file_with_params.restype = ctypes.c_void_p
        lib.whisper_init_from_file_with_params.argtypes = [ctypes.c_char_p, type(cparams)]
        lib.whisper_full_default_params_by_ref.restype = ctypes.c_void_p
        lib.whisper_full_default_params_by_ref.argtypes = [ctypes.c_int]
        self.params, n = _blob(lib.whisper_full_default_params_by_ref(0))          # greedy
        base = ctypes.addressof(self.params)
        ctypes.c_int.from_address(base + 4).value = max(2, min(8, (os.cpu_count() or 4) - 2))   # n_threads
        # la lingua: il campo che punta alla stringa "en" di libwhisper
        rng = _maps()
        self.campo = next((base + off for off in range(8, n, 8)
                           if any(a <= ctypes.c_uint64.from_address(base + off).value < b for a, b in rng)
                           and ctypes.string_at(ctypes.c_uint64.from_address(base + off).value, 3) == b"en\x00"), None)
        if self.campo is None:
            raise RuntimeError("versione di whisper non riconosciuta (lingua)")
        self.lingua(lang)
        lib.whisper_full.argtypes = [ctypes.c_void_p, type(self.params), ctypes.POINTER(ctypes.c_float), ctypes.c_int]
        lib.whisper_full.restype = ctypes.c_int
        for f in ("whisper_full_n_segments", "whisper_full_lang_id", "whisper_free"):
            getattr(lib, f).argtypes = [ctypes.c_void_p]
        lib.whisper_free.restype = None
        lib.whisper_full_get_segment_text.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.whisper_full_get_segment_text.restype = ctypes.c_char_p
        lib.whisper_lang_str.argtypes = [ctypes.c_int]
        lib.whisper_lang_str.restype = ctypes.c_char_p
        if self.gpu:
            open(GPU_PROVA, "w").close()                    # se la grafica fa cadere il programma, la prossima volta si va di processore
        self.ctx = lib.whisper_init_from_file_with_params(model.encode(), cparams)
        if not self.ctx and self.gpu:
            self.gpu = False
            ctypes.memset(ctypes.addressof(cparams), 0, 1)
            self.ctx = lib.whisper_init_from_file_with_params(model.encode(), cparams)
        if not self.ctx:
            raise RuntimeError("il modello della voce non si apre")

    def lingua(self, lang):
        self._lang = ctypes.create_string_buffer(lang.encode())                    # va tenuta viva finché serve
        ctypes.c_uint64.from_address(self.campo).value = ctypes.addressof(self._lang)

    def scrivi(self, pcm):
        """-> (testo, lingua sentita)"""
        samples = (ctypes.c_float * len(pcm))(*[x / 32768.0 for x in pcm])
        if self.lib.whisper_full(self.ctx, self.params, samples, len(pcm)) != 0:
            raise RuntimeError("trascrizione non riuscita")
        if self.gpu and os.path.exists(GPU_PROVA):
            os.remove(GPU_PROVA)
        text = "".join(self.lib.whisper_full_get_segment_text(self.ctx, i).decode("utf-8", "replace")
                       for i in range(self.lib.whisper_full_n_segments(self.ctx)))
        return clean(text), (self.lib.whisper_lang_str(self.lib.whisper_full_lang_id(self.ctx)) or b"").decode()

    def chiudi(self):
        if self.ctx:
            self.lib.whisper_free(self.ctx)
            self.ctx = None


def transcribe(pcm, lang="it"):
    m = Motore(lang)
    try:
        return m.scrivi(pcm)[0]
    finally:
        m.chiudi()


def clean(text):
    t = " ".join(text.replace("\n", " ").split())
    for junk in ("[BLANK_AUDIO]", "(musica)", "[Musica]", "Sottotitoli a cura di QTSS", "Sottotitoli creati dalla comunità Amara.org"):
        t = t.replace(junk, "")
    return t.strip(" -")


# ------------------------------------------------------------------ comandi
def listen(text_only=False):
    st = status()
    if not st["pronta"]:
        if text_only:
            sys.exit(2)
        out({"errore": "Dettatura non pronta: " + st["motivo"]})
        return
    if not text_only:
        out({"stato": "ascolto"})
    last = [0.0]

    def level(v):
        if not text_only and time.time() - last[0] > 0.08:
            last[0] = time.time()
            out({"livello": round(v, 2)})
    pcm = record(level)
    if len(pcm) < RATE // 3:
        if not text_only:
            out({"errore": "Non ho sentito niente"})
        return
    if not text_only:
        out({"stato": "trascrivo"})
    try:
        t = transcribe(pcm)
    except Exception as e:
        if not text_only:
            out({"errore": "Dettatura: " + str(e)})
        return
    if text_only:
        print(t)
    else:
        out({"testo": t})


def stop():
    open(STOP, "w").close()


def download(name="small"):
    fname, size = MODELS[name]
    os.makedirs(DIR, exist_ok=True)
    dst = os.path.join(DIR, fname)
    tmp = dst + ".part"
    print("Scarico %s (%s) da huggingface.co/ggerganov/whisper.cpp…" % (fname, size), flush=True)
    with urllib.request.urlopen(URL + fname, timeout=60) as r, open(tmp, "wb") as fh:
        total, got, shown = int(r.headers.get("Content-Length") or 0), 0, -1
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            fh.write(b)
            got += len(b)
            pct = got * 100 // total if total else 0
            if pct != shown and pct % 5 == 0:
                shown = pct
                print("  %d%%" % pct, flush=True)
    with open(tmp, "rb") as fh:
        if fh.read(4) not in (b"lmgg", b"ggml"):
            os.remove(tmp)
            raise SystemExit("Il file scaricato non è un modello whisper: cancellato.")
    os.replace(tmp, dst)
    print("Fatto:", dst)


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "stato"
    if cmd == "stato":
        out(status())
    elif cmd == "ascolta":
        signal.signal(signal.SIGTERM, lambda *a: stop())
        listen("--testo" in argv)
    elif cmd == "ferma":
        stop()
    elif cmd == "scarica":
        download(argv[2] if len(argv) > 2 else "small")
    elif cmd == "prova":
        import wave
        with wave.open(argv[2]) as w:
            pcm = array.array("h", w.readframes(w.getnframes()))
        print(transcribe(pcm))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv)
