#!/usr/bin/env python3
"""Meteo per il widget a vetro: Open-Meteo (gratuito, senza chiave), posizione della citta' del
fuso orario (la stessa della giornata). Risposta in cache per 30 minuti; senza rete resta l'ultima."""
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request
sys.path.append(os.path.expanduser("~/.local/share/mochaglass-lingue"))
from lingua import LINGUA, di_serie, nome_giorno, trad  # noqa: E402

HOME = os.path.expanduser("~")
CACHE = os.path.join(HOME, ".cache/mochaglass-widgets/weather.json")
CONFIG = os.path.join(HOME, ".config/mochaglass/widgets.json")
MAX_AGE = 30 * 60

# codici WMO -> (testo, icona di giorno, icona di notte): icone simboliche Adwaita
FEW = ("weather-few-clouds", "weather-few-clouds-night")
WMO = {
    0: (trad("Sereno"), "weather-clear", "weather-clear-night"),
    1: (trad("Poco nuvoloso"),) + FEW, 2: (trad("Parzialmente nuvoloso"),) + FEW,
    3: (trad("Nuvoloso"), "weather-overcast", "weather-overcast"),
    45: (trad("Nebbia"), "weather-fog", "weather-fog"), 48: (trad("Nebbia"), "weather-fog", "weather-fog"),
    **{c: (trad("Pioviggine"), "weather-showers-scattered", "weather-showers-scattered") for c in (51, 53, 55)},
    **{c: (trad("Pioggia gelata"), "weather-showers", "weather-showers") for c in (56, 57, 66, 67)},
    61: (trad("Pioggia debole"), "weather-showers", "weather-showers"),
    63: (trad("Pioggia"), "weather-showers", "weather-showers"),
    65: (trad("Pioggia forte"), "weather-showers", "weather-showers"),
    71: (trad("Neve debole"), "weather-snow", "weather-snow"), 73: (trad("Neve"), "weather-snow", "weather-snow"),
    75: (trad("Neve forte"), "weather-snow", "weather-snow"), 77: (trad("Nevischio"), "weather-snow", "weather-snow"),
    80: (trad("Rovesci"), "weather-showers-scattered", "weather-showers-scattered"),
    81: (trad("Rovesci"), "weather-showers", "weather-showers"), 82: (trad("Rovesci forti"), "weather-showers", "weather-showers"),
    85: (trad("Neve a tratti"), "weather-snow", "weather-snow"), 86: (trad("Neve a tratti"), "weather-snow", "weather-snow"),
    95: (trad("Temporale"), "weather-storm", "weather-storm"),
    96: (trad("Temporale con grandine"), "weather-storm", "weather-storm"),
    99: (trad("Temporale con grandine"), "weather-storm", "weather-storm"),
}
PLACES = {"Rome": trad("Roma"), "Milan": trad("Milano"), "Naples": trad("Napoli"), "Turin": trad("Torino"), "Florence": trad("Firenze"),
          "Venice": trad("Venezia"), "Genoa": trad("Genova"), "London": trad("Londra"), "Paris": trad("Parigi"), "Berlin": trad("Berlino"),
          "Madrid": "Madrid", "Lisbon": trad("Lisbona"), "Vienna": trad("Vienna"), "Zurich": trad("Zurigo"), "Athens": trad("Atene")}


def place(tzname):
    city = tzname.rsplit("/", 1)[-1].replace("_", " ")
    return PLACES.get(city, city)


def mood(code, day):
    """Atmosfera per lo sfondo del widget."""
    if code in (95, 96, 99):
        return "storm"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow"
    if code in (45, 48):
        return "fog"
    if code >= 51:
        return "rain"
    if code >= 2:
        return "cloudy-day" if day else "cloudy-night"
    return "clear-day" if day else "clear-night"


def icon(code, day=True):
    w = WMO.get(code)
    return (w[1] if day else w[2]) if w else "weather-severe-alert"


def nome_del_giorno(data, i):
    return trad("Oggi") if i == 0 else nome_giorno(dt.date.fromisoformat(data).weekday(), True).capitalize()


def nella_lingua(data):
    """Previsioni salvate quando il PC parlava un'altra lingua: i testi si riscrivono dal codice WMO e dalla data, senza rete."""
    if "code" not in data or not data.get("dal"):
        return data
    dal = dt.date.fromisoformat(data["dal"])
    return dict(data, text=WMO.get(data["code"], ("—",))[0],
                days=[dict(g, name=nome_del_giorno((dal + dt.timedelta(days=i)).isoformat(), i)) for i, g in enumerate(data["days"])])


def summarize(j):
    cur = j["current"]
    day = bool(cur.get("is_day", 1))
    now = dt.datetime.fromisoformat(cur["time"])
    hours = []
    # 12 ore: il widget piccolo ne mostra 6, quello grande tutte; "rain" = probabilita' di pioggia (%)
    hj = j["hourly"]
    rain = hj.get("precipitation_probability") or [None] * len(hj["time"])
    for t, temp, code, pr in zip(hj["time"], hj["temperature_2m"], hj["weather_code"], rain):
        when = dt.datetime.fromisoformat(t)
        if when > now and len(hours) < 12:
            hours.append({"h": when.strftime("%H"), "temp": round(temp), "icon": icon(code, 7 <= when.hour < 18),
                          "rain": round(pr) if pr is not None else None})
    days = []
    for i, (d, code, hi, lo) in enumerate(zip(j["daily"]["time"], j["daily"]["weather_code"],
                                              j["daily"]["temperature_2m_max"], j["daily"]["temperature_2m_min"])):
        days.append({"name": nome_del_giorno(d, i), "max": round(hi), "min": round(lo), "icon": icon(code)})
    code = cur["weather_code"]
    return {"temp": round(cur["temperature_2m"]), "feels": round(cur["apparent_temperature"]),
            "text": WMO.get(code, ("—",))[0], "code": code, "dal": (j["daily"]["time"] or [""])[0],
            "icon": icon(code, day), "day": day, "mood": mood(code, day),
            "humidity": round(cur.get("relative_humidity_2m", 0)), "wind": round(cur.get("wind_speed_10m", 0)),
            "hours": hours, "days": days,
            "sunrise": (j["daily"].get("sunrise") or [""])[0][11:16], "sunset": (j["daily"].get("sunset") or [""])[0][11:16]}


def forecast_url(lat, lon, units="celsius"):
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%.3f&longitude=%.3f"
           "&current=temperature_2m,apparent_temperature,weather_code,is_day,wind_speed_10m,relative_humidity_2m"
           "&hourly=temperature_2m,weather_code,precipitation_probability"
           "&daily=weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset"
           "&timezone=auto&forecast_days=7" % (lat, lon))
    return url + ("&temperature_unit=fahrenheit" if units == "fahrenheit" else "")


def fetch_json(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "mochaglass-widgets"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def fetch(lat, lon, units="celsius"):
    return fetch_json(forecast_url(lat, lon, units))


def geocode_url(name):
    return ("https://geocoding-api.open-meteo.com/v1/search?count=1&language=" + LINGUA[:2] + "&format=json&name="
            + urllib.parse.quote(name.strip()))


def geocode(name, fetch_json=fetch_json):
    """Nome di citta' -> {name, lat, lon} (Open-Meteo, senza chiave), o None se non trovata."""
    r = (fetch_json(geocode_url(name)).get("results") or [None])[0]
    if not r:
        return None
    return {"name": r["name"], "lat": round(r["latitude"], 2), "lon": round(r["longitude"], 2)}


def _scrivi(percorso, testo):
    """Scrive tutto o niente. Il file provvisorio ha un nome suo: al cambio di lingua scrivono insieme widget e isola."""
    tmp = "%s.%d.tmp" % (percorso, os.getpid())
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(testo)
    os.replace(tmp, percorso)


def load_config():
    try:
        with open(CONFIG) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def save_config(cfg):
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
    _scrivi(CONFIG, json.dumps(cfg, indent=1, ensure_ascii=False))


AUTO_MAX_AGE = 30 * 60


def search(name, fetch_json=fetch_json, count=6):
    """Suggerimenti per Studio: nome, regione e paese, piu' le coordinate esatte nel valore."""
    url = geocode_url(name).replace("count=1", "count=%d" % count)
    out = []
    for r in fetch_json(url).get("results") or []:
        label = ", ".join(x for x in (r.get("name"), r.get("admin1"), r.get("country")) if x)
        lat, lon = round(r["latitude"], 2), round(r["longitude"], 2)
        out.append({"label": label, "value": "%s|%s|%s" % (label, lat, lon)})
    return out


def parse_place(value):
    parts = (value or "").split("|")
    if len(parts) != 3:
        return None
    try:
        return {"name": parts[0].split(",")[0].strip(), "lat": float(parts[1]), "lon": float(parts[2])}
    except ValueError:
        return None


def geoclue_locate(timeout=15):
    """Posizione dal servizio di localizzazione (GeoClue): (lat, lon, precisione in m) o None."""
    try:
        import dbus
        from dbus.mainloop.glib import DBusGMainLoop
        from gi.repository import GLib
        DBusGMainLoop(set_as_default=True)
        bus = dbus.SystemBus()
        mgr = dbus.Interface(bus.get_object("org.freedesktop.GeoClue2", "/org/freedesktop/GeoClue2/Manager"),
                             "org.freedesktop.GeoClue2.Manager")
        cl = bus.get_object("org.freedesktop.GeoClue2", mgr.GetClient())
        props = dbus.Interface(cl, "org.freedesktop.DBus.Properties")
        props.Set("org.freedesktop.GeoClue2.Client", "DesktopId", "org.kde.plasmashell")
        props.Set("org.freedesktop.GeoClue2.Client", "RequestedAccuracyLevel", dbus.UInt32(6))   # vie
        loop, res = GLib.MainLoop(), {}

        def upd(old, new):
            lp = dbus.Interface(bus.get_object("org.freedesktop.GeoClue2", new), "org.freedesktop.DBus.Properties")
            g = lambda k: float(lp.Get("org.freedesktop.GeoClue2.Location", k))
            res["fix"] = (g("Latitude"), g("Longitude"), g("Accuracy"))
            loop.quit()
        cl.connect_to_signal("LocationUpdated", upd, dbus_interface="org.freedesktop.GeoClue2.Client")
        dbus.Interface(cl, "org.freedesktop.GeoClue2.Client").Start()
        GLib.timeout_add_seconds(timeout, loop.quit)
        loop.run()
        try:
            dbus.Interface(cl, "org.freedesktop.GeoClue2.Client").Stop()
        except Exception:
            pass
        return res.get("fix")
    except Exception:
        return None


def reverse_name(j):
    a = j.get("address") or {}
    for k in ("city", "town", "village", "municipality", "hamlet", "county"):
        if a.get(k):
            return a[k]
    return None


def reverse_lookup(lat, lon, fetch_json=fetch_json):
    url = ("https://nominatim.openstreetmap.org/reverse?format=jsonv2&zoom=10&accept-language=%s&lat=%.2f&lon=%.2f"
           % (LINGUA[:2], lat, lon))
    try:
        return reverse_name(fetch_json(url))
    except Exception:
        return None


def locate_named():
    fix = geoclue_locate()
    if not fix:
        return None
    lat, lon = round(fix[0], 2), round(fix[1], 2)
    return {"lat": lat, "lon": lon, "name": reverse_lookup(lat, lon) or trad("Qui"), "accuracy": round(fix[2]),
            "lingua": LINGUA}


def in_rete(percorsi=("/proc/net/route", "/proc/net/ipv6_route")):
    """C'è una strada verso l'esterno? Lettura immediata: senza, cercare la posizione farebbe aspettare 15 secondi per niente."""
    try:
        with open(percorsi[0]) as fh:
            if any(r.split()[1:2] == ["00000000"] for r in fh.readlines()[1:]):
                return True
        with open(percorsi[1]) as fh:
            return any(r.startswith("0" * 32 + " 00 ") and r.split()[-1] != "lo" for r in fh)
    except (OSError, IndexError):
        return True


def _breve(url):
    return fetch_json(url, 5)


def nome_tradotto(w, fetch_json=_breve):
    """Il nome del posto salvato, nella lingua di adesso («Roma» -> «Rome»). Senza risposta resta com'è e si riprova la volta dopo."""
    if w.get("lingua") == LINGUA:
        return
    w["name"] = di_serie(w["name"], ["Qui"])                 # il segnaposto non ha bisogno della rete
    if w["name"] == trad("Qui"):
        w["lingua"] = LINGUA
    elif "query" not in w:                                   # posizione automatica
        nome = reverse_lookup(w["lat"], w["lon"], fetch_json)
        if nome:
            w.update(name=nome, lingua=LINGUA)
    else:                                                    # città scelta: la stessa, riconosciuta dalle coordinate
        try:
            trovate = fetch_json(geocode_url(w["name"]).replace("count=1", "count=20")).get("results") or []
        except Exception:
            return
        for r in trovate:
            if abs(r["latitude"] - w["lat"]) < 0.02 and abs(r["longitude"] - w["lon"]) < 0.02:
                w["name"] = r["name"]
                break
        w["lingua"] = LINGUA


def location(cfg, coords, tz, now=None, locate=None, rete=in_rete):
    """(lat, lon, nome). Modalita' automatica: GeoClue (rinnovata ogni 30 min), altrimenti la citta'
    scelta, altrimenti la citta' del fuso orario. Aggiorna cfg["auto"] se trova una posizione nuova."""
    now = time.time() if now is None else now
    if cfg.get("mode") == "auto":
        a = cfg.get("auto")
        if a and now - a.get("at", 0) < AUTO_MAX_AGE:
            return a["lat"], a["lon"], a["name"]
        collegato = rete()
        fix = (locate or locate_named)() if collegato else None
        if fix:
            cfg["auto"] = dict(fix, at=now)
            return fix["lat"], fix["lon"], fix["name"]
        if a and (not collegato or now - a.get("at", 0) < 24 * 3600):     # ultima posizione nota, se di oggi; senza rete sempre
            return a["lat"], a["lon"], a["name"]
    w = cfg.get("where")
    if w:
        return w["lat"], w["lon"], w["name"]
    lat, lon = coords()
    return round(lat, 2), round(lon, 2), place(tz)


def invecchia(data, at, now):
    """Previsioni lette ieri o prima, rimesse in pari con oggi: via i giorni e le ore passati. None se non ne resta."""
    prima, oggi = dt.datetime.fromtimestamp(at), dt.datetime.fromtimestamp(now)
    via = (oggi.date() - prima.date()).days
    days = [dict(g) for g in data.get("days", [])[max(0, via):]]
    if not days:
        return None
    days[0]["name"] = trad("Oggi")
    passate = int((now - at) // 3600)
    return dict(data, days=days, hours=data.get("hours", [])[passate:], stale=True, letto=int(at))


def salva_cache(cache, c):
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    _scrivi(cache, json.dumps(c))


def get(lat, lon, cache=CACHE, fetch=fetch, now=None, units="celsius"):
    now = time.time() if now is None else now
    try:
        with open(cache) as fh:
            c = json.load(fh)
    except (OSError, ValueError):
        c = None
    # v=3: testi riscrivibili in un'altra lingua (una cache vecchia si rifa')
    if c and c.get("lingua") != LINGUA:
        c["data"] = nella_lingua(c["data"])
        if c.get("v") == 3:                                  # anche per chi legge il file da sé: l'isola
            c["lingua"] = LINGUA
            salva_cache(cache, c)
    if c and c.get("v") == 3 and now - c["at"] < MAX_AGE and c.get("pos") == [lat, lon] and c.get("units", "celsius") == units:
        return c["data"]
    try:
        data = summarize(fetch(lat, lon, units))
    except Exception:
        if c:
            vecchie = invecchia(c["data"], c["at"], now)
            if vecchie:
                return vecchie
        return {"error": trad("Meteo non raggiungibile")}
    salva_cache(cache, {"v": 3, "at": now, "pos": [lat, lon], "units": units, "lingua": LINGUA, "data": data})
    return data

def coords():
    sys.path.insert(0, os.path.join(HOME, ".local/share/mochaglass-accent"))
    try:
        import daycycle
        return daycycle.coords(daycycle.load(daycycle.CONF, daycycle.DEFAULT))
    except Exception:
        return 41.9, 12.5


def tzname():
    try:
        return os.path.realpath("/etc/localtime").split("zoneinfo/", 1)[1]
    except IndexError:
        return ""


def set_city(name):
    """Studio: citta' scelta ("" = quella del fuso orario). Stampa il nome trovato o un errore."""
    cfg = load_config()
    if not name.strip():
        cfg.pop("where", None)
        save_config(cfg)
        return "ok: automatica"
    if (cfg.get("where") or {}).get("query") == name.strip():
        return "ok: " + cfg["where"]["name"]
    exact = parse_place(name)
    if exact:
        cfg["where"] = dict(exact, query=name.strip(), lingua=LINGUA)
        save_config(cfg)
        return "ok: " + exact["name"]
    try:
        w = geocode(name)
    except Exception:
        return trad("errore: meteo non raggiungibile, riprova")
    if not w:
        return trad("errore: città non trovata")
    cfg["where"] = dict(w, query=name.strip(), lingua=LINGUA)
    save_config(cfg)
    return "ok: " + w["name"]


def set_mode(mode):
    cfg = load_config()
    cfg["mode"] = "auto" if mode == "auto" else "city"
    if cfg["mode"] != "auto":
        cfg.pop("auto", None)
    save_config(cfg)
    return "ok"


def set_units(units):
    cfg = load_config()
    cfg["units"] = "fahrenheit" if units == "fahrenheit" else "celsius"
    save_config(cfg)
    return "ok"


LOCK_JS = os.path.join(HOME, ".local/share/plasma/shells/org.kde.plasma.desktop/contents/lockscreen/MochaWeather.js")


def lock_snapshot(w, path=LOCK_JS, now=None):
    """Copia ridotta del meteo per la lockscreen (che non puo' usare la rete): temperatura, testo, icona, luogo."""
    if "temp" not in w or not os.path.isdir(os.path.dirname(path)):
        return False
    snap = {k: w.get(k) for k in ("temp", "text", "icon", "day", "place")}
    snap["at"] = int((now if now is not None else time.time()) * 1000)
    text = ".pragma library\n// scritto dal widget meteo Mocha OS per la vista a riposo della lockscreen\nvar w = %s;\n" % (
        json.dumps(snap, ensure_ascii=False))
    _scrivi(path, text)
    return True


if __name__ == "__main__":
    if sys.argv[1:2] == ["city"]:
        print(set_city(" ".join(sys.argv[2:])))
    elif sys.argv[1:2] == ["search"]:
        try:
            print(json.dumps(search(" ".join(sys.argv[2:])), ensure_ascii=False))
        except Exception:
            print("[]")
    elif sys.argv[1:2] == ["mode"]:
        print(set_mode(sys.argv[2] if len(sys.argv) > 2 else "city"))
    elif sys.argv[1:2] == ["locate"]:
        print(json.dumps(locate_named() or {}, ensure_ascii=False))
    elif sys.argv[1:2] == ["units"]:
        print(set_units(sys.argv[2] if len(sys.argv) > 2 else "celsius"))
    else:
        cfg = load_config()
        posti = lambda: json.dumps([cfg.get("auto"), cfg.get("where")], sort_keys=True)
        before = posti()
        for w in (cfg.get("auto") if cfg.get("mode") == "auto" else None, cfg.get("where")):
            if w and in_rete():
                nome_tradotto(w)
        lat, lon, name = location(cfg, coords, tzname())
        if posti() != before:
            save_config(cfg)
        out = dict(get(lat, lon, units=cfg.get("units", "celsius")), place=name)
        print(json.dumps(out, ensure_ascii=False))
        lock_snapshot(out)
