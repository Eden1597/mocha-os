"""Pillola privacy: in alto al centro finche' un'app usa microfono o webcam. Clic: microfono muto/attivo."""
import json
import os
import subprocess
import sys


def _extras():
    sys.path.insert(0, os.path.expanduser("~/.local/share/mochaglass-auto"))
    import extras
    return extras


def microfono():
    """Chi usa il microfono e se è muto: tre domande a PulseAudio, da fare solo quando qualcosa cambia."""
    ex = _extras()
    so = json.loads(subprocess.run(["pactl", "-f", "json", "list", "source-outputs"], capture_output=True,
                                   text=True).stdout or "[]")
    srcs = json.loads(subprocess.run(["pactl", "-f", "json", "list", "sources"], capture_output=True,
                                     text=True).stdout or "[]")
    names = {s["index"]: s["name"] for s in srcs}
    for o in so:
        o["source"] = names.get(o.get("source"), str(o.get("source")))
    default = subprocess.run(["pactl", "get-default-source"], capture_output=True, text=True).stdout.strip()
    muted = any(s["name"] == default and s.get("mute") for s in srcs)
    return {"mic": ex.mic_users(so), "muted": muted}


def state():
    return dict(microfono(), cam=_extras().camera_users())


def main(cmd, args):
    from PySide6.QtCore import QObject, Slot
    import core

    class Api(QObject):
        @Slot(result="QVariantMap")
        def state(self):
            return state()

        @Slot()
        def toggleMic(self):
            subprocess.run(["pactl", "set-source-mute", "@DEFAULT_SOURCE@", "toggle"])

        @Slot()
        def settings(self):
            subprocess.Popen(["python3", core.HERE + "/kcm.py", "kcm_pulseaudio"])

    return core.run("Privacy", Api(), layer=True)
