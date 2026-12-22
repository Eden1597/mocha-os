"""Tempo d'uso degli ultimi 7 giorni (dal widget, cliccando) e riepilogo della settimana (domenica sera)."""
import datetime
import os

import core

DIR = os.path.join(core.HOME, ".local/state/mochaglass-screentime")
GG = ["Lun", "Mar", "Mer", "Gio", "Ven", "Sab", "Dom"]
# finestre di sistema che non sono «app usate» (richieste di password, ecc.)
SKIP = ("polkit", "org.kde.polkit-kde-authentication-agent-1", "org.kde.plasmashell", "org.kde.krunner", "ksmserver",
        "org.kde.ksecretd", "kwalletd6", "ksmserver-logout-greeter", "xdg-desktop-portal-kde", "org.freedesktop.impl.portal.desktop.kde")
SKIP_NAMES = ("Agente di autenticazione di PolicyKit", "PolicyKit")
RENAME = {"Mocha OS Tools": "Strumenti di Mocha", "Impostazioni di sistema": "Impostazioni KDE"}


def day_data(day):
    return core.load_json(os.path.join(DIR, day.strftime("%Y-%m-%d") + ".json"), {}).get("apps", {})


def summary(today=None, days=7):
    today = today or datetime.date.today()
    per_day, apps, prev = [], {}, 0
    for i in range(days - 1, -1, -1):
        d = today - datetime.timedelta(days=i)
        data = day_data(d)
        tot = sum(a.get("secs", 0) for a in data.values())
        per_day.append({"label": "Oggi" if i == 0 else GG[d.weekday()], "secs": tot})
        for k, a in data.items():
            name = a.get("name", k)
            if any(x in k for x in SKIP) or any(x in name for x in SKIP_NAMES):
                continue
            if k.startswith("python"):           # finestre di Mocha avviate da Python senza nome proprio
                k, name, a = "mochaglass-tools", "Mocha OS Tools", dict(a, icon="mochaglass-impostazioni")
            e = apps.setdefault(k, {"name": RENAME.get(name, name), "icon": a.get("icon", ""), "secs": 0})
            if k == "mochaglass-tools":
                e["icon"] = "mochaglass-impostazioni"
            e["secs"] += a.get("secs", 0)
    for i in range(days, days * 2):
        prev += sum(a.get("secs", 0) for a in day_data(today - datetime.timedelta(days=i)).values())
    total = sum(d["secs"] for d in per_day)
    top = sorted((a for a in apps.values() if a["secs"] >= 60), key=lambda a: -a["secs"])[:8]
    active_days = sum(1 for d in per_day if d["secs"] > 0) or 1
    return {"days": per_day, "apps": top, "total": total, "avg": total // active_days, "prev": prev}


def main(cmd, args):
    from PySide6.QtCore import QObject, Slot

    class Api(QObject):
        @Slot(result="QVariantMap")
        def data(self):
            s = summary()
            s["title"] = "La tua settimana" if cmd == "riepilogo" else "Tempo d'uso"
            return s

    return core.run("Week", Api())
