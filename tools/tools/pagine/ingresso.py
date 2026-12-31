"""Mouse, touchpad, tastiera e scorciatoie. Mouse e touchpad si regolano parlando con KWin, che salva da solo."""
import re

from .base import Conf, Errore, bus, kwin, metti, pagina, proprieta, scrivi, segnale
import os
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../../mochaglass-lingue"))
from lingua import LINGUA, trad  # noqa: E402

KWIN, DISP = "org.kde.KWin", "org.kde.KWin.InputDevice"


def dispositivi():
    r = bus(KWIN, "/org/kde/KWin/InputDevice", "org.freedesktop.DBus.Properties", "Get", "ss", (KWIN + ".InputDeviceManager", "devicesSysNames"))
    out = []
    for n in (r[0] if r else []):
        p = "/org/kde/KWin/InputDevice/" + n
        d = proprieta(KWIN, p, DISP)
        if d:
            out.append((p, d))
    return out


def e_mouse(d):
    """Un mouse vero: non un touchpad, non i tasti multimediali di una tastiera e non i dispositivi finti."""
    return d.get("pointer") and not d.get("touchpad") and not d.get("keyboard") and not d.get("isVirtual") \
        and d.get("supportsPointerAcceleration", True) and "virtual device" not in d.get("name", "")


def _regola(b, elenco, touchpad):
    for i, (p, d) in enumerate(elenco):
        def set_(nome, firma, p=p):
            return lambda v: metti(KWIN, p, DISP, nome, firma, v)
        k = p.rsplit("/", 1)[-1] + "-"
        b.sezione(d.get("name") or trad("Dispositivo %d") % (i + 1))
        b.interruttore(k + "on", trad("Acceso"), "" if len(elenco) > 1 or touchpad else trad("Se lo spegni e non ne hai un altro, resta solo la tastiera"),
                       d.get("enabled"), set_("enabled", "b"),
                       conferma=trad("Resterà solo la tastiera: premi di nuovo per spegnerlo") if d.get("enabled") and len(elenco) == 1 and not touchpad else "")
        if d.get("supportsPointerAcceleration"):
            b.cursore(k + "vel", trad("Velocità del puntatore"), "", round((d.get("pointerAcceleration", 0) + 1) * 50), 0, 100, 5,
                      lambda v, p=p: metti(KWIN, p, DISP, "pointerAcceleration", "d", v / 50 - 1), unita="%")
        if d.get("supportsPointerAccelerationProfileAdaptive") and d.get("supportsPointerAccelerationProfileFlat"):
            b.interruttore(k + "acc", trad("Accelerazione"), trad("Più muovi in fretta, più strada fa il puntatore. Nei giochi spesso si spegne"),
                           d.get("pointerAccelerationProfileAdaptive"),
                           lambda v, p=p: metti(KWIN, p, DISP, "pointerAccelerationProfileAdaptive" if v else "pointerAccelerationProfileFlat", "b", True))
        b.cursore(k + "rot", trad("Velocità dello scorrimento"), "", round(d.get("scrollFactor", 1) * 100), 25, 300, 25,
                  lambda v, p=p: metti(KWIN, p, DISP, "scrollFactor", "d", v / 100), unita="%")
        if d.get("supportsNaturalScroll"):
            b.interruttore(k + "nat", trad("Scorrimento naturale"), trad("La pagina segue le dita, come sul telefono"), d.get("naturalScroll"), set_("naturalScroll", "b"))
        if d.get("supportsLeftHanded"):
            b.interruttore(k + "sin", trad("Per mancini"), trad("Scambia il pulsante sinistro con il destro"), d.get("leftHanded"), set_("leftHanded", "b"))
        if d.get("supportsMiddleEmulation"):
            b.interruttore(k + "med", trad("Clic centrale con due pulsanti"), trad("Premi sinistro e destro insieme"), d.get("middleEmulation"), set_("middleEmulation", "b"))
        if touchpad:
            if d.get("tapFingerCount", 0) > 0:
                b.interruttore(k + "toc", trad("Tocca per fare clic"), "", d.get("tapToClick"), set_("tapToClick", "b"))
                b.interruttore(k + "tra", trad("Tocca e trascina"), trad("Tocca due volte e trascina senza premere"), d.get("tapAndDrag"), set_("tapAndDrag", "b"))
            if d.get("supportsDisableWhileTyping"):
                b.interruttore(k + "scr", trad("Fermo mentre scrivi"), trad("Evita tocchi involontari del palmo"), d.get("disableWhileTyping"), set_("disableWhileTyping", "b"))
            if d.get("supportsDisableEventsOnExternalMouse"):
                b.interruttore(k + "est", trad("Spento con un mouse collegato"), "", d.get("disableEventsOnExternalMouse"), set_("disableEventsOnExternalMouse", "b"))
            if d.get("supportsClickMethodAreas") and d.get("supportsClickMethodClickfinger"):
                b.scelta(k + "met", trad("Clic destro"), "", "dita" if d.get("clickMethodClickfinger") else "zone",
                         [("dita", trad("Con due dita")), ("zone", trad("Nell'angolo in basso a destra"))],
                         lambda v, p=p: metti(KWIN, p, DISP, "clickMethodClickfinger" if v == "dita" else "clickMethodAreas", "b", True))
            if d.get("supportsScrollTwoFinger") and d.get("supportsScrollEdge"):
                b.scelta(k + "sco", trad("Scorrimento"), "", "bordo" if d.get("scrollEdge") else "dita",
                         [("dita", trad("Con due dita")), ("bordo", trad("Lungo il bordo"))],
                         lambda v, p=p: metti(KWIN, p, DISP, "scrollEdge" if v == "bordo" else "scrollTwoFinger", "b", True))


@pagina("kcm_mouse", trad("Mouse"), trad("Velocità, scorrimento e pulsanti"))
def mouse(b):
    m = [x for x in dispositivi() if e_mouse(x[1])]
    m = [x for x in m if "keyboard" not in x[1].get("name", "").lower()] or m       # certe tastiere si presentano anche come mouse
    if not m:
        b.sezione("", trad("Non vedo nessun mouse. Collegane uno: comparirà qui da solo."))
    _regola(b, m, False)


@pagina("kcm_touchpad", trad("Touchpad"), trad("Tocco, gesti e scorrimento"))
def touchpad(b):
    t = [x for x in dispositivi() if x[1].get("touchpad")]
    if not t:
        b.sezione("", trad("Questo PC non ha un touchpad."))
    _regola(b, t, True)


# ------------------------------------------------------------------ tastiera
def disposizioni(testo=None):
    """[(codice, nome)] da evdev.lst, in ordine alfabetico; le varianti come «it(nodeadkeys)»."""
    if testo is None:
        try:
            with open("/usr/share/X11/xkb/rules/evdev.lst", encoding="utf-8") as fh:
                testo = fh.read()
        except OSError:
            return []
    parte, out = "", []
    for r in testo.splitlines():
        if r.startswith("!"):
            parte = r[1:].strip()
        elif r.strip() and parte == "layout":
            c, n = r.split(None, 1)
            out.append((c, n.strip()))
        elif r.strip() and parte == "variant":
            v, resto = r.split(None, 1)
            m = re.match(r"([\w-]+):\s*(.+)", resto)
            if m:
                out.append(("%s(%s)" % (m.group(1), v), m.group(2)))
    try:                                    # nomi in italiano, dal catalogo di xkeyboard-config
        import gettext
        t = gettext.translation("xkeyboard-config", languages=[LINGUA])
        out = [(c, t.gettext(n)) for c, n in out]
    except (OSError, ImportError):
        pass
    return sorted(out, key=lambda x: x[1].lower())


def _scrivi_disposizioni(lista):
    scrivi("kxkbrc", "Layout", "Use", True)
    scrivi("kxkbrc", "Layout", "LayoutList", ",".join(re.sub(r"\(.*", "", c) for c in lista))
    scrivi("kxkbrc", "Layout", "VariantList", ",".join((re.search(r"\((.*)\)", c) or [None, ""])[1] for c in lista))
    scrivi("kxkbrc", "Layout", "DisplayNames", ",".join("" for _ in lista))
    segnale("/Layouts", "org.kde.keyboard", "reloadConfig")


def di_sistema():
    p = proprieta("org.freedesktop.locale1", "/org/freedesktop/locale1", "org.freedesktop.locale1", sistema=True)
    l, v = (p.get("X11Layout") or "us").split(","), (p.get("X11Variant") or "").split(",")
    return [c + ("(%s)" % v[i] if i < len(v) and v[i] else "") for i, c in enumerate(l)]


CAPS = {"caps:escape": trad("Esc"), "ctrl:nocaps": trad("Ctrl"), "caps:super": "Windows", "caps:none": trad("Niente"), "caps:backspace": trad("Cancella")}


@pagina("kcm_keyboard", trad("Tastiera"), trad("Lingua dei tasti e ripetizione"))
def tastiera(b):
    x, k = Conf("kxkbrc"), Conf("kcminputrc")
    nomi = dict(disposizioni())
    if x.si("Layout", "Use") and x.leggi("Layout", "LayoutList"):
        l, v = x.leggi("Layout", "LayoutList").split(","), x.leggi("Layout", "VariantList").split(",")
        ora = [c + ("(%s)" % v[i] if i < len(v) and v[i] else "") for i, c in enumerate(l)]
    else:
        ora = di_sistema()
    b.sezione(trad("Lingua dei tasti"), trad("Con più lingue, si passa dall'una all'altra con Windows + Alt + K.") if len(ora) > 1 else "")
    for i, c in enumerate(ora):
        az = []
        if i:
            az.append(("su", trad("Metti prima"), lambda _, i=i: _scrivi_disposizioni([ora[i]] + ora[:i] + ora[i + 1:])))
        if len(ora) > 1:
            az.append(("via", trad("Togli"), lambda _, i=i: _scrivi_disposizioni(ora[:i] + ora[i + 1:])))
        b.voce("lay%d" % i, nomi.get(c, c), trad("In uso all'accesso") if i == 0 else "", "input-keyboard-symbolic", az)
    if len(ora) < 4:
        b.scelta("agg", trad("Aggiungi una lingua"), "", "", [("", trad("Scegli…"))] + [(c, n) for c, n in nomi.items() if c not in ora],
                 lambda v: v and _scrivi_disposizioni(ora + [v]))
    b.sezione(trad("Tasti tenuti premuti"))
    b.scelta("rip", trad("Tenendo premuto un tasto"), "", k.leggi("Keyboard", "KeyRepeat", "repeat"),
             [("repeat", trad("Si ripete")), ("accent", trad("Mostra le lettere accentate")), ("nothing", trad("Non succede niente"))],
             lambda v: scrivi("kcminputrc", "Keyboard", "KeyRepeat", v))
    b.cursore("att", trad("Attesa prima di ripetere"), "", k.intero("Keyboard", "RepeatDelay", 600), 150, 1000, 50,
              lambda v: scrivi("kcminputrc", "Keyboard", "RepeatDelay", int(v)), unita=" ms")
    b.cursore("vel", trad("Velocità della ripetizione"), "", k.intero("Keyboard", "RepeatRate", 25), 5, 80, 5,
              lambda v: scrivi("kcminputrc", "Keyboard", "RepeatRate", int(v)), unita=trad(" al secondo"))
    b.sezione(trad("Tasti speciali"))
    b.scelta("num", trad("Tastierino numerico all'accesso"), "", k.leggi("Keyboard", "NumLock", "2"),
             [("0", trad("Acceso")), ("1", trad("Spento")), ("2", trad("Com'era"))], lambda v: scrivi("kcminputrc", "Keyboard", "NumLock", int(v)))
    opz = [o for o in x.leggi("Layout", "Options").split(",") if o]
    caps = next((o for o in opz if o in CAPS), "")

    def cambia_caps(v):
        scrivi("kxkbrc", "Layout", "Options", ",".join([o for o in opz if o not in CAPS] + ([v] if v else [])))
        scrivi("kxkbrc", "Layout", "ResetOldOptions", True)
        segnale("/Layouts", "org.kde.keyboard", "reloadConfig")
    b.scelta("caps", trad("Il tasto Bloc Maiusc fa da"), "", caps, [("", trad("Bloc Maiusc"))] + list(CAPS.items()), cambia_caps)


@pagina("kcm_virtualkeyboard", trad("Tastiera sullo schermo"), trad("Per scrivere col tocco e per le lettere accentate"), completa=False)
def virtuale(b):
    import glob
    import os
    w = Conf("kwinrc")
    b.sezione("", trad("Compare quando tocchi un campo di testo su uno schermo touch. Con la Tastiera di Plasma, tenendo premuta una lettera scegli anche l'accento: È, À, É."))
    op = [("", trad("Nessuna"))]
    for f in sorted(glob.glob("/usr/share/applications/*.desktop")):
        try:
            t = open(f, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        if re.search(r"^X-KDE-Wayland-VirtualKeyboard=true", t, re.M):
            n = re.search(r"^Name\[it\]=(.+)$", t, re.M) or re.search(r"^Name=(.+)$", t, re.M)
            op.append((f, n.group(1) if n else os.path.basename(f)))

    def metti_(v):
        scrivi("kwinrc", "Wayland", "InputMethod", v)
        scrivi("kwinrc", "Wayland", "VirtualKeyboardEnabled", bool(v))
        kwin()
    b.scelta("tas", trad("Tastiera"), "" if len(op) > 1 else trad("Non ce n'è nessuna installata: nello Store cerca «Plasma Keyboard» o «Maliit»"),
             w.leggi("Wayland", "InputMethod"), op, metti_)


# ------------------------------------------------------------------ scorciatoie
QT_META, QT_CTRL, QT_ALT, QT_SHIFT = 0x10000000, 0x04000000, 0x08000000, 0x02000000
KGA = "org.kde.kglobalaccel"


def tasto_leggibile(codici):
    from PySide6.QtGui import QKeySequence
    codici = [c for c in codici if c]
    if not codici:
        return ""
    t = QKeySequence(*codici[:4]).toString(QKeySequence.NativeText)
    return t.replace("Meta", "Windows").replace("Return", trad("Invio")).replace("Shift", trad("Maiusc")).replace("Ctrl", trad("Ctrl")).replace("+", " + ").replace(" +  + ", " + +")


def elenco_scorciatoie():
    """[(id componente, nome, [(id azione, nome, [codici attivi], [codici predefiniti])])]"""
    out = {}
    for p in (bus(KGA, "/kglobalaccel", "org.kde.KGlobalAccel", "allComponents") or [[]])[0]:
        for i in (bus(KGA, p, "org.kde.kglobalaccel.Component", "allShortcutInfos") or [[]])[0]:
            az, nome, comp, nomec = i[0], i[1], i[2], i[3]
            out.setdefault((comp, nomec), []).append((az, nome, [x for x in i[6] if x], [x for x in i[7] if x]))
    return sorted(((c, n, sorted(a, key=lambda x: x[1].lower())) for (c, n), a in out.items()), key=lambda x: x[1].lower())


def scorciatoia_da(evento):
    """{"key": …, "mod": …} da QML -> codice di Qt; Errore se da sola non può andare."""
    k, m = int(evento["key"]), int(evento["mod"])
    if k in (0x01000020, 0x01000021, 0x01000022, 0x01000023, 0x01001103, 0):
        raise Errore(trad("Serve anche un tasto normale, per esempio Windows + J."))
    m &= QT_META | QT_CTRL | QT_ALT | QT_SHIFT
    if m & QT_SHIFT and 0x21 <= k <= 0x60 and not (0x30 <= k <= 0x39 or 0x41 <= k <= 0x5A):
        m &= ~QT_SHIFT                          # «!» comprende già il Maiusc
    funzione = 0x01000030 <= k <= 0x01000052 or k >= 0x01000060
    if not (m & (QT_META | QT_CTRL | QT_ALT)) and not funzione:
        raise Errore(trad("Un tasto da solo non basta: aggiungi Windows, Ctrl o Alt."))
    return k | m


def imposta_scorciatoia(comp, nomec, az, nome, codici):
    for c in codici:
        for chi in (bus(KGA, "/kglobalaccel", "org.kde.KGlobalAccel", "globalShortcutsByKey", "(ai)(i)", (([c, 0, 0, 0],), (0,))) or [[]])[0]:
            if (chi[2], chi[0]) != (comp, az):
                raise Errore(trad("%s è già usata da «%s» (%s). Scegline un'altra, o libera prima quella.") % (tasto_leggibile([c]), chi[1], chi[3]))
    bus(KGA, "/kglobalaccel", "org.kde.KGlobalAccel", "setForeignShortcutKeys", "asa(ai)",
        ([comp, az, nomec, nome], [([c, 0, 0, 0],) for c in codici]), risposta=True)


@pagina("kcm_keys", trad("Scorciatoie"), trad("Tutte le combinazioni di tasti"), cerca=trad("Cerca un'azione o un tasto"))
def scorciatoie(b):
    q = b.cerca.lower()
    trovate = 0
    for comp, nomec, azioni in elenco_scorciatoie():
        giuste = [a for a in azioni if (a[2] if not q else (q in a[1].lower() or q in nomec.lower() or q in " ".join(tasto_leggibile([c]) for c in a[2]).lower()))]
        if not giuste or trovate > 120:
            continue
        b.sezione(nomec)
        for az, nome, ora, pred in giuste[:40]:
            trovate += 1

            def cambia(v, comp=comp, nomec=nomec, az=az, nome=nome, ora=ora):
                imposta_scorciatoia(comp, nomec, az, nome, [scorciatoia_da(v)] + ora[1:])
                return trad("«%s» ora è %s.") % (nome, tasto_leggibile([scorciatoia_da(v)]))
            r = b._riga("tasti", comp + "|" + az, nome, "", cambia, valore=trad(" oppure ").join(tasto_leggibile([c]) for c in ora) or trad("Nessuna"), azioni=[])
            for n, t, codici, mostra in (("pred", trad("Predefinita"), pred, sorted(ora) != sorted(pred)), ("via", trad("Togli"), [], bool(ora))):
                if mostra:
                    ident = comp + "|" + az + "/" + n
                    b.az[ident] = lambda _, comp=comp, nomec=nomec, az=az, nome=nome, codici=codici: imposta_scorciatoia(comp, nomec, az, nome, codici)
                    r["azioni"].append({"id": ident, "testo": t})
    if not trovate:
        b.sezione("", trad("Nessuna scorciatoia trovata.") if q else trad("Il servizio delle scorciatoie non risponde. Riprova fra poco."))
    elif not q:
        b.sezioni[0]["nota"] = trad("Qui ci sono quelle in uso. Per darne una a un'azione che non ce l'ha, cercala per nome.")
