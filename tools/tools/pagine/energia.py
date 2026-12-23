"""Risparmio energetico, blocco schermo, avvio e arresto."""
import glob

from .base import Conf, bus, kwin, minuti, pagina, proprieta, scrivi, sh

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


@pagina("kcm_powerdevilprofilesconfig", "Risparmio energetico", "Schermo, sospensione e pulsante di accensione")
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
    azioni = [("0", "Niente"), ("1", "Sospende")] + ([("2", "Iberna")] if iberna else []) + [("8", "Spegne"), ("16", "Chiede cosa fare"), ("32", "Blocca"), ("64", "Spegne lo schermo")]
    for stato, titolo, d_att, d_off, d_sosp in [("AC", "Con la corrente" if batt else "", 300, 600, 900)] + ([("Battery", "A batteria", 120, 300, 600), ("LowBattery", "Con poca batteria", 60, 120, 300)] if batt else []):
        D, S = (stato, "Display"), (stato, "SuspendAndShutdown")
        b.sezione(titolo)
        att = c.intero(D, "DimDisplayIdleTimeoutSec", d_att) if c.si(D, "DimDisplayWhenIdle", True) else 0
        b.scelta(stato + "att", "Attenua lo schermo", "Se non tocchi niente", att, [(0, "Mai")] + tempi(30, 60, 120, 300, 600, 900),
                 lambda v, s=stato: set_(s, "Display", ("DimDisplayWhenIdle", int(v) > 0), *([("DimDisplayIdleTimeoutSec", int(v))] if int(v) else [])), ignoto=minuti(att))
        off = c.intero(D, "TurnOffDisplayIdleTimeoutSec", d_off) if c.si(D, "TurnOffDisplayWhenIdle", True) else 0
        b.scelta(stato + "off", "Spegni lo schermo", "", off, [(0, "Mai")] + tempi(60, 120, 300, 600, 900, 1800, 3600),
                 lambda v, s=stato: set_(s, "Display", ("TurnOffDisplayWhenIdle", int(v) > 0), *([("TurnOffDisplayIdleTimeoutSec", int(v))] if int(v) else [])), ignoto=minuti(off))
        sosp = c.intero(S, "AutoSuspendIdleTimeoutSec", d_sosp) if c.intero(S, "AutoSuspendAction", 1) else 0
        b.scelta(stato + "sos", "Sospendi il PC", "", sosp, [(0, "Mai")] + tempi(300, 600, 900, 1800, 3600, 7200),
                 lambda v, s=stato: set_(s, "SuspendAndShutdown", ("AutoSuspendAction", 1 if int(v) else 0), *([("AutoSuspendIdleTimeoutSec", int(v))] if int(v) else [])), ignoto=minuti(sosp))
        b.scelta(stato + "pul", "Pulsante di accensione", "", c.leggi(S, "PowerButtonAction", "16"), azioni, lambda v, s=stato: set_(s, "SuspendAndShutdown", ("PowerButtonAction", int(v))))
        if coperchio:
            b.scelta(stato + "cop", "Chiudendo il coperchio", "", c.leggi(S, "LidAction", "1"), azioni, lambda v, s=stato: set_(s, "SuspendAndShutdown", ("LidAction", int(v))))
        b.scelta(stato + "pro", "Prestazioni", "", c.leggi((stato, "Performance"), "PowerProfile"),
                 [("", "Come le lasci"), ("power-saver", "Risparmio"), ("balanced", "Bilanciate"), ("performance", "Massime")], lambda v, s=stato: set_(s, "Performance", ("PowerProfile", v or None)))
    if batt:
        B = "BatteryManagement"

        def bat(k):
            def f(v):
                scrivi(P, B, k, int(v))
                bus("org.kde.Solid.PowerManagement", "/org/kde/Solid/PowerManagement", "org.kde.Solid.PowerManagement", "reparseConfiguration")
            return f
        b.sezione("Batteria")
        b.cursore("bas", "Avvisa sotto il", "", c.intero(B, "BatteryLowLevel", 20), 10, 50, 5, bat("BatteryLowLevel"), unita="%")
        b.cursore("cri", "Quasi scarica sotto il", "", c.intero(B, "BatteryCriticalLevel", 5), 2, 15, 1, bat("BatteryCriticalLevel"), unita="%")
        b.scelta("azi", "Quando è quasi scarica", "", c.leggi(B, "BatteryCriticalAction", "1"), [a for a in azioni if a[0] in ("0", "1", "2", "8")], bat("BatteryCriticalAction"))


@pagina("kcm_screenlocker", "Blocco schermo", "Quando si blocca e quando chiede la password")
def blocco(b):
    c = Conf("kscreenlockerrc")
    D = "Daemon"

    def set_(*coppie):
        for k, v in coppie:
            scrivi("kscreenlockerrc", D, k, v)
        bus("org.freedesktop.ScreenSaver", "/ScreenSaver", "org.kde.screensaver", "configure")
    b.sezione()
    t = c.intero(D, "Timeout", 5) if c.si(D, "Autolock", True) else 0
    b.scelta("dopo", "Blocca da solo", "Se non tocchi niente", t, [(0, "Mai")] + [(m, minuti(m * 60)) for m in (1, 2, 5, 10, 15, 30, 60)],
             lambda v: set_(("Autolock", int(v) > 0), *([("Timeout", int(v))] if int(v) else [])), ignoto=minuti(t * 60))
    b.interruttore("ris", "Blocca al risveglio", "Dopo la sospensione serve la password", c.si(D, "LockOnResume", True), lambda v: set_(("LockOnResume", bool(v))))
    pw = c.si(D, "RequirePassword", True)
    b.interruttore("pw", "Chiedi la password", "Spento, chiunque può sbloccare questo PC", pw, lambda v: set_(("RequirePassword", bool(v))), conferma="Senza password: sicuro?" if pw else "")
    if pw:
        g = c.intero(D, "LockGrace", 5)
        b.scelta("gra", "Senza password se torni entro", "Appena bloccato, basta muovere il mouse", g, [(0, "Mai")] + tempi(5, 10, 30, 60, 300), lambda v: set_(("LockGrace", int(v))), ignoto=minuti(g))
    b.sezione("Aspetto")
    b.voce("asp", "Sfondo e orologio", "Si cambiano in Mocha Studio", "preferences-desktop-wallpaper-symbolic", [("vai", "Apri Studio", lambda _: ("mocha", "studio"))])


@pagina("kcm_smserver", "Avvio e arresto", "Cosa riaprire e quando chiedere conferma")
def sessione(b):
    c = Conf("ksmserverrc")
    G = "General"
    s = lambda k: lambda v: scrivi("ksmserverrc", G, k, v)  # noqa: E731
    b.sezione("All'accesso")
    b.scelta("riap", "Riapri", "", c.leggi(G, "loginMode", "restorePreviousLogout"),
             [("restorePreviousLogout", "Le app che avevi aperte"), ("emptySession", "Niente")], s("loginMode"), ignoto="Le app di una sessione salvata")
    b.testo("esc", "Tranne queste app", "Nomi separati da una virgola", c.leggi(G, "excludeApps"), s("excludeApps"), esempio="firefox, steam")
    b.sezione("Allo spegnimento")
    b.interruttore("conf", "Chiedi conferma", "Con 30 secondi per ripensarci", c.si(G, "confirmLogout", True), s("confirmLogout"))
    b.sezione()
    b.voce("avvii", "App che partono da sole", "", "system-run-symbolic", [("vai", "Apri", lambda _: ("pagina", "kcm_autostart"))])
