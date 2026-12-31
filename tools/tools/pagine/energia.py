"""Risparmio energetico, blocco schermo, avvio e arresto."""
import glob

from .base import Conf, bus, kwin, minuti, pagina, proprieta, scrivi, sh
import os
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

P = "powerdevilrc"


def ha_batteria():
    for f in glob.glob("/sys/class/power_supply/*/type"):
        try:
            if open(f).read().strip() == "Battery" and "scope" not in f:
                import os
                s = os.path.join(os.path.dirname(f), "scope")
                if not (os.path.exists(s) and open(s).read().strip() == "Device"):
                    return True
        except OSError:
            pass
    return False


def tempi(*sec):
    return [(s, minuti(s)) for s in sec]


@pagina("kcm_powerdevilprofilesconfig", trad("Risparmio energetico"), trad("Schermo, sospensione e pulsante di accensione"))
def energia(b):
    c = Conf(P)
    batt = ha_batteria()
    coperchio = bool(proprieta("org.freedesktop.UPower", "/org/freedesktop/UPower", "org.freedesktop.UPower", sistema=True).get("LidIsPresent"))
    iberna = (bus("org.freedesktop.login1", "/org/freedesktop/login1", "org.freedesktop.login1.Manager", "CanHibernate", sistema=True) or ("no",))[0] == "yes"

    def set_(stato, gruppo, *coppie):
        for k, v in coppie:
            scrivi(P, (stato, gruppo), k, v)
        bus("org.kde.Solid.PowerManagement", "/org/kde/Solid/PowerManagement", "org.kde.Solid.PowerManagement", "refreshStatus")
        bus("org.kde.Solid.PowerManagement", "/org/kde/Solid/PowerManagement", "org.kde.Solid.PowerManagement", "reparseConfiguration")
    azioni = [("0", trad("Niente")), ("1", trad("Sospende"))] + ([("2", trad("Iberna"))] if iberna else []) + [("8", trad("Spegne")), ("16", trad("Chiede cosa fare")), ("32", trad("Blocca")), ("64", trad("Spegne lo schermo"))]
    for stato, titolo, d_att, d_off, d_sosp in [("AC", trad("Con la corrente") if batt else "", 300, 600, 900)] + ([("Battery", trad("A batteria"), 120, 300, 600), ("LowBattery", trad("Con poca batteria"), 60, 120, 300)] if batt else []):
        D, S = (stato, "Display"), (stato, "SuspendAndShutdown")
        b.sezione(titolo)
        att = c.intero(D, "DimDisplayIdleTimeoutSec", d_att) if c.si(D, "DimDisplayWhenIdle", True) else 0
        b.scelta(stato + "att", trad("Attenua lo schermo"), trad("Se non tocchi niente"), att, [(0, trad("Mai"))] + tempi(30, 60, 120, 300, 600, 900),
                 lambda v, s=stato: set_(s, "Display", ("DimDisplayWhenIdle", int(v) > 0), *([("DimDisplayIdleTimeoutSec", int(v))] if int(v) else [])), ignoto=minuti(att))
        off = c.intero(D, "TurnOffDisplayIdleTimeoutSec", d_off) if c.si(D, "TurnOffDisplayWhenIdle", True) else 0
        b.scelta(stato + "off", trad("Spegni lo schermo"), "", off, [(0, trad("Mai"))] + tempi(60, 120, 300, 600, 900, 1800, 3600),
                 lambda v, s=stato: set_(s, "Display", ("TurnOffDisplayWhenIdle", int(v) > 0), *([("TurnOffDisplayIdleTimeoutSec", int(v))] if int(v) else [])), ignoto=minuti(off))
        sosp = c.intero(S, "AutoSuspendIdleTimeoutSec", d_sosp) if c.intero(S, "AutoSuspendAction", 1) else 0
        b.scelta(stato + "sos", trad("Sospendi il PC"), "", sosp, [(0, trad("Mai"))] + tempi(300, 600, 900, 1800, 3600, 7200),
                 lambda v, s=stato: set_(s, "SuspendAndShutdown", ("AutoSuspendAction", 1 if int(v) else 0), *([("AutoSuspendIdleTimeoutSec", int(v))] if int(v) else [])), ignoto=minuti(sosp))
        b.scelta(stato + "pul", trad("Pulsante di accensione"), "", c.leggi(S, "PowerButtonAction", "16"), azioni, lambda v, s=stato: set_(s, "SuspendAndShutdown", ("PowerButtonAction", int(v))))
        if coperchio:
            b.scelta(stato + "cop", trad("Chiudendo il coperchio"), "", c.leggi(S, "LidAction", "1"), azioni, lambda v, s=stato: set_(s, "SuspendAndShutdown", ("LidAction", int(v))))
        b.scelta(stato + "pro", trad("Prestazioni"), "", c.leggi((stato, "Performance"), "PowerProfile"),
                 [("", trad("Come le lasci")), ("power-saver", trad("Risparmio")), ("balanced", trad("Bilanciate")), ("performance", trad("Massime"))], lambda v, s=stato: set_(s, "Performance", ("PowerProfile", v or None)))
    if batt:
        B = "BatteryManagement"

        def bat(k):
            def f(v):
                scrivi(P, B, k, int(v))
                bus("org.kde.Solid.PowerManagement", "/org/kde/Solid/PowerManagement", "org.kde.Solid.PowerManagement", "reparseConfiguration")
            return f
        b.sezione(trad("Batteria"))
        b.cursore("bas", trad("Avvisa sotto il"), "", c.intero(B, "BatteryLowLevel", 20), 10, 50, 5, bat("BatteryLowLevel"), unita="%")
        b.cursore("cri", trad("Quasi scarica sotto il"), "", c.intero(B, "BatteryCriticalLevel", 5), 2, 15, 1, bat("BatteryCriticalLevel"), unita="%")
        b.scelta("azi", trad("Quando è quasi scarica"), "", c.leggi(B, "BatteryCriticalAction", "1"), [a for a in azioni if a[0] in ("0", "1", "2", "8")], bat("BatteryCriticalAction"))


@pagina("kcm_screenlocker", trad("Blocco schermo"), trad("Quando si blocca e quando chiede la password"))
def blocco(b):
    c = Conf("kscreenlockerrc")
    D = "Daemon"

    def set_(*coppie):
        for k, v in coppie:
            scrivi("kscreenlockerrc", D, k, v)
        bus("org.freedesktop.ScreenSaver", "/ScreenSaver", "org.kde.screensaver", "configure")
    b.sezione()
    t = c.intero(D, "Timeout", 5) if c.si(D, "Autolock", True) else 0
    b.scelta("dopo", trad("Blocca da solo"), trad("Se non tocchi niente"), t, [(0, trad("Mai"))] + [(m, minuti(m * 60)) for m in (1, 2, 5, 10, 15, 30, 60)],
             lambda v: set_(("Autolock", int(v) > 0), *([("Timeout", int(v))] if int(v) else [])), ignoto=minuti(t * 60))
    b.interruttore("ris", trad("Blocca al risveglio"), trad("Dopo la sospensione serve la password"), c.si(D, "LockOnResume", True), lambda v: set_(("LockOnResume", bool(v))))
    pw = c.si(D, "RequirePassword", True)
    b.interruttore("pw", trad("Chiedi la password"), trad("Spento, chiunque può sbloccare questo PC"), pw, lambda v: set_(("RequirePassword", bool(v))), conferma=trad("Senza password: sicuro?") if pw else "")
    if pw:
        g = c.intero(D, "LockGrace", 5)
        b.scelta("gra", trad("Senza password se torni entro"), trad("Appena bloccato, basta muovere il mouse"), g, [(0, trad("Mai"))] + tempi(5, 10, 30, 60, 300), lambda v: set_(("LockGrace", int(v))), ignoto=minuti(g))
    b.sezione(trad("Aspetto"))
    b.voce("asp", trad("Sfondo e orologio"), trad("Si cambiano in Mocha Studio"), "preferences-desktop-wallpaper-symbolic", [("vai", trad("Apri Studio"), lambda _: ("mocha", "studio"))])


@pagina("kcm_smserver", trad("Avvio e arresto"), trad("Cosa riaprire e quando chiedere conferma"))
def sessione(b):
    c = Conf("ksmserverrc")
    G = "General"
    s = lambda k: lambda v: scrivi("ksmserverrc", G, k, v)  # noqa: E731
    b.sezione(trad("All'accesso"))
    b.scelta("riap", trad("Riapri"), "", c.leggi(G, "loginMode", "restorePreviousLogout"),
             [("restorePreviousLogout", trad("Le app che avevi aperte")), ("emptySession", trad("Niente"))], s("loginMode"), ignoto=trad("Le app di una sessione salvata"))
    b.testo("esc", trad("Tranne queste app"), trad("Nomi separati da una virgola"), c.leggi(G, "excludeApps"), s("excludeApps"), esempio="firefox, steam")
    b.sezione(trad("Allo spegnimento"))
    b.interruttore("conf", trad("Chiedi conferma"), trad("Con 30 secondi per ripensarci"), c.si(G, "confirmLogout", True), s("confirmLogout"))
    b.sezione()
    b.voce("avvii", trad("App che partono da sole"), "", "system-run-symbolic", [("vai", trad("Apri"), lambda _: ("pagina", "kcm_autostart"))])
