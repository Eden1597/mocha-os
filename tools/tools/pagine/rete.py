"""Connessioni, hotspot, Bluetooth, proxy e desktop remoto.

Le password non passano mai dagli argomenti dei comandi (si vedrebbero nell'elenco dei processi): si danno a
NetworkManager via D-Bus o sull'ingresso di nmcli.
"""
import os
import random
import re
import subprocess
import sys
import time
import uuid

from .base import Conf, Errore, bus, fai, metti, pagina, proprieta, scrivi, sh

NM = "org.freedesktop.NetworkManager"
HOTSPOT = "Hotspot Mocha OS"


def campi(riga):
    """Una riga di «nmcli -t»: separa ai due punti, tranne quelli scritti «\\:»."""
    return [re.sub(r"\\(.)", r"\1", x) for x in re.split(r"(?<!\\):", riga)]


def nm(*a, timeout=12):
    return [campi(r) for r in sh("nmcli", "-t", *a, timeout=timeout).splitlines() if r]


def scheda_wifi():
    return next((d[0] for d in nm("-f", "DEVICE,TYPE,STATE", "device") if d[1] == "wifi" and d[2] not in ("unmanaged", "unavailable")), "")


def segnale_testo(n):
    return "ottimo" if n >= 75 else "buono" if n >= 50 else "discreto" if n >= 30 else "debole"


def icona_segnale(n):
    return "network-wireless-signal-%s-symbolic" % ("excellent" if n >= 75 else "good" if n >= 50 else "ok" if n >= 30 else "weak")


def reti_vicine(righe):
    """[(nome, segnale, sicurezza, collegata, frequenza)] una per nome, la più forte; prima quella in uso."""
    out = {}
    for uso, ssid, seg, sic, fr in righe:
        if not ssid:
            continue
        n = int(seg or 0)
        vecchia = out.get(ssid)
        if not vecchia or uso == "*" or (n > vecchia[1] and not vecchia[3]):
            out[ssid] = (ssid, n, sic, uso == "*", fr)
    return sorted(out.values(), key=lambda r: (not r[3], -r[1]))


def errore_nm(testo):
    t = testo.lower()
    if "secrets were required" in t or "802-11-wireless-security" in t or "psk" in t:
        return "Password sbagliata. Controllala e riprova."
    if "no network with ssid" in t or "not found" in t:
        return "Non trovo più questa rete. Avvicinati e riprova."
    if "timeout" in t or "expired" in t:
        return "La rete non ha risposto in tempo. Riprova."
    if "not authorized" in t or "insufficient privileges" in t:
        return "Annullato: serviva la password."
    return "Collegamento non riuscito. Riprova fra poco."


def nmcli(*a, timeout=45, ingresso=None):
    try:
        r = subprocess.run(["nmcli", *a], capture_output=True, text=True, timeout=timeout, input=ingresso, env=dict(os.environ, LC_ALL="C.UTF-8"))
    except (OSError, subprocess.SubprocessError):
        raise Errore("La rete non ha risposto in tempo. Riprova.")
    if r.returncode:
        raise Errore(errore_nm(r.stderr + r.stdout))
    return r.stdout


def collega_nuova(nome, password, sicurezza, scheda):
    """Prova la rete; se non va, toglie la connessione appena creata: non resta una rete salvata che non funziona."""
    from gi.repository import GLib
    s = lambda v: GLib.Variant("s", v)  # noqa: E731
    ident = str(uuid.uuid4())
    c = {"connection": {"id": s(nome), "type": s("802-11-wireless"), "uuid": s(ident)},
         "802-11-wireless": {"ssid": GLib.Variant("ay", nome.encode()), "mode": s("infrastructure")}}
    if password:
        solo3 = "WPA3" in sicurezza and "WPA2" not in sicurezza
        if len(password) < 8 and not solo3:
            raise Errore("La password di una rete Wi-Fi ha almeno 8 caratteri.")
        c["802-11-wireless-security"] = {"key-mgmt": s("sae" if solo3 else "wpa-psk"), "psk": s(password)}
    dev = bus(NM, "/org/freedesktop/NetworkManager", NM, "GetDeviceByIpIface", "s", (scheda,), sistema=True, risposta=True)[0]
    r = bus(NM, "/org/freedesktop/NetworkManager", NM, "AddAndActivateConnection", "a{sa{sv}}oo", (c, dev, "/"), sistema=True, attesa=120000, risposta=True)
    for _ in range(60):
        time.sleep(0.5)
        st = proprieta(NM, r[1], NM + ".Connection.Active", sistema=True).get("State", 4)
        if st == 2:
            return "Collegato a «%s»." % nome
        if st == 4:
            break
    bus(NM, r[0], NM + ".Settings.Connection", "Delete", sistema=True)
    raise Errore("Non riesco a collegarmi a «%s». %s" % (nome, "Controlla la password e riprova." if password else "Riprova fra poco."))


def leggi_connessione(ident):
    out = {}
    for r in nm("-f", "connection,802-11-wireless,802-11-wireless-security,ipv4", "connection", "show", ident):
        out[r[0]] = ":".join(r[1:])
    return out


def password_di(ident):
    r = sh("nmcli", "-s", "-g", "802-11-wireless-security.psk", "connection", "show", ident)
    if not r:
        raise Errore("La password non è salvata qui, oppure la rete non ne ha.")
    return "La password è: " + re.sub(r"\\(.)", r"\1", r)


def cambia_password(ident, v):
    """nmcli non dice sempre se ha rifiutato il valore: si rilegge."""
    if not re.fullmatch(r"[ -~]{8,63}", v):
        raise Errore("La password va da 8 a 63 caratteri, senza lettere accentate.")
    nmcli("connection", "edit", ident, ingresso="set 802-11-wireless-security.psk %s\nsave persistent\nquit\n" % v)
    if re.sub(r"\\(.)", r"\1", sh("nmcli", "-s", "-g", "802-11-wireless-security.psk", "connection", "show", ident)) != v:
        raise Errore("La password non è stata accettata. Provane un'altra.")


def _ip_valido(v):
    p = v.split(".")
    return len(p) == 4 and all(x.isdigit() and int(x) < 256 for x in p)


def dettagli_rete(ident, attiva, scheda, wifi=True):
    c = leggi_connessione(ident)

    def cambia(chiave, si="yes", no="no"):
        return lambda v: nmcli("connection", "modify", ident, chiave, si if v is True else no if v is False else v) and None

    def riattiva():
        if attiva:
            nmcli("connection", "up", ident)

    def f(b):
        if attiva and scheda:
            d = {r[0]: ":".join(r[1:]) for r in nm("-f", "GENERAL.HWADDR,CAPABILITIES.SPEED,IP4,IP6", "device", "show", scheda)}
            ip = d.get("IP4.ADDRESS[1]", "").split("/")[0]
            if ip:
                b.info("Indirizzo IP", ip, copia=True)
            if d.get("IP4.GATEWAY"):
                b.info("Router", d["IP4.GATEWAY"], copia=True)
            dns = [v for k, v in d.items() if k.startswith("IP4.DNS")]
            if dns:
                b.info("DNS in uso", ", ".join(dns))
            if d.get("CAPABILITIES.SPEED") and d["CAPABILITIES.SPEED"] != "unknown":
                b.info("Velocità del collegamento", d["CAPABILITIES.SPEED"].replace("Mb/s", "Mbit/s"))
            if d.get("GENERAL.HWADDR"):
                b.info("Indirizzo della scheda (MAC)", d["GENERAL.HWADDR"], copia=True)
        b.interruttore("auto", "Collega da solo", "Quando la rete è a portata", c.get("connection.autoconnect") == "yes", cambia("connection.autoconnect"))
        b.interruttore("cons", "Connessione a consumo", "Per l'hotspot del telefono: gli aggiornamenti grandi aspettano",
                       c.get("connection.metered") in ("yes", "guess-yes"), cambia("connection.metered", "yes", "unknown"))
        if wifi:
            b.interruttore("casuale", "Indirizzo privato", "La rete non riconosce questo PC dal suo indirizzo vero. Vale dal prossimo collegamento",
                           c.get("802-11-wireless.cloned-mac-address") in ("random", "stable", "stable-ssid"),
                           cambia("802-11-wireless.cloned-mac-address", "stable", ""))

        def dns_(v):
            ip = [x for x in re.split(r"[,\s]+", v.strip()) if x]
            if not all(_ip_valido(x) for x in ip):
                raise Errore("Scrivi indirizzi come 1.1.1.1, separati da una virgola.")
            nmcli("connection", "modify", ident, "ipv4.dns", " ".join(ip), "ipv4.ignore-auto-dns", "yes" if ip else "no")
            riattiva()
            return "DNS cambiati." if ip else "Uso di nuovo i DNS della rete."
        b.testo("dns", "DNS scelti da te", "Vuoto: li decide la rete", c.get("ipv4.dns", ""), dns_, esempio="1.1.1.1, 9.9.9.9")
        if wifi and c.get("802-11-wireless-security.key-mgmt") in ("wpa-psk", "sae"):
            def nuova(v):
                cambia_password(ident, v)
                riattiva()
                return "Password cambiata."
            b.testo("psk", "Nuova password", "Se è cambiata sul router", "", nuova, segreto=True)
    return f


@pagina("kcm_networkmanagement", "Connessioni", "Wi-Fi, cavo e VPN", ogni=12)
def connessioni(b):
    salvate = nm("-f", "NAME,UUID,TYPE,ACTIVE,DEVICE", "connection", "show")
    sch = scheda_wifi()
    acceso = sh("nmcli", "radio", "wifi") == "enabled"
    b.sezione("Wi-Fi")
    b.interruttore("wifi", "Wi-Fi", "" if sch or not acceso else "Non trovo nessuna scheda Wi-Fi", acceso, lambda v: nmcli("radio", "wifi", "on" if v else "off") and None)
    note = {}
    for n, u, t, att, dev in salvate:
        if t == "802-11-wireless" and n != HOTSPOT:
            # il profilo può chiamarsi in un altro modo: conta il nome vero della rete
            ssid = re.sub(r"\\(.)", r"\1", sh("nmcli", "-g", "802-11-wireless.ssid", "connection", "show", u)) or n
            if ssid not in note or att == "yes":
                note[ssid] = (u, att == "yes", dev)
    viste = set()
    if acceso and sch:
        righe = [r for r in nm("-f", "IN-USE,SSID,SIGNAL,SECURITY,FREQ", "device", "wifi", "list", timeout=20) if len(r) == 5]
        for ssid, forza, sic, usa, fr in reti_vicine(righe)[:25]:
            viste.add(ssid)
            banda = "6 GHz" if fr.startswith(("59", "6", "7")) else "5 GHz" if fr.startswith("5") else "2,4 GHz"
            sotto = ("Collegato · " if usa else "Salvata · " if ssid in note else "") + "segnale " + segnale_testo(forza) + " · " + (banda if sic else banda + " · senza password")
            nota = note.get(ssid)
            if usa and nota:
                az = [("giu", "Scollega", lambda _, u=nota[0]: nmcli("connection", "down", u) and None)]
            elif nota:
                az = [("su", "Collega", lambda _, u=nota[0], s=ssid: nmcli("connection", "up", u) and "Collegato a «%s»." % s)]
            elif "802.1X" in sic:
                az = [("kde", "Collega", lambda _: ("kde", "kcm_networkmanagement"))]
            elif not sic:
                az = [("su", "Collega", lambda _, s=ssid: collega_nuova(s, "", "", sch))]
            else:
                b.voce("n" + ssid, ssid, sotto, icona_segnale(forza), (),
                       lambda c, s=ssid, k=sic: c.testo("pw", "Password", "", "", lambda v: collega_nuova(s, v, k, sch), segreto=True, bottone="Collega"), apri="Collega")
                continue
            if nota:
                if sic:
                    az.append(("pw", "Mostra password", lambda _, u=nota[0]: password_di(u)))
                az.append(("via", "Dimentica", lambda _, u=nota[0], s=ssid: nmcli("connection", "delete", u) and "«%s» dimenticata." % s, {"pericolo": True, "conferma": "Per ricollegarti dovrai rimettere la password."}))
            b.voce("n" + ssid, ssid, sotto, icona_segnale(forza), az, dettagli_rete(nota[0], usa, sch) if nota else None, forte=usa)

        b.voce("nascosta", "Rete nascosta", "Se il nome non compare in elenco", "network-wireless-symbolic", [("vai", "Aggiungi…", lambda _: ("kde", "kcm_networkmanagement"))])
    altre = [(n, v) for n, v in note.items() if n not in viste]
    if altre:
        b.sezione("Reti salvate", "Non sono a portata adesso.")
        for n, (u, att, dev) in altre:
            b.voce("s" + u, n, "", "network-wireless-symbolic",
                   [("pw", "Mostra password", lambda _, u=u: password_di(u)),
                    ("via", "Dimentica", lambda _, u=u, n=n: nmcli("connection", "delete", u) and "«%s» dimenticata." % n, {"pericolo": True, "conferma": "Per ricollegarti dovrai rimettere la password."})],
                   dettagli_rete(u, att, dev))
    cavi = [r for r in salvate if r[2] == "802-3-ethernet"]
    schede = [d for d in nm("-f", "DEVICE,TYPE,STATE", "device") if d[1] == "ethernet"]
    if cavi or schede:
        b.sezione("Cavo", "" if any(d[2] == "connected" for d in schede) else "Nessun cavo collegato.")
        for n, u, t, att, dev in cavi:
            b.voce("c" + u, n, "Collegato" if att == "yes" else "", "network-wired-symbolic",
                   [("via", "Dimentica", lambda _, u=u, n=n: nmcli("connection", "delete", u) and "«%s» dimenticata." % n, {"pericolo": True, "conferma": "Per ricollegarti dovrai rimettere la password."})],
                   dettagli_rete(u, att == "yes", dev, wifi=False), forte=att == "yes")
    b.sezione("VPN", "Fa passare Internet da un'altra rete, per esempio quella dell'ufficio.")
    for n, u, t, att, dev in salvate:
        if t in ("vpn", "wireguard"):
            su = att == "yes"
            b.voce("v" + u, n, "Collegata" if su else "Non collegata", "network-vpn-symbolic",
                   [("gira", "Scollega" if su else "Collega", lambda _, u=u, s=su: nmcli("connection", "down" if s else "up", u, timeout=60) and None),
                    ("via", "Togli", lambda _, u=u, n=n: nmcli("connection", "delete", u) and "«%s» tolta." % n, {"pericolo": True, "conferma": "Per riaverla servirà di nuovo il suo file."})], forte=su)

    def importa(_):
        f = sh("kdialog", "--title", "Scegli il file della VPN", "--getopenfilename", os.path.expanduser("~"), "File di configurazione (*.conf *.ovpn)", timeout=600)
        if not f:
            return None
        try:
            tipo = "wireguard" if "[Interface]" in open(f, encoding="utf-8", errors="replace").read(20000) else "openvpn"
            nmcli("connection", "import", "type", tipo, "file", f)
        except (OSError, Errore):
            raise Errore("Non riesco a leggere questo file. Controlla che sia quello della VPN, o fattelo rimandare.")
        return "VPN aggiunta."
    b.voce("imp", "Aggiungi una VPN", "Con il file .conf o .ovpn che ti hanno dato", "list-add-symbolic", [("vai", "Scegli il file…", importa)])


# ------------------------------------------------------------------ hotspot
def password_nuova():
    """Facile da dettare: niente lettere che si confondono."""
    r = random.SystemRandom()
    return "-".join("".join(r.choice("abcdefghkmnpqrstuvwxyz23456789") for _ in range(4)) for _ in range(3))


def hotspot_salvato():
    for r in nm("-f", "NAME,UUID,ACTIVE", "connection", "show"):
        if r[0] == HOTSPOT:
            d = {x[0]: ":".join(x[1:]) for x in nm("-s", "-f", "802-11-wireless.ssid,802-11-wireless.band,802-11-wireless-security.psk", "connection", "show", r[1])}
            return {"uuid": r[1], "attivo": r[2] == "yes", "nome": d.get("802-11-wireless.ssid", ""), "banda": d.get("802-11-wireless.band", ""), "psk": d.get("802-11-wireless-security.psk", "")}
    return None


def crea_hotspot(scheda, nome, psk, banda=""):
    from gi.repository import GLib
    s = lambda v: GLib.Variant("s", v)  # noqa: E731
    w = {"ssid": GLib.Variant("ay", nome.encode()), "mode": s("ap")}
    if banda:
        w["band"] = s(banda)
    c = {"connection": {"id": s(HOTSPOT), "type": s("802-11-wireless"), "uuid": s(str(uuid.uuid4())), "autoconnect": GLib.Variant("b", False), "interface-name": s(scheda)},
         "802-11-wireless": w, "802-11-wireless-security": {"key-mgmt": s("wpa-psk"), "psk": s(psk), "proto": GLib.Variant("as", ["rsn"])},
         "ipv4": {"method": s("shared")}, "ipv6": {"method": s("ignore")}}
    bus(NM, "/org/freedesktop/NetworkManager/Settings", NM + ".Settings", "AddConnection", "a{sa{sv}}", (c,), sistema=True, attesa=120000, risposta=True)


@pagina("kcm_mobile_hotspot", "Hotspot", "Condividi Internet di questo PC", ogni=6)
def hotspot(b):
    sch, h = scheda_wifi(), hotspot_salvato()
    if not sch and not (h and h["attivo"]):
        b.sezione("", "Per l'hotspot serve una scheda Wi-Fi accesa. Accendi il Wi-Fi e torna qui.")
        return
    cavo = any(d[0] == "ethernet" and d[1] == "connected" for d in nm("-f", "TYPE,STATE", "device"))
    su = bool(h and h["attivo"])
    nome = h["nome"] if h else "Mocha OS"

    def accendi(v):
        if not v:
            nmcli("connection", "down", HOTSPOT)
            return "Hotspot spento. Il Wi-Fi torna a collegarsi da solo."
        if not hotspot_salvato():
            crea_hotspot(sch, nome, password_nuova())
        nmcli("connection", "up", HOTSPOT)
        return "Hotspot acceso."
    b.sezione("", "" if cavo or su else "Una scheda Wi-Fi fa una cosa alla volta: accendendo l'hotspot, questo PC si scollega dal Wi-Fi. "
              "Perché gli altri abbiano Internet, collega il PC con il cavo o con il telefono via USB.")
    b.interruttore("su", "Hotspot", "Acceso: gli altri vedono «%s»" % nome if su else "Spento", su, accendi, conferma="" if su or cavo else "Scollega il Wi-Fi: sicuro?")

    def modifica(chiave):
        def f(v):
            v = v.strip()
            if chiave == "ssid":
                if not v or len(v.encode()) > 32:
                    raise Errore("Il nome va da 1 a 32 caratteri.")
                if not h:
                    crea_hotspot(sch, v, password_nuova())
                else:
                    nmcli("connection", "modify", HOTSPOT, "802-11-wireless.ssid", v)
            elif chiave == "psk":
                if not re.fullmatch(r"[ -~]{8,63}", v):
                    raise Errore("La password va da 8 a 63 caratteri, senza lettere accentate.")
                if not h:
                    crea_hotspot(sch, nome, v)
                else:
                    cambia_password(h["uuid"], v)
            else:
                nmcli("connection", "modify", HOTSPOT, "802-11-wireless.band", v)
            if su:
                nmcli("connection", "up", HOTSPOT)
            return "Salvato."
        return f
    b.sezione("Come si presenta")
    b.testo("nome", "Nome della rete", "", nome, modifica("ssid"))
    b.testo("psk", "Password", "Almeno 8 caratteri" if h else "Ne preparo una io alla prima accensione, oppure scrivila qui", h["psk"] if h else "", modifica("psk"), segreto=True)
    if h:
        b.scelta("banda", "Banda", "2,4 GHz arriva più lontano, 5 GHz è più veloce", h["banda"], [("", "Automatica"), ("bg", "2,4 GHz"), ("a", "5 GHz")], modifica("band"))
    if su:
        chi = [r.split() for r in sh("ip", "neigh", "show", "dev", sch).splitlines()]
        chi = [c for c in chi if c and "." in c[0] and c[-1] not in ("FAILED", "INCOMPLETE")]
        b.sezione("Collegati ora", "" if chi else "Ancora nessuno.")
        for c in chi:
            b.info(c[0], next((x for x in c if x.count(":") == 5), ""))


# ------------------------------------------------------------------ Bluetooth
BT = "org.bluez"
ICONE_BT = {"audio-headset": "audio-headset-symbolic", "audio-headphones": "audio-headphones-symbolic", "audio-card": "audio-speakers-symbolic", "phone": "smartphone-symbolic",
            "input-mouse": "input-mouse-symbolic", "input-keyboard": "input-keyboard-symbolic", "input-gaming": "input-gaming-symbolic", "computer": "computer-symbolic"}


def bluez():
    r = bus(BT, "/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects", sistema=True)
    ad, dev = None, []
    for p, i in (r[0] if r else {}).items():
        if BT + ".Adapter1" in i and not ad:
            ad = (p, i[BT + ".Adapter1"])
        if BT + ".Device1" in i:
            dev.append((p, i[BT + ".Device1"], i.get(BT + ".Battery1", {}).get("Percentage")))
    return ad, dev


def errore_bt(e):
    t = str(e).lower()
    if "auth" in t or "reject" in t or "cancel" in t:
        return Errore("Codice non confermato. Riprova e accetta su tutti e due i dispositivi.")
    if "page-timeout" in t or "host" in t or "timeout" in t or "timed out" in t or "not ready" in t or "unknown" in t:
        return Errore("Non risponde: controlla che sia acceso e vicino, poi riprova.")
    return Errore("Collegamento non riuscito. Riprova con il dispositivo in modalità abbinamento.")


@pagina("kcm_bluetooth", "Bluetooth", "Cuffie, mouse e altri dispositivi", ogni=5)
def bluetooth(b):
    ad, dev = bluez()
    if not ad:
        b.sezione("", "Non trovo il Bluetooth su questo PC, oppure è bloccato da un tasto. Prova a riaccenderlo.")
        return
    p, a = ad
    b.sezione()

    def accendi(v):
        if v:
            sh("rfkill", "unblock", "bluetooth")
        metti(BT, p, BT + ".Adapter1", "Powered", "b", v, sistema=True)
    b.interruttore("on", "Bluetooth", "", a.get("Powered"), accendi)
    if not a.get("Powered"):
        return
    b.interruttore("vis", "Visibile agli altri", "Solo mentre abbini qualcosa partendo dal telefono", a.get("Discoverable"),
                   lambda v: metti(BT, p, BT + ".Adapter1", "Discoverable", "b", v, sistema=True))

    def chiama(metodo, q, attesa=40000):
        try:
            bus(BT, q, BT + ".Device1", metodo, sistema=True, attesa=attesa, risposta=True)
        except Errore as e:
            raise errore_bt(e)
    miei = [d for d in dev if d[1].get("Paired")]
    b.sezione("I tuoi dispositivi", "" if miei else "Ancora nessuno.")
    for q, d, batt in sorted(miei, key=lambda x: (not x[1].get("Connected"), x[1].get("Alias", "").lower())):
        su = d.get("Connected")
        sotto = ("Collegato" if su else "Non collegato") + (" · batteria %d%%" % batt if batt is not None and su else "")

        def det(c, q=q, d=d):
            c.testo("nome", "Nome", "Solo su questo PC", d.get("Alias", ""), lambda v: metti(BT, q, BT + ".Device1", "Alias", "s", v.strip(), sistema=True), bottone="Rinomina")
            c.interruttore("fid", "Si collega da solo", "", d.get("Trusted"), lambda v: metti(BT, q, BT + ".Device1", "Trusted", "b", v, sistema=True))
            c.info("Indirizzo", d.get("Address", ""))
        b.voce("d" + q, d.get("Alias") or d.get("Address"), sotto, ICONE_BT.get(d.get("Icon"), "network-bluetooth-symbolic"),
               [("gira", "Scollega" if su else "Collega", lambda _, q=q, su=su: chiama("Disconnect" if su else "Connect", q)),
                ("via", "Dimentica", lambda _, q=q: bus(BT, p, BT + ".Adapter1", "RemoveDevice", "o", (q,), sistema=True, risposta=True) and None, {"pericolo": True, "conferma": "Per usarlo di nuovo dovrai riabbinarlo."})], det, forte=su)
    cerca = a.get("Discovering")
    nuovi = [d for d in dev if not d[1].get("Paired") and d[1].get("Name")]
    b.sezione("Aggiungi un dispositivo", "Mettilo in modalità abbinamento: di solito si tiene premuto il tasto Bluetooth.")

    def cerca_(_):
        # bluetoothctl resta in vita per la durata della ricerca, poi si chiude da solo
        subprocess.Popen(["bluetoothctl", "--timeout", "40", "scan", "on"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        time.sleep(1.5)
        return "Cerco per 40 secondi: i dispositivi compaiono qui sotto."
    b.voce("cerca", "Sto cercando…" if cerca else "Cerca dispositivi vicini", "", "system-search-symbolic", [] if cerca else [("vai", "Cerca", cerca_, {"scelto": True})])
    for q, d, _ in sorted(nuovi, key=lambda x: -(x[1].get("RSSI") or -200))[:15]:
        def abbina(_, q=q, d=d):
            r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "mt.py"), "abbina", q],
                               capture_output=True, text=True, timeout=120)       # con i codici nella nostra finestra
            if r.returncode:
                raise errore_bt(r.stdout or r.stderr)
            metti(BT, q, BT + ".Device1", "Trusted", "b", True, sistema=True)
            chiama("Connect", q)
            return "«%s» abbinato." % (d.get("Alias") or "Dispositivo")
        b.voce("d" + q, d.get("Alias"), "", ICONE_BT.get(d.get("Icon"), "network-bluetooth-symbolic"), [("abb", "Abbina", abbina)])


# ------------------------------------------------------------------ proxy
def _avvisa_proxy():
    from .base import segnale
    segnale("/KIO/Scheduler", "org.kde.KIO.Scheduler", "reparseSlaveConfiguration")


@pagina("kcm_proxy", "Proxy", "Uscire su Internet passando da un server")
def proxy(b):
    c = Conf("kioslaverc")
    G = "Proxy Settings"
    tipo = c.leggi(G, "ProxyType", "0")

    def set_(chiave):
        def f(v):
            scrivi("kioslaverc", G, chiave, v)
            _avvisa_proxy()
        return f
    b.sezione("", "Serve di solito solo in ufficio o a scuola: i dati li dà chi gestisce la rete. Vale per le app di KDE; Firefox e Chrome lo seguono se glielo dici nelle loro impostazioni.")
    b.scelta("tipo", "Proxy", "", tipo, [("0", "Nessuno"), ("3", "Trovalo da solo"), ("2", "Con un indirizzo di configurazione"), ("1", "Scritto a mano"), ("4", "Quello del sistema")], set_("ProxyType"))
    if tipo == "2":
        b.testo("pac", "Indirizzo di configurazione", "", c.leggi(G, "Proxy Config Script"), set_("Proxy Config Script"), esempio="http://…/proxy.pac")
    if tipo == "1":
        def server(chiave, schema):
            def f(v):
                v = v.strip()
                if not v:
                    return set_(chiave)("")
                m = re.fullmatch(r"(?:\w+://)?([\w.-]+)[: ](\d{1,5})", v)
                if not m or int(m.group(2)) > 65535:
                    raise Errore("Scrivi nome e porta, per esempio proxy.ufficio.it:8080.")
                set_(chiave)("%s://%s %s" % (schema, m.group(1), m.group(2)))
            return f

        def mostra(v):
            return re.sub(r"^\w+://", "", v).replace(" ", ":")
        b.sezione("Server")
        for chiave, testo, schema in (("httpProxy", "Siti http", "http"), ("httpsProxy", "Siti https", "http"), ("socksProxy", "SOCKS", "socks")):
            b.testo(chiave, testo, "", mostra(c.leggi(G, chiave)), server(chiave, schema), esempio="nome:porta")
        b.testo("no", "Senza proxy per", "Separati da una virgola", c.leggi(G, "NoProxyFor"), set_("NoProxyFor"), esempio="localhost, .ufficio.it")


# ------------------------------------------------------------------ desktop remoto
@pagina("kcm_krdpserver", "Desktop remoto", "Controllare questo PC da un altro", ogni=6)
def remoto(b):
    U = "app-org.kde.krdpserver.service"
    c = Conf("krdpserverrc")
    su = sh("systemctl", "--user", "is-active", U) == "active"
    auto = sh("systemctl", "--user", "is-enabled", U) == "enabled"
    sistema = c.si("General", "SystemUserEnabled", True)
    utenti = [u for u in c.leggi("General", "Users").split(",") if u]
    b.sezione("", "Chi conosce la password può vedere e usare questo PC. Accendilo solo in una rete di cui ti fidi, e spegnilo quando hai finito.")
    if not su and not (c.leggi("General", "Certificate") or os.path.exists(os.path.expanduser("~/.local/share/krdpserver/krdp.crt"))):
        b.voce("primo", "Da preparare la prima volta", "La pagina di KDE crea il certificato e chiede il permesso di mostrare lo schermo", "preferences-desktop-remote-desktop-symbolic",
               [("vai", "Prepara…", lambda _: ("kde", "kcm_krdpserver"), {"scelto": True})])
        return
    b.interruttore("su", "Desktop remoto", "Acceso" if su else "Spento", su, lambda v: fai("systemctl", "--user", "start" if v else "stop", U, errore="Non riesco ad avviarlo") and None)
    b.interruttore("auto", "Accendi all'accesso", "", auto, lambda v: fai("systemctl", "--user", "enable" if v else "disable", U) and None)
    ip = [r.split()[3].split("/")[0] for r in sh("ip", "-o", "-4", "addr", "show", "scope", "global").splitlines()]
    b.sezione("Per collegarti", "Dall'altro PC usa «Connessione Desktop remoto» di Windows, o KRDC su Linux.")
    for x in ip[:2]:
        b.info("Indirizzo", "%s:%s" % (x, c.leggi("General", "ListenPort", "3389")), copia=True)
    b.info("Chi può entrare", (os.environ.get("USER", "") + " con la password del PC" if sistema else "") + ("" if not utenti else (", " if sistema else "") + ", ".join(utenti)) or "Nessuno")
    b.cursore("qual", "Qualità dell'immagine", "Più alta, più dati", c.intero("General", "Quality", 100), 10, 100, 10, lambda v: scrivi("krdpserverrc", "General", "Quality", int(v)), unita="%")
