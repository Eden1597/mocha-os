"""Lingua, data e ora, cartelle, cronologia, portafoglio, segnalazioni, ricerca file, informazioni, utente, accessibilità."""
import os
import re
import subprocess

from .base import Conf, Errore, bus, cartella_conf, fai, kwin, metti, pagina, proprieta, scrivi, sh


# ------------------------------------------------------------------ lingua e formati
def lingue():
    """[(it_IT, «Italiano (Italia)»)] fra quelle installate davvero."""
    from PySide6.QtCore import QLocale
    out = {}
    for r in sh("locale", "-a").splitlines():
        m = re.fullmatch(r"([a-z]{2,3}_[A-Z]{2})\.utf-?8", r, re.I)
        if m:
            l = QLocale(m.group(1))
            n, t = l.nativeLanguageName(), l.nativeTerritoryName()
            if n and l.name() == m.group(1):
                out[m.group(1)] = "%s (%s)" % (n[:1].upper() + n[1:], t)
    return sorted(out.items(), key=lambda x: x[1].lower())


@pagina("kcm_regionandlang", "Lingua e formati", "Lingua, date, numeri e valuta")
def lingua(b):
    c = Conf("plasma-localerc")
    lang = c.leggi("Formats", "LANG") or os.environ.get("LANG", "it_IT.UTF-8")
    el = [(k + ".UTF-8", t) for k, t in lingue()]
    b.sezione("", "Le lingue cambiano dal prossimo accesso.")
    trad = c.leggi("Translations", "LANGUAGE").split(":")[0]

    def cambia(v):
        scrivi("plasma-localerc", "Formats", "LANG", v)
        scrivi("plasma-localerc", "Translations", "LANGUAGE", v.split("_")[0])
        return "Dal prossimo accesso Mocha OS sarà in «%s»." % dict(el).get(v, v)
    b.scelta("lin", "Lingua", "Gli strumenti di Mocha OS per ora sono solo in italiano", next((k for k, _ in el if k.split("_")[0] == trad and k == lang), lang), el, cambia)
    b.sezione("Formati")
    for chiave, titolo in (("LC_TIME", "Date e ore"), ("LC_NUMERIC", "Numeri"), ("LC_MONETARY", "Valuta"), ("LC_MEASUREMENT", "Misure"), ("LC_PAPER", "Carta")):
        from PySide6.QtCore import QDate, QLocale
        ora = c.leggi("Formats", chiave, "")
        l = QLocale((ora or lang).split(".")[0])
        es = {"LC_TIME": lambda: l.toString(QDate.currentDate(), QLocale.LongFormat), "LC_NUMERIC": lambda: l.toString(1234.56, "f", 2),
              "LC_MONETARY": lambda: l.toCurrencyString(1234.5), "LC_MEASUREMENT": lambda: "Chilometri" if l.measurementSystem() == QLocale.MetricSystem else "Miglia", "LC_PAPER": lambda: ""}[chiave]()
        b.scelta(chiave, titolo, es, ora, [("", "Come la lingua")] + el, lambda v, k=chiave: scrivi("plasma-localerc", "Formats", k, v or None))


# ------------------------------------------------------------------ data e ora
@pagina("kcm_clock", "Data e ora", "Ora, fuso orario e sincronizzazione", ogni=20)
def ora(b):
    T = ("org.freedesktop.timedate1", "/org/freedesktop/timedate1", "org.freedesktop.timedate1")
    p = proprieta(*T, sistema=True)
    zone = (bus(*T, "ListTimezones", sistema=True) or [[]])[0]

    def chiama(metodo, firma, valori):
        bus(*T, metodo, firma, valori, sistema=True, attesa=120000, risposta=True)
    b.sezione()
    b.interruttore("ntp", "Ora da Internet", "Sempre precisa", p.get("NTP"), lambda v: chiama("SetNTP", "bb", (bool(v), True)))
    b.scelta("fuso", "Fuso orario", "", p.get("Timezone", ""), [(z, z.replace("_", " ").replace("/", " / ")) for z in zone], lambda v: chiama("SetTimezone", "sb", (v, True)))
    if not p.get("NTP"):
        import datetime as dt

        def imposta(v):
            for f in ("%d/%m/%Y %H:%M", "%d/%m/%Y %H.%M"):
                try:
                    t = dt.datetime.strptime(v.strip(), f)
                    break
                except ValueError:
                    t = None
            if not t:
                raise Errore("Scrivila così: 31/12/2026 18:30.")
            chiama("SetTime", "xbb", (int(t.timestamp() * 1e6), False, True))
            return "Ora cambiata."
        b.testo("ora", "Data e ora", "Giorno/mese/anno e ora", dt.datetime.now().strftime("%d/%m/%Y %H:%M"), imposta)
    b.sezione("Orologio")
    b.voce("oro", "Aspetto dell'orologio", "I modelli si scelgono in Mocha Studio", "preferences-system-time-symbolic", [("vai", "Apri Studio", lambda _: ("mocha", "studio"))])


# ------------------------------------------------------------------ cartelle
CARTELLE = [("DESKTOP", "Scrivania"), ("DOCUMENTS", "Documenti"), ("DOWNLOAD", "Scaricati"), ("PICTURES", "Immagini"), ("MUSIC", "Musica"), ("VIDEOS", "Video"), ("TEMPLATES", "Modelli"), ("PUBLICSHARE", "Pubblici")]


def leggi_cartelle():
    out = {}
    try:
        for r in open(os.path.join(cartella_conf(), "user-dirs.dirs"), encoding="utf-8"):
            m = re.match(r'XDG_(\w+)_DIR="(.*)"', r.strip())
            if m:
                out[m.group(1)] = m.group(2).replace("$HOME", os.path.expanduser("~"))
    except OSError:
        pass
    return out


@pagina("kcm_desktoppaths", "Cartelle personali", "Dove finiscono documenti, foto e scaricati")
def cartelle(b):
    ora_, casa = leggi_cartelle(), os.path.expanduser("~")
    b.sezione("", "I file già presenti restano dove sono: cambia solo la cartella che le app usano da adesso in poi.")
    for k, t in CARTELLE:
        d = ora_.get(k, casa)

        def scegli(_, k=k, t=t, d=d):
            n = sh("kdialog", "--title", "Cartella per «%s»" % t, "--getexistingdirectory", d if os.path.isdir(d) else casa, timeout=600)
            if not n or n == d:
                return None
            if n == casa:
                raise Errore("Scegli una cartella dentro la tua, non quella principale.")
            fai("xdg-user-dirs-update", "--set", k, n)
            return "«%s» ora è in %s." % (t, n.replace(casa, "~"))
        b.voce("c" + k, t, d.replace(casa, "~") + ("" if os.path.isdir(d) else " · non esiste più"), "folder-symbolic", [("vai", "Cambia…", scegli)])


# ------------------------------------------------------------------ cronologia
@pagina("kcm_recentFiles", "Cronologia", "File e app usati di recente")
def cronologia(b):
    G = "Plugin-org.kde.ActivityManager.Resources.Scoring"
    F = "kactivitymanagerd-pluginsrc"
    c = Conf(F)
    A = ("org.kde.ActivityManager", "/ActivityManager/Resources/Scoring", "org.kde.ActivityManager.ResourcesScoring")

    def set_(k):
        def f(v):
            scrivi(F, G, k, int(v))
            bus("org.kde.ActivityManager", "/ActivityManager/Features", "org.kde.ActivityManager.Features", "SetValue", "sv",
                ("org.kde.ActivityManager.Resources.Scoring/" + k, __import__("gi.repository", fromlist=["GLib"]).GLib.Variant("s", str(int(v)))))
        return f
    b.sezione("", "Serve a Hover, al menu e a Dolphin per mostrarti prima quello che usi. Resta su questo PC.")
    b.scelta("cosa", "Ricorda i file aperti", "", c.leggi(G, "what-to-remember", "0"), [("0", "Di tutte le app"), ("2", "Mai")], set_("what-to-remember"), ignoto="Solo di alcune app")
    b.scelta("per", "Per quanto tempo", "", c.leggi(G, "keep-history-for", "0"), [("1", "1 mese"), ("3", "3 mesi"), ("6", "6 mesi"), ("12", "1 anno"), ("0", "Sempre")], set_("keep-history-for"),
             ignoto="%s mesi" % c.leggi(G, "keep-history-for", "0"))
    b.sezione("Cancella")

    def dimentica(n, u, testo):
        def f(_):
            bus(*A, "DeleteRecentStats", "sis", ("", n, u), risposta=True)
            if u == "everything":
                try:
                    from gi.repository import GLib
                    os.remove(os.path.join(GLib.get_user_data_dir(), "recently-used.xbel"))
                except OSError:
                    pass
            return testo
        return f
    b.voce("canc", "File recenti", "I file restano: si cancella solo il ricordo", "edit-clear-history-symbolic",
           [("ora", "Dimentica l'ultima ora", dimentica(1, "h", "Ultima ora dimenticata.")), ("tutto", "Cancella tutto", dimentica(0, "everything", "Cronologia cancellata."), {"pericolo": True, "conferma": "Hover e il menu ricominciano da zero: non si recupera."})])


# ------------------------------------------------------------------ portafoglio e segnalazioni
@pagina("kcm_kwallet", "Portafoglio", "Dove sono custodite le password")
def portafoglio(b):
    c = Conf("kwalletrc")
    G = "Wallet"

    def set_(k):
        def f(v):
            scrivi("kwalletrc", G, k, v)
            bus("org.kde.kwalletd6", "/modules/kwalletd6", "org.kde.KWallet", "reconfigure")
        return f
    on = c.si(G, "Enabled", True)
    b.sezione("", "Tiene al sicuro le password del Wi-Fi e delle app, chiuse con la password del tuo accesso.")
    b.interruttore("on", "Portafoglio", "Spento, le app chiedono ogni volta le password", on, set_("Enabled"), conferma="Spegnerlo davvero?" if on else "")
    if on:
        b.interruttore("scr", "Chiudi con il blocco schermo", "", c.si(G, "Close on Screensaver"), set_("Close on Screensaver"))
        idle = c.si(G, "Close When Idle")
        b.scelta("idl", "Chiudi se non serve", "", c.intero(G, "Idle Timeout", 10) if idle else 0, [(0, "Mai"), (10, "Dopo 10 minuti"), (30, "Dopo 30 minuti"), (60, "Dopo 1 ora")],
                 lambda v: (set_("Close When Idle")(int(v) > 0), int(v) and set_("Idle Timeout")(int(v))) and None)
        b.interruttore("chi", "Chiedi quando un'app nuova lo usa", "", c.si(G, "Prompt on Open"), set_("Prompt on Open"))
        import shutil
        if shutil.which("kwalletmanager5") or shutil.which("kwalletmanager"):
            b.voce("apri", "Guarda cosa contiene", "Si apre il gestore di KDE", "dialog-password-symbolic",
                   [("vai", "Apri", lambda _: subprocess.Popen(["setsid", "-f", shutil.which("kwalletmanager5") or shutil.which("kwalletmanager")]) and None)])


@pagina("kcm_feedback", "Dati inviati a KDE", "Statistiche d'uso anonime")
def segnalazioni(b):
    v = Conf("PlasmaUserFeedback").leggi("Global", "FeedbackLevel", "0")
    b.sezione("", "Aiutano gli sviluppatori di KDE. Mocha OS non raccoglie niente per sé.")
    b.scelta("liv", "Invia", "", v, [("0", "Niente"), ("16", "Versione del sistema"), ("32", "Anche come usi il PC, in breve"), ("48", "Anche i dettagli del PC"), ("64", "Tutto, compreso l'uso")],
             lambda x: scrivi("PlasmaUserFeedback", "Global", "FeedbackLevel", int(x)))


# ------------------------------------------------------------------ ricerca file
@pagina("kcm_baloofile", "Ricerca file", "L'indice che trova i file all'istante", ogni=8)
def indice(b):
    c = Conf("baloofilerc")
    on = c.si("Basic Settings", "Indexing-Enabled", True)
    G = "General"

    def accendi(v):
        fai("balooctl6", "enable" if v else "disable", errore="Non riesco a cambiarlo")
        return "La prima volta ci vuole un po': continua a usare il PC." if v else "Ricerca file spenta."

    def dopo(f):
        def g(v):
            f(v)
            sh("balooctl6", "disable")
            sh("balooctl6", "enable")
        return g
    b.sezione("", "Spento, Hover e Dolphin cercano i file più lentamente, ma il disco lavora meno.")
    b.interruttore("on", "Ricerca veloce dei file", "", on, accendi)
    if not on:
        return
    b.interruttore("con", "Cerca anche dentro i file", "Trova le parole nei documenti; usa più disco", not c.si(G, "only basic indexing"), dopo(lambda v: scrivi("baloofilerc", G, "only basic indexing", not v)))
    b.interruttore("nas", "Comprese le cartelle nascoste", "", c.si(G, "index hidden folders"), dopo(lambda v: scrivi("baloofilerc", G, "index hidden folders", bool(v))))
    m = re.search(r"Total files indexed: ([\d,.]+)", sh("balooctl6", "status"))
    if m:
        b.info("File in indice", re.sub(r"[,.]", ".", m.group(1)))
    esc = [x for x in c.leggi(G, "exclude folders[$e]", c.leggi(G, "exclude folders")).split(",") if x]
    b.sezione("Cartelle escluse", "" if esc else "Nessuna.")
    casa = os.path.expanduser("~")

    def salva(l):
        scrivi("baloofilerc", G, "exclude folders", ",".join(l))
        sh("balooctl6", "disable")
        sh("balooctl6", "enable")
    for i, d in enumerate(esc):
        b.voce("e%d" % i, d.replace(casa, "~"), "", "folder-symbolic", [("via", "Togli", lambda _, d=d: salva([x for x in esc if x != d]))])

    def agg(_):
        d = sh("kdialog", "--title", "Cartella da non cercare", "--getexistingdirectory", casa, timeout=600)
        if d and d + "/" not in esc and d not in esc:
            salva(esc + [d])
    b.voce("agg", "Escludi una cartella", "", "list-add-symbolic", [("vai", "Scegli…", agg)])


# ------------------------------------------------------------------ informazioni
@pagina("kcm_about-distro", "Informazioni", "Dettagli tecnici del PC")
def informazioni(b):
    from tools.settings import about
    a = about()

    def dmi(n):
        try:
            v = open("/sys/class/dmi/id/" + n).read().strip()
            return "" if re.search(r"O\.E\.M|To be filled|Default string|System Product", v, re.I) else v
        except OSError:
            return ""
    righe = [("Sistema", [("Mocha OS", a["name"].replace("Mocha OS ", "")), ("Base", a["base"].replace("Basato su ", "")), ("KDE Plasma", a["plasma"]),
                          ("Qt", __import__("PySide6.QtCore", fromlist=["qVersion"]).qVersion()), ("Kernel", os.uname().release), ("Grafica", "Wayland" if os.environ.get("WAYLAND_DISPLAY") else "X11")]),
             ("Questo PC", [("Modello", ("%s %s" % (dmi("sys_vendor"), dmi("product_name"))).strip()), ("Processore", a["cpu"]), ("Scheda video", a["gpu"]), ("Memoria", a["ram"]),
                            ("Disco", a["disk"]), ("BIOS", ("%s %s" % (dmi("bios_vendor"), dmi("bios_version"))).strip()), ("Acceso da", a["uptime"])])]
    for t, el in righe:
        b.sezione(t)
        for k, v in el:
            if v:
                b.info(k, v)

    def copia(_):
        t = "\n".join("%s: %s" % x for _, el in righe for x in el if x[1])
        return ("copia", t, "Copiate: ora puoi incollarle.")
    b.sezione("Nome del PC")

    def nome(v):
        v = v.strip()
        if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", v):
            raise Errore("Solo lettere, numeri e trattini, senza spazi.")
        bus("org.freedesktop.hostname1", "/org/freedesktop/hostname1", "org.freedesktop.hostname1", "SetStaticHostname", "sb", (v, True), sistema=True, attesa=120000, risposta=True)
        return "Ora si chiama «%s»." % v
    b.testo("nome", "Nome in rete", "Come lo vedono gli altri dispositivi", os.uname().nodename, nome, bottone="Rinomina")
    b.voce("copia", "Copia le informazioni", "Utile per chiedere aiuto", "edit-copy-symbolic", [("vai", "Copia", copia)])


# ------------------------------------------------------------------ utente
@pagina("kcm_users", "Utente", "Il tuo nome e la tua foto")
def utente(b):
    p = "/org/freedesktop/Accounts/User%d" % os.getuid()
    U = ("org.freedesktop.Accounts", p, "org.freedesktop.Accounts.User")
    d = proprieta(*U, sistema=True)

    def chiama(metodo, v):
        bus(*U, metodo, "s", (v,), sistema=True, attesa=120000, risposta=True)

    def foto(_):
        f = sh("kdialog", "--title", "La tua foto", "--getopenfilename", os.path.expanduser("~/Immagini"), "Immagini (*.png *.jpg *.jpeg *.webp)", timeout=600)
        if not f:
            return None
        from PySide6.QtCore import QRect, Qt
        from PySide6.QtGui import QImage
        i = QImage(f)
        if i.isNull():
            raise Errore("Non riesco ad aprire questa immagine. Prova con un'altra.")
        l = min(i.width(), i.height())
        i = i.copy(QRect((i.width() - l) // 2, (i.height() - l) // 2, l, l)).scaled(512, 512, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        dest = os.path.expanduser("~/.face.icon")
        if os.path.islink(dest):
            os.unlink(dest)
        i.save(dest, "PNG")
        chiama("SetIconFile", dest)
        return "Foto cambiata."
    b.sezione()
    b.testo("nome", "Nome", "Quello che vedi all'accesso", d.get("RealName", ""), lambda v: chiama("SetRealName", v.strip()))
    b.voce("foto", "Foto", "", "avatar-default-symbolic", [("vai", "Scegli…", foto)])
    b.info("Nome utente", d.get("UserName", os.environ.get("USER", "")), "Non si cambia: è legato alla tua cartella")
    b.info("Tipo", "Amministratore" if d.get("AccountType") == 1 else "Normale")
    b.sezione("Password e altri utenti", "Qui un errore può lasciarti fuori dal PC: per questo si usa la pagina di KDE, che controlla ogni passaggio.")
    b.voce("altri", "Cambia password, aggiungi o togli utenti", "", "system-users-symbolic", [("vai", "Apri…", lambda _: ("kde", "kcm_users"))])


# ------------------------------------------------------------------ accessibilità
@pagina("kcm_access", "Accessibilità", "Vista, udito e movimento")
def accessibilita(b):
    k, w = Conf("kaccessrc"), Conf("kwinrc")
    eff = "org.kde.kwin.Effects"
    caricati = proprieta("org.kde.KWin", "/Effects", eff).get("loadedEffects", [])

    def effetto(nome, spegni=()):
        def f(v):
            for n, on in [(nome, bool(v))] + [(x, False) for x in spegni if v]:
                scrivi("kwinrc", "Plugins", n + "Enabled", on)
                bus("org.kde.KWin", "/Effects", eff, "loadEffect" if on else "unloadEffect", "s", (n,))
        return f

    def acceso(n, p=False):
        return n in caricati if caricati else w.si("Plugins", n + "Enabled", p)

    def kaccess(g, *chiavi):
        def f(v):
            for c in chiavi:
                scrivi("kaccessrc", g, c, v)
            subprocess.Popen(["kaccess"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)     # rilegge le preferenze
        return f
    b.sezione("Vista")
    lettore = (bus("org.kde.kded6", "/modules/screenreader", "org.kde.screenreader", "enabled") or (False,))[0]
    b.interruttore("let", "Lettore dello schermo", "Orca legge ad alta voce ciò che c'è sullo schermo", lettore, lambda v: bus("org.kde.kded6", "/modules/screenreader", "org.kde.screenreader", "setEnabled", "b", (bool(v),), risposta=True) and None)
    b.interruttore("zoo", "Tasti per ingrandire", "Windows + più e Windows + meno: tutto lo schermo", acceso("zoom", True), effetto("zoom", ("magnifier",)))
    b.interruttore("len", "Ingrandisci solo intorno al puntatore", "Una lente, con gli stessi tasti", acceso("magnifier"), effetto("magnifier", ("zoom",)))
    b.interruttore("inv", "Tasti per invertire i colori", "Windows + Ctrl + I, e di nuovo per tornare normale", acceso("invert"), effetto("invert"))
    dal = acceso("colorblindnesscorrection")
    b.interruttore("dal", "Correzione dei colori", "Per chi distingue male alcuni colori", dal, effetto("colorblindnesscorrection"))
    if dal:
        def modo(v):
            scrivi("kwinrc", "Effect-colorblindnesscorrection", "Mode", int(v))
            bus("org.kde.KWin", "/Effects", eff, "reconfigureEffect", "s", ("colorblindnesscorrection",))
        b.scelta("mod", "Quali colori", "", w.leggi("Effect-colorblindnesscorrection", "Mode", "0"), [("0", "Rosso (protanopia)"), ("1", "Verde (deuteranopia)"), ("2", "Blu (tritanopia)"), ("3", "Scala di grigi")], modo)
    b.interruttore("scu", "Scuoti per trovare il puntatore", "", acceso("shakecursor", True), effetto("shakecursor"))
    b.sezione("Udito")
    b.interruttore("lam", "Lampeggia invece di suonare", "Gli avvisi sonori diventano un lampo sullo schermo", k.si("Bell", "VisibleBell"), kaccess("Bell", "VisibleBell"))
    b.sezione("Movimento")
    b.interruttore("per", "Tasti permanenti", "Premi Ctrl, Alt, Maiusc e Windows uno alla volta, senza tenerli", k.si("Keyboard", "StickyKeys"), kaccess("Keyboard", "StickyKeys"))
    b.interruttore("len2", "Tasti lenti", "Un tasto vale solo se lo tieni premuto un momento", k.si("Keyboard", "SlowKeys"), kaccess("Keyboard", "SlowKeys"))
    b.interruttore("rim", "Tasti che non si ripetono", "Ignora i doppi colpi involontari", k.si("Keyboard", "BounceKeys"), kaccess("Keyboard", "BounceKeys"))
    b.interruttore("mou", "Muovi il puntatore con la tastiera", "Con il tastierino numerico", k.si("Mouse", "MouseKeys"), kaccess("Mouse", "MouseKeys"))
