"""Audio: uscita successiva in un tocco (con pillola OSD) e mixer di vetro (uscite + volume per app)."""
import json
import re
import subprocess
import os
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402


def pactl_json(*what):
    r = subprocess.run(["pactl", "-f", "json", "list"] + list(what), capture_output=True, text=True)
    try:
        return json.loads(r.stdout or "[]")
    except ValueError:
        return []


def nice(sink):
    """Nome e icona leggibili per un'uscita."""
    p = sink.get("properties", {})
    desc = sink.get("description", sink.get("name", ""))
    bus, name = p.get("device.bus", ""), sink.get("name", "")
    ff = p.get("device.form_factor", "")
    if "bluez" in name or bus == "bluetooth":
        return desc, "audio-headphones-bluetooth" if ff != "speaker" else "audio-speakers"
    if "hdmi" in name or "HDMI" in desc:
        m = re.search(r"\[([^\]]+)\]", desc)
        return "Monitor %s (HDMI)" % (m.group(1) if m else ""), "video-display"
    if bus == "usb":
        return re.sub(r"\s+(Stereo|Analog|Digital)\b.*$", "", desc, flags=re.I) or desc, \
            "audio-headphones" if ff in ("headphone", "headset") else "audio-speakers"
    if "analog" in name:
        return trad("Jack audio (cuffie o casse)"), "audio-headphones"
    return desc, "audio-card"


def outputs():
    out = []
    default = subprocess.run(["pactl", "get-default-sink"], capture_output=True, text=True).stdout.strip()
    for s in pactl_json("sinks"):
        label, icon = nice(s)
        vol = s.get("volume", {})
        pct = int(next(iter(vol.values()), {}).get("value_percent", "0%").rstrip("%")) if vol else 0
        out.append({"name": s["name"], "label": label, "icon": icon, "default": s["name"] == default,
                    "volume": pct, "muted": s.get("mute", False), "index": s["index"]})
    return out


def set_default(name):
    subprocess.run(["pactl", "set-default-sink", name])
    for si in pactl_json("sink-inputs"):          # sposta anche i suoni gia' in corso
        subprocess.run(["pactl", "move-sink-input", str(si["index"]), name], capture_output=True)


def next_output(outs):
    if not outs:
        return None
    i = next((k for k, o in enumerate(outs) if o["default"]), -1)
    return outs[(i + 1) % len(outs)]


def streams():
    out = []
    for si in pactl_json("sink-inputs"):
        p = si.get("properties", {})
        if p.get("media.role") == "event" or p.get("application.id") == "org.PulseAudio.pavucontrol":
            continue
        vol = si.get("volume", {})
        pct = int(next(iter(vol.values()), {}).get("value_percent", "0%").rstrip("%")) if vol else 0
        out.append({"index": si["index"], "app": p.get("application.name") or p.get("media.name") or trad("App"),
                    "media": p.get("media.name", ""), "icon": p.get("application.icon_name") or
                    (p.get("application.process.binary", "") or "audio-x-generic"), "volume": pct, "muted": si.get("mute", False)})
    return out


def main(cmd, args):
    import core
    if args[:1] == ["prossima"]:
        o = next_output(outputs())
        if o:
            set_default(o["name"])
            core.osd(o["label"], o["icon"])
        return 0

    from PySide6.QtCore import QObject, Slot

    class Api(QObject):
        @Slot(result="QVariantList")
        def outputs(self):
            return outputs()

        @Slot(result="QVariantList")
        def streams(self):
            return streams()

        @Slot(str)
        def setDefault(self, name):
            set_default(name)

        @Slot(int, int)
        def setSinkVolume(self, index, pct):
            subprocess.run(["pactl", "set-sink-volume", str(index), "%d%%" % pct])

        @Slot(int, int)
        def setStreamVolume(self, index, pct):
            subprocess.run(["pactl", "set-sink-input-volume", str(index), "%d%%" % pct])

        @Slot(int, bool)
        def muteStream(self, index, m):
            subprocess.run(["pactl", "set-sink-input-mute", str(index), "1" if m else "0"])

        @Slot(int, bool)
        def muteSink(self, index, m):
            subprocess.run(["pactl", "set-sink-mute", str(index), "1" if m else "0"])

    return core.run("Mixer", Api(), layer=True)
