"""Coda di operazioni asincrone: nessuna chiamata blocca l'interfaccia."""
import itertools
import os
import re
import signal

from PySide6.QtCore import Property, QObject, QProcess, Signal

PCT_RE = re.compile(r"(?:Percentage:\s*(\d{1,3})\b)|(?:(\d{1,3})(?:[.,]\d+)?\s*%)")
CANCEL_HINTS = ("not authorized", "dismissed", "non autorizzat", "authentication failed",
                "request dismissed", "not allowed for user")
NET_HINTS = ("timeout was reached", "could not resolve", "impossibile scaricare",
             "failed to download", "network is unreachable", "connection refused",
             "curl: (6)", "curl: (7)", "curl: (28)", "curl: (56)", "temporary failure in name",
             "urlopen error", "name or service not known", "timed out", "connection reset",
             "download interrotto")
MESSAGES = {
    "network": "La connessione si è interrotta o è cambiata durante l'operazione. "
               "Controlla la rete e premi Riprova.",
    "cancelled": "Operazione annullata.",
    "error": "L'operazione non è riuscita.",
}
_ids = itertools.count(1)
STORE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse_progress(line):
    m = None
    for m in PCT_RE.finditer(line):
        pass
    if not m:
        return None
    val = int(m.group(1) or m.group(2))
    return val if 0 <= val <= 100 else None


def classify_failure(code, output):
    low = (output or "").lower()
    if code in (126, 127) or any(h in low for h in CANCEL_HINTS):
        return "cancelled"
    if any(h in low for h in NET_HINTS):
        return "network"
    return "error"


class Job(QObject):
    changed = Signal()
    finished = Signal(str)          # stato finale

    def __init__(self, title, argv, kind, parent=None):
        super().__init__(parent)
        self._id = next(_ids)
        self._title, self.argv, self._kind = title, list(argv), kind
        self._state, self._progress, self._message = "queued", 0, ""
        self.output = ""
        self.proc = None
        self.user_cancel = False

    def _set(self, **kw):
        for k, v in kw.items():
            setattr(self, "_" + k, v)
        self.changed.emit()

    @Property(int, constant=True)
    def jobId(self):
        return self._id

    @Property(str, notify=changed)
    def title(self):
        return self._title

    @Property(str, notify=changed)
    def state(self):
        return self._state

    @Property(int, notify=changed)
    def progress(self):
        return self._progress

    @Property(str, notify=changed)
    def message(self):
        return self._message

    @Property(str, constant=True)
    def kind(self):
        return self._kind

    @Property(bool, constant=True)
    def cancellable(self):
        """pkexec gira come root: dopo l'autorizzazione non si può fermare."""
        return self.argv[:1] != ["pkexec"]

    @Property(bool, notify=changed)
    def active(self):
        return self._state in ("queued", "running")


class JobQueue(QObject):
    changed = Signal()
    networkWarning = Signal(str)
    jobFinished = Signal(QObject)

    def __init__(self, parent=None, paused=False):
        super().__init__(parent)
        self.jobs = []
        self.paused = paused  # True: accoda senza avviare processi (test)

    # ------------------------------------------------------------ API
    def submit(self, title, argv, kind):
        job = Job(title, argv, kind, self)
        self.jobs.append(job)
        self.changed.emit()
        self._pump()
        return job

    def cancel(self, job):
        if job.state == "queued":
            job._set(state="cancelled", message=MESSAGES["cancelled"])
            self.changed.emit()
        elif job.state == "running" and job.proc and job.cancellable:
            job.user_cancel = True
            pid = job.proc.processId()
            if job.argv[:1] == ["pkcon"] and pid:
                os.kill(pid, signal.SIGINT)   # pkcon annulla la transazione PackageKit
            else:
                job.proc.terminate()

    def retry(self, job):
        if job.state in ("failed", "cancelled"):
            job.output, job.user_cancel = "", False
            job._set(state="queued", progress=0, message="")
            self.changed.emit()
            self._pump()

    def clear_finished(self):
        self.jobs = [j for j in self.jobs if j.active]
        self.changed.emit()

    def running(self):
        return [j for j in self.jobs if j.state == "running"]

    def on_connection_changed(self, *_):
        if self.running():
            self.networkWarning.emit(
                "La connessione di rete è cambiata mentre un'operazione è in corso: "
                "se si ferma, premi Riprova quando la rete è stabile.")

    # ------------------------------------------------------------ interno
    def _pump(self):
        if self.paused:
            return
        busy = {j.kind for j in self.jobs if j.state == "running"}
        for job in self.jobs:
            if job.state == "queued" and job.kind not in busy:
                busy.add(job.kind)
                self._start(job)

    def _start(self, job):
        p = QProcess(self)
        p.setProcessChannelMode(QProcess.MergedChannels)
        p.setWorkingDirectory(STORE_ROOT)  # per "python3 -m mochastore.backends.fetch"
        job.proc = p
        job._set(state="running", progress=0, message="")
        p.readyReadStandardOutput.connect(lambda: self._read(job))
        p.finished.connect(lambda code, _st: self._done(job, code))
        p.errorOccurred.connect(lambda err: self._error(job, err))
        p.start(job.argv[0], job.argv[1:])
        self.changed.emit()

    def _read(self, job):
        data = bytes(job.proc.readAllStandardOutput()).decode(errors="replace")
        job.output += data
        for line in re.split(r"[\r\n]+", data):
            pct = parse_progress(line)
            if pct is not None and pct > job.progress:
                job._set(progress=pct)
                self.changed.emit()
            elif line.strip():
                job._set(message=line.strip()[:160])

    def _error(self, job, err):
        if err == QProcess.FailedToStart and job.state == "running":
            job._set(state="failed", message="Non riesco ad avviare «%s»: forse non è installato." % job.argv[0])
            self._finish(job)

    def _done(self, job, code):
        if job.state != "running":
            return
        if code == 0:
            job._set(state="done", progress=100, message="Completato.")
        elif job.user_cancel:
            job._set(state="cancelled", message=MESSAGES["cancelled"])
        else:
            why = classify_failure(code, job.output)
            last = [ln for ln in job.output.strip().splitlines() if ln.strip()]
            detail = (" " + last[-1].strip()[:200]) if last and why == "error" else ""
            job._set(state="cancelled" if why == "cancelled" else "failed",
                     message=MESSAGES[why] + detail)
        self._finish(job)

    def _finish(self, job):
        if job.proc:
            job.proc.deleteLater()
            job.proc = None
        job.finished.emit(job.state)
        self.jobFinished.emit(job)
        self.changed.emit()
        self._pump()
