import os
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import cartella, cartella_sfondi, trad  # noqa: E402
"""Mocha Studio: l'elenco di ogni regolazione.

Ogni parametro: id, sezione, gruppo, etichetta, tipo, predefinito (= aspetto attuale di
Mocha OS), limiti, destinazione. L'interfaccia dello Studio si costruisce da qui:
aggiungere una regolazione = aggiungere una riga.

Tipi: number (decimale), int, color (#rrggbb o #aarrggbb), bool, choice, font, text.
Destinazioni: lock, qt, menu, spot, panels, dock, accent, palette, theme, kwin, wall.
Le destinazioni "pesanti" si applicano al rilascio del cursore.
"""

HEAVY_TARGETS = {"accent", "palette", "theme", "kwin", "wall", "icone"}
PARAMS = []
_sec = _grp = _tgt = None


def section(name, target):
    global _sec, _tgt
    _sec, _tgt = name, target


def group(name):
    global _grp
    _grp = name


def _add(pid, label, typ, default, **kw):
    p = dict(id=pid, section=_sec, group=_grp, label=label, type=typ, default=default,
             target=kw.pop("target", _tgt))
    p.update(kw)
    p["heavy"] = p["target"] in HEAVY_TARGETS
    PARAMS.append(p)


def N(pid, label, default, lo, hi, step=1, unit=""):
    _add(pid, label, "int" if all(isinstance(v, int) for v in (default, lo, hi, step)) else "number",
         default, min=lo, max=hi, step=step, unit=unit)


def C(pid, label, default):
    _add(pid, label, "color", default)


def B(pid, label, default):
    _add(pid, label, "bool", default)


def CH(pid, label, default, choices):
    """choices: lista di (valore, etichetta)"""
    _add(pid, label, "choice", default, choices=[list(c) for c in choices])


def F(pid, label, default):
    _add(pid, label, "font", default)


def T(pid, label, default):
    _add(pid, label, "text", default)


WEIGHTS = [(100, trad("Sottile")), (200, trad("Extra leggero")), (300, trad("Leggero")), (400, trad("Normale")), (500, trad("Medio")),
           (600, trad("Semi grassetto")), (700, trad("Grassetto")), (800, trad("Extra grassetto")), (900, trad("Nero"))]
ALIGN = [("left", trad("Sinistra")), ("center", trad("Centro")), ("right", trad("Destra"))]
HIDING = [("none", trad("Sempre visibile")), ("autohide", trad("Nascondi automaticamente")),
          ("dodgewindows", trad("Evita le finestre")), ("windowsgobelow", trad("Le finestre vanno sotto"))]
GRAD_DIR = [("down", trad("Dall'alto in basso")), ("up", trad("Dal basso in alto")), ("right", trad("Da sinistra a destra")),
            ("left", trad("Da destra a sinistra")), ("diag", trad("Diagonale"))]

# =====================================================================================
section("Generale", "accent")
group(trad("Accento"))
CH("accent.mode", trad("Origine dell'accento"), "auto", [("auto", trad("Automatico dagli sfondi")),
   ("tuned", trad("Automatico, corretto a mano")), ("fixed", trad("Colore fisso"))])
C("accent.color", trad("Colore fisso"), "#80d7f0")
N("accent.hue", trad("Spostamento tonalità (corretto)"), 0, -180, 180, 1, "°")
N("accent.saturation", trad("Saturazione (corretto)"), 1.0, 0.3, 1.6, 0.05, "×")
N("accent.lightness", trad("Luminosità"), 0.72, 0.45, 0.88, 0.01)
B("accent.icons", trad("Cartelle color accento"), True)
B("accent.cursor", trad("Cursore color accento"), True)
B("accent.apps", trad("Konsole e Firefox seguono l'accento"), True)

section("Generale", "palette")
group(trad("Palette (colori di base)"))
C("palette.base", trad("Sfondo viste"), "#1e1e2e")
C("palette.mantle", trad("Sfondo alternato"), "#181825")
C("palette.window", trad("Sfondo finestre"), "#181825")
C("palette.crust", trad("Sfondo più scuro"), "#11111b")
C("palette.header", trad("Intestazioni"), "#181825")
C("palette.button", trad("Pulsanti"), "#313244")
C("palette.tooltip", trad("Suggerimenti"), "#1e1e2e")
C("palette.text", trad("Testo"), "#cdd6f4")
C("palette.subtext", trad("Testo secondario"), "#a6adc8")
C("palette.link", trad("Collegamenti"), "#b4befe")
C("palette.negative", trad("Errori"), "#f38ba8")
C("palette.positive", trad("Conferme"), "#a6e3a1")
C("palette.neutral", trad("Avvisi"), "#f9e2af")

section("Generale", "wall")
group(trad("Sfondi"))
B("wall.rotate", trad("Sfondi a rotazione"), True)
N("wall.minutes", trad("Cambia ogni"), 60, 1, 1440, 1, "min")
T("wall.folder", trad("Cartella degli sfondi"), cartella_sfondi().replace(os.path.expanduser("~"), "~", 1))

# =====================================================================================
section("Schermata di blocco", "lock")
group(trad("Orologio"))
B("lock.clock.visible", trad("Mostra l'orologio"), True)
F("lock.clock.font", trad("Carattere"), "Inter Display")
CH("lock.clock.weight", trad("Spessore"), 800, WEIGHTS)
N("lock.clock.size", trad("Dimensione"), 196, 60, 360, 1, "px")
N("lock.clock.spacing", trad("Spaziatura lettere"), -7, -20, 30, 1, "px")
B("lock.clock.tabular", trad("Cifre a larghezza fissa"), True)
CH("lock.clock.format", trad("Formato"), "24", [("24", trad("24 ore")), ("12", trad("12 ore")), ("12ap", trad("12 ore con AM/PM"))])
B("lock.clock.italic", trad("Corsivo"), False)
C("lock.clock.hoursColor", trad("Colore ore"), "#cdd6f4")
CH("lock.clock.minutesMode", trad("Colore minuti"), "gradient", [("same", trad("Come le ore")), ("accent", trad("Accento")),
   ("custom", trad("Colore scelto")), ("gradient", trad("Sfumatura"))])
C("lock.clock.minutesColor", trad("Colore minuti scelto"), "#cdd6f4")
B("lock.clock.gradientHours", trad("Sfumatura anche sulle ore"), False)
CH("lock.clock.gradientDir", trad("Direzione sfumatura"), "down", GRAD_DIR)
C("lock.clock.gradientFrom", trad("Sfumatura: colore iniziale"), "#cdd6f4")
CH("lock.clock.gradientToMode", trad("Sfumatura: colore finale"), "accent", [("accent", trad("Accento")), ("custom", trad("Scelto"))])
C("lock.clock.gradientTo", trad("Sfumatura: colore finale scelto"), "#80d7f0")
N("lock.clock.gradientStart", trad("Sfumatura: inizio"), 0.15, 0.0, 1.0, 0.05)
N("lock.clock.gradientEnd", trad("Sfumatura: fine"), 0.9, 0.0, 1.0, 0.05)
N("lock.clock.opacity", trad("Opacità"), 1.0, 0.1, 1.0, 0.05)

group(trad("Separatore dell'orologio"))
CH("lock.sep.style", trad("Stile"), "dots", [("dots", trad("Pallini")), ("colon", trad("Due punti")), ("bar", trad("Barretta")),
   ("dot", trad("Punto singolo")), ("none", trad("Nessuno"))])
CH("lock.sep.colorMode", trad("Colore"), "accent", [("accent", trad("Accento")), ("hours", trad("Come le ore")), ("custom", trad("Scelto"))])
C("lock.sep.color", trad("Colore scelto"), "#80d7f0")
N("lock.sep.size", trad("Dimensione pallini"), 20, 4, 60, 1, "px")
N("lock.sep.gap", trad("Distanza tra i pallini"), 40, 0, 120, 1, "px")
N("lock.sep.margin", trad("Spazio ai lati"), 12, 0, 80, 1, "px")
N("lock.sep.offset", trad("Spostamento verticale"), 6, -60, 60, 1, "px")
CH("lock.sep.blink", trad("Animazione"), "pulse", [("pulse", trad("Pulsa ogni secondo")), ("blink", trad("Lampeggia")),
   ("breathe", trad("Respiro lento")), ("none", trad("Ferma"))])
N("lock.sep.dim", trad("Opacità minima"), 0.55, 0.0, 1.0, 0.05)

group(trad("Effetti dell'orologio"))
B("lock.clock.shadow", trad("Ombra"), True)
C("lock.clock.shadowColor", trad("Colore ombra"), "#b3000000")
N("lock.clock.shadowRadius", trad("Morbidezza ombra"), 7, 0, 40, 1, "px")
N("lock.clock.shadowY", trad("Spostamento ombra"), 1, -20, 20, 1, "px")
B("lock.clock.glow", trad("Bagliore"), False)
CH("lock.clock.glowColorMode", trad("Colore bagliore"), "accent", [("accent", trad("Accento")), ("custom", trad("Scelto"))])
C("lock.clock.glowColor", trad("Colore bagliore scelto"), "#80d7f0")
N("lock.clock.glowRadius", trad("Ampiezza bagliore"), 24, 2, 64, 1, "px")
N("lock.clock.glowStrength", trad("Intensità bagliore"), 0.5, 0.05, 1.0, 0.05)
CH("lock.clock.anim", trad("Animazione dell'orologio"), "none", [("none", trad("Nessuna")), ("breathe", trad("Respiro")),
   ("float", trad("Galleggia"))])
CH("lock.clock.enterFx", trad("Entrata dell'orologio"), "none", [("none", trad("Nessuna")), ("fade", trad("Dissolvenza")),
   ("slide", trad("Scivola dal basso")), ("zoom", trad("Zoom")), ("blur", trad("Dal sfocato"))])

group(trad("Posizione dell'orologio"))
CH("lock.clock.anchor", trad("Posizione"), "auto", [("auto", trad("Sopra l'utente (standard)")), ("top", trad("In alto")),
   ("center", trad("Al centro")), ("bottom", trad("In basso"))])
CH("lock.clock.align", trad("Allineamento"), "center", ALIGN)
N("lock.clock.offsetX", trad("Spostamento orizzontale"), 0, -1200, 1200, 1, "px")
N("lock.clock.offsetY", trad("Spostamento verticale"), 0, -700, 700, 1, "px")
N("lock.clock.margin", trad("Margine dai bordi"), 80, 0, 400, 1, "px")
N("lock.clock.awakeScale", trad("Scala al risveglio"), 1.0, 0.5, 1.2, 0.05, "×")

group(trad("Data"))
B("lock.date.visible", trad("Mostra la data"), True)
CH("lock.date.position", trad("Posizione"), "above", [("above", trad("Sopra l'ora")), ("below", trad("Sotto l'ora"))])
CH("lock.date.format", trad("Formato"), "dddd d MMMM", [("dddd d MMMM", trad("domenica 6 dicembre")),
   ("ddd d MMM", trad("dom 6 dic")), ("dddd d MMMM yyyy", trad("domenica 6 dicembre 2026")), ("d/M/yyyy", "6/12/2026"),
   ("dddd", trad("domenica")), ("d MMMM", trad("6 dicembre"))])
CH("lock.date.case", trad("Maiuscole"), "upper", [("upper", trad("TUTTO MAIUSCOLO")), ("normal", trad("Normale")),
   ("capital", trad("Iniziale maiuscola"))])
F("lock.date.font", trad("Carattere"), "Inter")
CH("lock.date.weight", trad("Spessore"), 600, WEIGHTS)
N("lock.date.size", trad("Dimensione"), 15, 8, 60, 1, "px")
N("lock.date.spacing", trad("Spaziatura lettere"), 4, -2, 20, 0.5, "px")
CH("lock.date.colorMode", trad("Colore"), "accent", [("accent", trad("Accento")), ("text", trad("Come le ore")), ("custom", trad("Scelto"))])
C("lock.date.color", trad("Colore scelto"), "#b4befe")
N("lock.date.gap", trad("Distanza dall'ora"), -4, -60, 80, 1, "px")
B("lock.date.pill", trad("Pillola di vetro"), True)
C("lock.date.pillColor", trad("Colore pillola"), "#6b12121c")
N("lock.date.pillRadius", trad("Arrotondamento pillola"), 19, 0, 30, 1, "px")
N("lock.date.pillPadX", trad("Imbottitura orizzontale"), 20, 0, 60, 1, "px")
N("lock.date.pillHeight", trad("Altezza pillola"), 38, 20, 80, 1, "px")
N("lock.date.pillBorder", trad("Bordo pillola"), 1, 0, 4, 1, "px")
C("lock.date.pillBorderColor", trad("Colore bordo"), "#1affffff")
B("lock.date.underline", trad("Filo d'accento sotto"), True)
N("lock.date.underlineWidth", trad("Lunghezza filo"), 0.32, 0.05, 1.0, 0.01, "×")

group(trad("Barra dei secondi"))
CH("lock.sec.style", trad("Stile"), "bar", [("bar", trad("Barra")), ("dots", trad("Puntini (12)")),
   ("text", trad("Numero")), ("none", trad("Nascosti"))])
N("lock.sec.width", trad("Lunghezza"), 260, 40, 900, 1, "px")
N("lock.sec.thickness", trad("Spessore"), 4, 1, 16, 1, "px")
N("lock.sec.gap", trad("Distanza dall'ora"), -10, -60, 80, 1, "px")
CH("lock.sec.colorMode", trad("Colore"), "accent", [("accent", trad("Accento")), ("text", trad("Testo")), ("custom", trad("Scelto"))])
C("lock.sec.color", trad("Colore scelto"), "#80d7f0")
N("lock.sec.track", trad("Opacità binario"), 0.12, 0.0, 0.6, 0.01)
B("lock.sec.smooth", trad("Movimento fluido"), True)

group(trad("Avatar e nome"))
B("lock.avatar.visible", trad("Mostra avatar e nome"), True)
N("lock.avatar.size", trad("Dimensione avatar"), 112, 48, 260, 1, "px")
N("lock.avatar.nameSize", trad("Dimensione nome (0 = automatica)"), 0, 0, 40, 1, "pt")

group(trad("Campo password"))
N("lock.pw.width", trad("Larghezza minima (0 = automatica)"), 0, 0, 800, 10, "px")
N("lock.pw.height", trad("Altezza"), 48, 30, 80, 1, "px")
N("lock.pw.radius", trad("Arrotondamento"), 24, 0, 40, 1, "px")
C("lock.pw.bg", trad("Colore vetro"), "#7a12121c")
C("lock.pw.bgFocus", trad("Colore vetro attivo"), "#9e12121c")
N("lock.pw.border", trad("Bordo"), 1, 0, 4, 1, "px")
C("lock.pw.borderColor", trad("Colore bordo"), "#1fffffff")
N("lock.pw.focusBorder", trad("Bordo attivo"), 2, 0, 5, 1, "px")
CH("lock.pw.focusMode", trad("Colore bordo attivo"), "accent", [("accent", trad("Accento")), ("custom", trad("Scelto"))])
C("lock.pw.focusColor", trad("Colore bordo attivo scelto"), "#80d7f0")
C("lock.pw.text", trad("Colore testo"), "#cdd6f4")
N("lock.pw.textSize", trad("Dimensione testo (0 = automatica)"), 0, 0, 30, 1, "pt")
N("lock.pw.padX", trad("Imbottitura"), 22, 4, 60, 1, "px")
T("lock.pw.placeholder", trad("Testo segnaposto"), "Password")

group(trad("Pulsante di sblocco"))
B("lock.btn.visible", trad("Mostra il pulsante"), True)
CH("lock.btn.shape", trad("Forma"), "circle", [("circle", trad("Cerchio")), ("rounded", trad("Quadrato arrotondato")), ("square", trad("Quadrato"))])
CH("lock.btn.colorMode", trad("Colore"), "accent", [("accent", trad("Accento")), ("glass", trad("Vetro")), ("custom", trad("Scelto"))])
C("lock.btn.color", trad("Colore scelto"), "#80d7f0")
C("lock.btn.icon", trad("Colore icona"), "#11111b")
N("lock.btn.iconSize", trad("Dimensione icona"), 22, 12, 40, 1, "px")
N("lock.btn.gap", trad("Distanza dal campo"), 10, 0, 40, 1, "px")

group(trad("Azioni e barra in basso"))
B("lock.actions.visible", trad("Sospendi / Cambia utente"), True)
B("lock.footer.visible", trad("Barra in basso (tastiera, batteria)"), True)

group(trad("Sfondo e aurora"))
B("lock.aurora.visible", trad("Sfondo animato"), True)
CH("lock.aurora.style", trad("Tipo di sfondo animato"), "aurora", [("aurora", trad("Aurora")), ("bokeh", trad("Bokeh (luci sfocate)")),
   ("stars", trad("Stelle cadenti")), ("waves", trad("Onde di luce"))])
N("lock.aurora.idle", trad("Intensità a riposo"), 1.0, 0.0, 1.0, 0.05)
N("lock.aurora.awake", trad("Intensità al risveglio"), 0.85, 0.0, 1.0, 0.05)
N("lock.aurora.blob", trad("Intensità aloni"), 0.30, 0.0, 0.8, 0.01)
N("lock.aurora.size", trad("Grandezza aloni"), 1.0, 0.4, 2.0, 0.05, "×")
N("lock.aurora.speed", trad("Velocità"), 1.0, 0.1, 4.0, 0.1, "×")
N("lock.aurora.tint", trad("Velo scuro"), 0.35, 0.0, 0.9, 0.01)
C("lock.aurora.c1", trad("Colore %d") % 1, "#cba6f7")
C("lock.aurora.c2", trad("Colore %d") % 2, "#89b4fa")
C("lock.aurora.c3", trad("Colore %d") % 3, "#94e2d5")
C("lock.aurora.c4", trad("Colore %d") % 4, "#f5c2e7")
C("lock.aurora.c5", trad("Colore %d") % 5, "#b4befe")
B("lock.aurora.useAccent", trad("Usa l'accento come colore 1"), False)
B("lock.particles.visible", trad("Particelle"), True)
N("lock.particles.count", trad("Numero particelle"), 60, 0, 300, 1)
N("lock.particles.size", trad("Dimensione particelle"), 1.0, 0.3, 4.0, 0.1, "×")
N("lock.particles.opacity", trad("Luminosità particelle"), 0.75, 0.05, 1.0, 0.05)
N("lock.particles.speed", trad("Velocità particelle"), 1.0, 0.2, 4.0, 0.1, "×")
N("lock.bg.dim", trad("Oscura lo sfondo"), 0.0, 0.0, 0.9, 0.01)

group(trad("Schermata Spegni / Riavvia"))
B("logout.useLockClock", trad("Orologio uguale alla schermata di blocco"), False)
N("logout.clockSize", trad("Dimensione orologio"), 112, 40, 260, 1, "px")
CH("logout.clockWeight", trad("Spessore orologio"), 100, WEIGHTS)
N("logout.aurora", trad("Intensità aurora"), 0.6, 0.0, 1.0, 0.05)
N("logout.dim", trad("Velo scuro"), 0.42, 0.0, 0.9, 0.01)
N("logout.avatar", trad("Dimensione avatar"), 40, 0, 120, 1, "px")

# =====================================================================================
section("Pannelli e dock", "panels")
group(trad("Pannelli in alto"))
N("top.height", trad("Altezza"), 36, 20, 80, 1, "px")
B("top.floating", trad("Flottanti"), True)
CH("top.hiding", trad("Visibilità"), "dodgewindows", HIDING)
group(trad("Vetro dei pannelli in alto"))
CH("top.bgMode", trad("Riempimento"), "custom", [("system", trad("Colore del tema")), ("custom", trad("Colore scelto")),
   ("gradient", trad("Sfumatura")), ("accent", trad("Accento")), ("none", trad("Trasparente"))])
C("top.bgColor", trad("Colore scelto"), "#06060a")
N("top.bgAlpha", trad("Opacità del vetro"), 0.42, 0.0, 1.0, 0.01)
C("top.gradFrom", trad("Sfumatura: colore 1"), "#1e1e2e")
C("top.gradTo", trad("Sfumatura: colore 2"), "#313244")
CH("top.gradDir", trad("Sfumatura: direzione"), 0, [(0, trad("Orizzontale")), (1, trad("Verticale"))])
B("top.blur", trad("Sfocatura dietro"), False)
N("top.radius", trad("Arrotondamento"), 18, 0, 40, 1, "px")
N("top.border", trad("Bordo"), 1, 0, 6, 1, "px")
CH("top.borderMode", trad("Colore bordo"), "accent", [("custom", trad("Scelto")), ("accent", trad("Accento"))])
C("top.borderColor", trad("Colore bordo scelto"), "#ffffff")
N("top.borderAlpha", trad("Opacità bordo"), 0.35, 0.0, 1.0, 0.01)
B("top.shadow", trad("Ombra"), False)
C("top.shadowColor", trad("Colore ombra"), "#000000")
N("top.shadowSize", trad("Ampiezza ombra"), 8, 0, 40, 1, "px")
N("top.shadowY", trad("Spostamento ombra"), 2, -20, 20, 1, "px")
B("top.glow", trad("Bagliore colorato attorno"), False)
CH("top.glowMode", trad("Colore del bagliore"), "accent", [("accent", trad("Accento")), ("custom", trad("Scelto"))])
C("top.glowColor", trad("Colore del bagliore scelto"), "#cba6f7")
N("top.glowSize", trad("Ampiezza bagliore"), 12, 2, 40, 1, "px")
N("top.glowAlpha", trad("Intensità bagliore"), 0.6, 0.1, 1.0, 0.05)
B("top.islands", trad("Isole: sfondo separato per ogni widget"), False)
N("top.islandRadius", trad("Arrotondamento isole"), 10, 0, 30, 1, "px")
N("top.islandAlpha", trad("Opacità isole"), 0.08, 0.02, 0.5, 0.01)
N("top.margin", trad("Margine esterno"), 0, 0, 30, 1, "px")
N("top.paddingX", trad("Spazio interno ai lati"), 0, 0, 40, 1, "px")
N("top.paddingY", trad("Spazio interno sopra e sotto"), 0, 0, 30, 1, "px")
B("top.fgCustom", trad("Colore testo e icone personalizzato"), False)
CH("top.fgMode", trad("Colore testo e icone"), "accent", [("accent", trad("Accento")), ("custom", trad("Scelto"))])
C("top.fgColor", trad("Colore testo scelto"), "#cdd6f4")

group("Dock")
N("dock.height", trad("Altezza"), 76, 32, 140, 1, "px")
B("dock.floating", trad("Flottante"), True)
CH("dock.hiding", trad("Visibilità"), "dodgewindows", HIDING)
CH("dock.align", trad("Allineamento"), "center", ALIGN)
group(trad("Vetro del dock"))
CH("dock.bgMode", trad("Riempimento"), "system", [("system", trad("Colore del tema")), ("custom", trad("Colore scelto")),
   ("gradient", trad("Sfumatura")), ("accent", trad("Accento")), ("none", trad("Trasparente"))])
C("dock.bgColor", trad("Colore scelto"), "#1e1e2e")
N("dock.bgAlpha", trad("Opacità del vetro"), 0.42, 0.0, 1.0, 0.01)
C("dock.gradFrom", trad("Sfumatura: colore 1"), "#1e1e2e")
C("dock.gradTo", trad("Sfumatura: colore 2"), "#313244")
CH("dock.gradDir", trad("Sfumatura: direzione"), 0, [(0, trad("Orizzontale")), (1, trad("Verticale"))])
B("dock.blur", trad("Sfocatura dietro"), True)
N("dock.radius", trad("Arrotondamento"), 23, 0, 60, 1, "px")
N("dock.border", trad("Bordo"), 1, 0, 6, 1, "px")
CH("dock.borderMode", trad("Colore bordo"), "custom", [("custom", trad("Scelto")), ("accent", trad("Accento"))])
C("dock.borderColor", trad("Colore bordo scelto"), "#ffffff")
N("dock.borderAlpha", trad("Opacità bordo"), 0.1, 0.0, 1.0, 0.01)
B("dock.shadow", trad("Ombra"), False)
C("dock.shadowColor", trad("Colore ombra"), "#000000")
N("dock.shadowSize", trad("Ampiezza ombra"), 8, 0, 40, 1, "px")
N("dock.shadowY", trad("Spostamento ombra"), 2, -20, 20, 1, "px")
B("dock.glow", trad("Bagliore colorato attorno"), False)
CH("dock.glowMode", trad("Colore del bagliore"), "accent", [("accent", trad("Accento")), ("custom", trad("Scelto"))])
C("dock.glowColor", trad("Colore del bagliore scelto"), "#cba6f7")
N("dock.glowSize", trad("Ampiezza bagliore"), 12, 2, 40, 1, "px")
N("dock.glowAlpha", trad("Intensità bagliore"), 0.6, 0.1, 1.0, 0.05)
N("dock.margin", trad("Margine esterno"), 0, 0, 30, 1, "px")
N("dock.paddingX", trad("Spazio interno ai lati"), 8, 0, 40, 1, "px")
N("dock.paddingY", trad("Spazio interno sopra e sotto"), 0, 0, 30, 1, "px")

section("Pannelli e dock", "dock")
group(trad("Icone del dock"))
N("dock.iconSizePx", trad("Dimensione icone"), 56, 16, 128, 1, "px")
N("dock.iconSpacing", trad("Spaziatura icone"), 1, 0, 10, 1)
N("dock.taskSpacingSize", trad("Spazio tra le app"), 0, 0, 20, 1)
B("dock.taskHoverEffect", trad("Effetto al passaggio"), True)
CH("dock.taskHoverEffectStyle", trad("Stile effetto"), 0, [(0, trad("Semplice")), (1, trad("Parabolico"))])
N("dock.iconZoomFactor", trad("Ingrandimento"), 18, 0, 64, 1, "px")
N("dock.iconZoomDuration", trad("Durata ingrandimento"), 160, 0, 800, 10, "ms")
B("dock.clipIconToShape", trad("Ritaglia le icone"), False)
N("dock.iconClipRadius", trad("Arrotondamento ritaglio"), 50, 0, 50, 1, "%")
B("dock.clipIconBackgroundEnabled", trad("Sfondo dietro le icone"), False)
C("dock.clipIconBackgroundColor", trad("Colore sfondo icone"), "#000000")
N("dock.clipIconBackgroundOpacity", trad("Opacità sfondo icone"), 20, 0, 100, 1, "%")
B("dock.cursorGlow", trad("Bagliore che segue il cursore"), False)
B("dock.smokeExplosionOnClose", trad("Fumo alla chiusura"), False)
group(trad("Indicatori del dock"))
B("dock.indicatorsEnabled", trad("Mostra indicatori"), True)
CH("dock.indicatorLook", trad("Stile indicatori"), "custom", [("custom", trad("Come regolato qui sotto")), ("dots", trad("Puntini")),
   ("dash", trad("Trattini")), ("pill", trad("Pillole larghe")), ("line", trad("Linea sottile"))])
B("dock.indicatorDesaturate", trad("App ridotte a icona: indicatore grigio"), False)
CH("dock.indicatorStyle", trad("Stile"), 1, [(0, trad("Linea")), (1, trad("Trattini"))])
CH("dock.indicatorColor", trad("Colore"), "accent", [("accent", trad("Accento")), ("dominant", trad("Colore dell'icona")), ("custom", trad("Scelto"))])
C("dock.indicatorCustomColor", trad("Colore scelto"), "#ffffff")
N("dock.indicatorSize", trad("Spessore"), 5, 1, 20, 1, "px")
N("dock.indicatorLength", trad("Lunghezza"), 5, 1, 60, 1, "px")
N("dock.indicatorActiveSize", trad("Spessore app attiva"), 5, 1, 20, 1, "px")
N("dock.indicatorActiveLength", trad("Lunghezza app attiva"), 20, 1, 80, 1, "px")
N("dock.indicatorHoverSize", trad("Spessore al passaggio"), 5, 1, 20, 1, "px")
N("dock.indicatorHoverLength", trad("Lunghezza al passaggio"), 12, 1, 80, 1, "px")
N("dock.indicatorRadius", trad("Arrotondamento"), 100, 0, 100, 1, "%")
N("dock.indicatorEdgeOffset", trad("Distanza dal bordo"), 2, 0, 20, 1, "px")
N("dock.indicatorMaxLimit", trad("Massimo per gruppo"), 3, 1, 10, 1)
B("dock.indicatorsAnimated", trad("Animati"), True)
B("dock.indicatorDimInactive", trad("Attenua inattivi"), False)
N("dock.indicatorInactiveOpacity", trad("Opacità inattivi"), 90, 0, 100, 1, "%")
B("dock.indicatorShowPlus", trad("Mostra + per i gruppi"), False)
CH("dock.indicatorLocation", trad("Lato"), 0, [(0, trad("In basso")), (1, trad("A sinistra")), (2, trad("A destra")), (3, trad("In alto"))])
group(trad("Badge e anteprime del dock"))
B("dock.showBadges", trad("Badge di notifica"), True)
CH("dock.badgeColorMode", trad("Colore badge"), 0, [(0, trad("Automatico")), (1, trad("Accento")), (2, trad("Scelto"))])
C("dock.badgeCustomColor", trad("Colore badge scelto"), "#ff3b30")
B("dock.showToolTips", trad("Anteprime delle finestre"), True)
B("dock.showLivePreview", trad("Anteprime dal vivo"), True)
N("dock.previewSize", trad("Dimensione anteprime"), 48, 16, 96, 1)
B("dock.indicateAudioStreams", trad("Indica le app che suonano"), True)

# =====================================================================================
section("Impostazioni rapide", "qt")
group(trad("Pannello"))
N("qt.width", trad("Larghezza"), 420, 300, 640, 2, "px")
N("qt.margin", trad("Margine interno"), 16, 4, 40, 1, "px")
N("qt.spacing", trad("Spazio tra le sezioni"), 14, 2, 40, 1, "px")
N("qt.titleScale", trad("Dimensione del titolo"), 1.15, 0.8, 2.0, 0.05, "×")
B("qt.showTitle", trad("Mostra titolo e data"), True)
N("qt.anim", trad("Durata animazioni"), 160, 0, 600, 10, "ms")
group(trad("Riquadri"))
N("qt.columns", trad("Colonne"), 2, 1, 4, 1)
N("qt.tileHeight", trad("Altezza riquadri"), 68, 40, 110, 1, "px")
N("qt.tileGap", trad("Spazio tra i riquadri"), 10, 0, 30, 1, "px")
N("qt.tileRadius", trad("Arrotondamento riquadri"), 22, 0, 40, 1, "px")
N("qt.iconCircle", trad("Riquadro dell'icona"), 40, 0, 60, 1, "px")
N("qt.iconSize", trad("Dimensione icone"), 20, 12, 36, 1, "px")
N("qt.glass", trad("Opacità vetro"), 0.07, 0.0, 0.5, 0.01)
N("qt.hover", trad("Opacità al passaggio"), 0.13, 0.0, 0.6, 0.01)
N("qt.border", trad("Opacità bordo"), 0.08, 0.0, 0.6, 0.01)
N("qt.subtitle", trad("Opacità sottotitolo"), 0.72, 0.2, 1.0, 0.02)
B("qt.showSubtitle", trad("Mostra il sottotitolo"), True)
group(trad("Colori"))
B("qt.useSystemAccent", trad("Usa l'accento di sistema"), True)
C("qt.accentColor", trad("Accento personale"), "#80d7f0")
C("qt.accentFg", trad("Testo sui riquadri accesi"), "#1e1e2e")
CH("qt.activeStyle", trad("Riquadri accesi"), "fill", [("fill", trad("Pieni d'accento")), ("tint", trad("Velati d'accento")),
   ("outline", trad("Solo bordo d'accento")), ("gradient", trad("Sfumatura d'accento")), ("glow", trad("Bagliore d'accento"))])
group(trad("Effetti"))
CH("qt.openFx", trad("Apertura del pannello"), "isola", [('isola', trad("Come l'isola")), ('none', trad('Standard di Plasma')), ('fade', trad('Dissolvenza')), ('zoom', trad('Zoom')), ('slide', trad("Scivola dall'alto")), ('bounce', trad('Zoom con rimbalzo'))])
CH("qt.hoverFx", trad("Passaggio del mouse"), "lighten", [('none', trad('Nessuno')), ('lighten', trad('Schiarisci')), ('lift', trad('Solleva')), ('grow', trad('Ingrandisci')), ('glow', trad("Bagliore d'accento"))])
CH("qt.clickFx", trad("Clic"), "none", [('none', trad('Nessuno')), ('pulse', trad('Pulsazione')), ('ripple', trad('Onda'))])
group(trad("Schede e pulsanti"))
N("qt.cardRadius", trad("Arrotondamento schede"), 24, 0, 40, 1, "px")
N("qt.sliderHeight", trad("Altezza dei cursori"), 46, 32, 64, 1, "px")
N("qt.actionSize", trad("Pulsanti in basso"), 48, 28, 64, 1, "px")
N("qt.actionRadius", trad("Arrotondamento pulsanti"), 16, 0, 32, 1, "px")
N("qt.compactSpacing", trad("Spazio icone nel pannello"), 8, 0, 40, 1, "px")
group(trad("Elementi visibili"))
B("qt.showWifi", "Wi‑Fi", True)
B("qt.showBluetooth", "Bluetooth", True)
B("qt.showDnd", trad("Non disturbare"), True)
B("qt.showNight", trad("Luce notturna"), True)
B("qt.showDay", trad("Giornata (vetro e luminosità)"), True)
B("qt.showModes", trad("Modalità"), True)
B("qt.showVpn", "VPN", True)
B("qt.showProfile", trad("Profilo energetico"), True)
B("qt.showCaffeine", trad("Caffeina"), True)
B("qt.showMic", trad("Microfono"), True)
B("qt.showPause", trad("Acqua e pause"), True)
B("qt.showVolume", trad("Volume"), True)
B("qt.showBrightness", trad("Luminosità"), True)
B("qt.showPhone", trad("Telefono"), True)
B("qt.showActions", trad("Pulsanti azione"), True)

section("Menu e Hover", "menu")
group(trad("Menu applicazioni"))
N("menu.width", trad("Larghezza"), 640, 420, 1000, 10, "px")
N("menu.height", trad("Altezza"), 700, 420, 1100, 10, "px")
N("menu.columns", trad("Colonne"), 6, 3, 10, 1)
N("menu.cellHeight", trad("Altezza celle"), 108, 72, 160, 1, "px")
N("menu.iconSize", trad("Dimensione icone"), 48, 24, 96, 1, "px")
N("menu.tileRadius", trad("Arrotondamento celle"), 16, 0, 40, 1, "px")
N("menu.hover", trad("Opacità al passaggio"), 0.09, 0.0, 0.4, 0.01)
N("menu.searchHeight", trad("Altezza ricerca"), 48, 32, 72, 1, "px")
N("menu.searchRadius", trad("Arrotondamento ricerca"), 24, 0, 36, 1, "px")
N("menu.glass", trad("Opacità vetro dei campi"), 0.07, 0.0, 0.4, 0.01)
N("menu.anim", trad("Durata animazioni"), 220, 0, 800, 10, "ms")
group(trad("Effetti del menu"))
CH("menu.openFx", trad("Apertura"), "isola", [('isola', trad("Come l'isola")), ('none', trad('Nessuna')), ('fade', trad('Dissolvenza')), ('zoom', trad('Zoom')), ('slide', trad("Scivola dall'alto")), ('bounce', trad('Zoom con rimbalzo'))])
CH("menu.hoverFx", trad("Passaggio del mouse"), "lighten", [('none', trad('Nessuno')), ('lighten', trad('Schiarisci')), ('lift', trad('Solleva')), ('grow', trad('Ingrandisci')), ('glow', trad("Bagliore d'accento"))])
CH("menu.clickFx", trad("Clic"), "none", [('none', trad('Nessuno')), ('pulse', trad('Pulsazione')), ('ripple', trad('Onda'))])
CH("menu.selStyle", trad("Elemento evidenziato"), "fill", [('fill', trad('Riempimento')), ('outline', trad("Contorno d'accento")), ('glow', trad("Bagliore d'accento")), ('bar', trad("Barra laterale d'accento"))])
section("Menu e Hover", "spot")
group("Hover")
N("spot.width", trad("Larghezza"), 680, 400, 1200, 10, "px")
N("spot.fieldHeight", trad("Altezza campo"), 64, 40, 100, 1, "px")
N("spot.fontSize", trad("Dimensione testo"), 20, 10, 36, 1, "pt")
N("spot.rowHeight", trad("Altezza risultati (0 = automatica)"), 0, 0, 100, 1, "px")
N("spot.iconSize", trad("Icone risultati"), 38, 16, 64, 1, "px")
N("spot.radius", trad("Arrotondamento selezione"), 16, 0, 32, 1, "px")
N("spot.anim", trad("Durata animazione"), 260, 0, 800, 10, "ms")
group(trad("Effetti di Hover"))
CH("spot.openFx", trad("Apertura"), "bounce", [('none', trad('Nessuna')), ('fade', trad('Dissolvenza')), ('zoom', trad('Zoom')), ('slide', trad("Scivola dall'alto")), ('bounce', trad('Si allarga, come il menu'))])
CH("spot.selStyle", trad("Risultato scelto"), "fill", [('fill', trad('Riempimento')), ('outline', trad("Contorno d'accento")), ('glow', trad("Bagliore d'accento")), ('bar', trad("Barra laterale d'accento"))])

# =====================================================================================
section("Tema e finestre", "theme")
group(trad("Popup e menu di Plasma"))
N("theme.dialogRadius", trad("Arrotondamento popup"), 14, 0, 32, 1, "px")
N("theme.dialogOpacity", trad("Opacità popup"), 0.8, 0.2, 1.0, 0.01)
N("theme.dialogBorder", trad("Opacità bordo popup"), 0.1, 0.0, 0.6, 0.01)
N("theme.shadow", trad("Intensità ombra popup"), 0.38, 0.0, 0.9, 0.01)
N("theme.widgetOpacity", trad("Opacità sfondo widget"), 0.72, 0.2, 1.0, 0.01)
N("theme.tooltipOpacity", trad("Opacità suggerimenti"), 0.88, 0.2, 1.0, 0.01)
N("theme.fieldRadius", trad("Arrotondamento campi"), 14, 0, 24, 1, "px")
N("theme.fieldOpacity", trad("Opacità campi"), 0.07, 0.0, 0.5, 0.01)
N("theme.selRadius", trad("Arrotondamento selezioni"), 12, 0, 24, 1, "px")
N("theme.selOpacity", trad("Opacità selezioni"), 0.38, 0.05, 1.0, 0.01)
N("theme.sliderThickness", trad("Spessore barre e cursori"), 5, 2, 12, 1, "px")
N("theme.contrast", trad("Saturazione dietro i popup"), 1.2, 0.5, 2.5, 0.05)

section("Tema e finestre", "kwin")
group(trad("Sfocatura ed effetti"))
B("kwin.blur", trad("Sfocatura"), True)
N("kwin.blurStrength", trad("Forza sfocatura"), 12, 1, 15, 1)
N("kwin.noise", trad("Grana del vetro"), 5, 0, 14, 1)
N("kwin.blurSaturation", trad("Saturazione del vetro"), 120, 50, 200, 5, "%")
B("kwin.contrast", trad("Contrasto dietro i pannelli"), True)
N("kwin.animSpeed", trad("Lentezza animazioni (0 = nessuna)"), 1.25, 0.0, 4.0, 0.05, "×")
CH("kwin.openEffect", trad("Apertura finestre"), "scale", [("scale", trad("Dal punto del clic (Mocha OS)")), ("glide", trad("Planata")),
   ("fade", trad("Dissolvenza")), ("none", trad("Nessuno"))])
CH("kwin.minimizeEffect", trad("Riduzione a icona"), "magiclamp", [("magiclamp", trad("Lampada magica")),
   ("squash", trad("Schiaccia")), ("none", trad("Nessuno"))])
CH("kwin.desktopEffect", trad("Cambio desktop"), "slide", [("slide", trad("Scorrimento")), ("fadedesktop", trad("Dissolvenza")),
   ("cube", trad("Cubo")), ("none", trad("Nessuno"))])
B("kwin.wobbly", trad("Finestre gommose"), False)
CH("kwin.closeFx", trad("Chiusura finestre"), "same", [("same", trad("Come l'apertura")), ("fallapart", trad("A pezzi"))])
B("kwin.moveTranslucency", trad("Finestre trasparenti mentre le sposti"), False)
N("kwin.moveOpacity", trad("Opacità durante lo spostamento"), 75, 20, 100, 5, "%")
B("kwin.dimInactive", trad("Oscura finestre inattive"), False)
N("kwin.dimStrength", trad("Quanto oscurare"), 20, 5, 60, 1, "%")
B("kwin.dimScreen", trad("Oscura per le richieste di amministratore"), True)
group(trad("Bordi delle finestre"))
N("kwin.cornerRadius", trad("Arrotondamento angoli"), 10, 0, 24, 1, "px")
CH("kwin.shadowSize", trad("Ombra finestre"), "ShadowLarge", [("ShadowNone", trad("Nessuna")), ("ShadowSmall", trad("Piccola")),
   ("ShadowMedium", trad("Media")), ("ShadowLarge", trad("Grande")), ("ShadowVeryLarge", trad("Molto grande"))])
N("kwin.shadowStrength", trad("Intensità ombra finestre"), 90, 0, 255, 5)
CH("kwin.buttonSize", trad("Pulsanti barra del titolo"), "ButtonLarge", [("ButtonTiny", trad("Minuscoli")), ("ButtonSmall", trad("Piccoli")),
   ("ButtonDefault", trad("Normali")), ("ButtonLarge", trad("Grandi")), ("ButtonVeryLarge", trad("Molto grandi"))])
CH("kwin.titleAlign", trad("Titolo"), "AlignCenterFullWidth", [("AlignLeft", trad("A sinistra")), ("AlignCenter", trad("Centrato")),
   ("AlignCenterFullWidth", trad("Centrato sulla finestra")), ("AlignRight", trad("A destra"))])
B("kwin.blurTitle", trad("Barra del titolo trasparente sfocata"), True)
CH("kwin.borderSize", trad("Bordi"), "None", [("None", trad("Nessuno")), ("NoSides", trad("Senza lati")), ("Tiny", trad("Sottilissimi")),
   ("Normal", trad("Normali")), ("Large", trad("Grandi"))])
group(trad("Trasparenze delle app"))
N("kwin.menuOpacity", trad("Menu"), 80, 30, 100, 1, "%")
N("kwin.menuBarOpacity", trad("Barra dei menu"), 74, 30, 100, 1, "%")
N("kwin.toolBarOpacity", trad("Barre degli strumenti"), 74, 30, 100, 1, "%")
N("kwin.tabBarOpacity", trad("Schede"), 74, 30, 100, 1, "%")
N("kwin.sidebarOpacity", trad("Barra laterale di Dolphin"), 74, 30, 100, 1, "%")
B("kwin.transparentDolphin", trad("Vista di Dolphin trasparente"), False)
group("Alt+Tab")
B("kwin.tabboxHighlight", trad("Evidenzia la finestra scelta"), True)
group(trad("Angoli attivi (spingi il puntatore in un angolo dello schermo)"))
ANGOLO = [("none", trad("Niente")), ("overview", trad("Tutte le finestre")), ("grid", trad("I desktop")), ("desktop", trad("Mostra la scrivania")),
          ("lock", trad("Blocca lo schermo"))]
CH("kwin.corner.tl", trad("In alto a sinistra"), "overview", ANGOLO)
CH("kwin.corner.tr", trad("In alto a destra"), "none", ANGOLO)
CH("kwin.corner.bl", trad("In basso a sinistra"), "none", ANGOLO)
CH("kwin.corner.br", trad("In basso a destra"), "desktop", ANGOLO)
group(trad("Primo piano"))
CH("kwin.focus", trad("Le nuove finestre possono interromperti"), "low",
   [("none", trad("Sempre")), ("low", trad("Quasi sempre")), ("medium", trad("Solo se le hai aperte tu")), ("high", trad("Quasi mai"))])


section("Modalità", "modes")
PROFILE_CH = [("", trad("Non lo cambia")), ("performance", trad("Prestazioni al massimo")), ("balanced", trad("Bilanciato")),
              ("power-saver", trad("Risparmio (PC silenzioso)"))]
NIGHT_CH = [("", trad("Non la cambia")), ("true", trad("Accesa (luce calda)")), ("false", trad("Spenta"))]
for _mid, _title, _d in (
        ("concentrazione", trad("Concentrazione"), dict(dnd=True, profile="balanced")),
        ("gioco", trad("Gioco"), dict(dnd=True, gamemode=True, inhibit=True, profile="performance")),
        ("presentazione", trad("Presentazione"), dict(dnd=True, inhibit=True, bright=100)),
        ("relax", trad("Relax"), dict(profile="power-saver", night="true", bright=50))):
    group(_title)
    B("mode.%s.dnd" % _mid, trad("Niente notifiche"), _d.get("dnd", False))
    B("mode.%s.inhibit" % _mid, trad("Schermo sempre acceso"), _d.get("inhibit", False))
    B("mode.%s.gamemode" % _mid, trad("GameMode (per i giochi)"), _d.get("gamemode", False))
    CH("mode.%s.profile" % _mid, trad("Profilo energetico"), _d.get("profile", ""), PROFILE_CH)
    CH("mode.%s.night" % _mid, trad("Luce notturna"), _d.get("night", ""), NIGHT_CH)
    N("mode.%s.bright" % _mid, trad("Luminosità (0 = non la cambia)"), _d.get("bright", 0), 0, 100, 5, "%")


section("Widget del desktop", "widgets")
group(trad("Quali widget sul desktop"))
_WID = [("weather", trad("Meteo")), ("music", trad("Musica")), ("system", trad("Sistema")), ("calendar", trad("Calendario")),
        ("clock", trad("Orologio grande")), ("screentime", trad("Tempo d'uso")), ("battery", trad("Batterie dei dispositivi")),
        ("photos", trad("Foto")), ("focus", trad("Concentrazione")), ("games", trad("Giochi recenti")), ("notes", trad("Note veloci")),
        ("reminders", trad("Promemoria")), ("net", trad("Rete (velocità in tempo reale)")), ("countdown", trad("Conto alla rovescia"))]
_WID_ON = {"weather", "music", "system", "calendar", "clock", "screentime", "battery", "photos"}
for _k, _n in _WID:
    B("wid.show." + _k, _n, _k in _WID_ON)
group(trad("Stile dei widget"))
_STILI = [("vetro", trad("Vetro scuro")), ("fumo", trad("Vetro chiaro")), ("colore", trad("Colorato con l'accento")),
          ("pieno", trad("Pieno, senza trasparenza")), ("nudo", trad("Senza sfondo"))]
CH("wid.stile", trad("Stile"), "vetro", _STILI)
N("wid.trasparenza", trad("Trasparenza"), 13, 0, 80, 1, "%")
N("wid.angoli", trad("Angoli"), 26, 0, 48, 1, "px")
B("wid.ombra", trad("Ombra"), True)
group(trad("Un widget diverso dagli altri (anche dal clic destro › Personalizza)"))
for _k, _n in _WID:
    if _k != "clock":                # l'orologio ha la sua pagina («Orologio della scrivania»)
        CH("wid.%s.stile" % _k, _n, "tutti", [("tutti", trad("Come gli altri"))] + _STILI)
group(trad("Disposizione"))
B("wid.grid", trad("Griglia magnetica in modalità modifica"), True)

def _app_musicali():
    """App per musica e video installate (per il widget Musica)."""
    import json, subprocess
    try:
        r = subprocess.run(["python3", os.path.expanduser("~/.local/share/mochaglass-widgets/code/musica_app.py"), "elenco"],
                           capture_output=True, text=True, timeout=10)
        apps = json.loads(r.stdout or "[]")
    except Exception:
        apps = []
    return [("auto", trad("Automatica (la prima che trova)")), ("", trad("Nessuna (solo controllo)"))] + [(a["id"], a["name"]) for a in apps]


_MUSICA = _app_musicali()
group(trad("Musica"))
CH("wid.music.app", trad("App musicale (▶ la avvia in sottofondo)"), "auto", _MUSICA)

group(trad("Meteo"))
CH("wid.locMode", trad("Posizione"), "city", [("city", trad("Città scelta")), ("auto", trad("Automatica (dove si trova il PC)"))])
_add("wid.city", trad("Città (vuoto = quella del fuso orario)"), "place", "")
CH("wid.units", trad("Temperatura"), "celsius", [("celsius", trad("Gradi Celsius (°C)")), ("fahrenheit", trad("Gradi Fahrenheit (°F)"))])


def _cartelle_foto():
    """Immagini e le sue sottocartelle (per il widget Foto)."""
    base = cartella("PICTURES", trad("Immagini"))
    out = [("", trad("Immagini (tutte le foto)"))]
    try:
        for d in sorted(os.listdir(base)):
            if not d.startswith(".") and os.path.isdir(os.path.join(base, d)) and d.lower() not in ("schermate", "sfondi", "screenshots", "wallpapers"):
                out.append((os.path.join(base, d), trad("Immagini › ") + d))
    except OSError:
        pass
    return out


# ogni widget: un interruttore per i suggerimenti intelligenti e le sue due o tre regolazioni
group(trad("Calendario"))
B("wid.calendar.consigli", trad("Suggerimenti: impegno in arrivo, programma di domani"), True)
CH("wid.calendar.avviso", trad("Avvisa prima di un impegno"), 15, [(0, trad("Mai")), (5, trad("5 minuti prima")), (10, trad("10 minuti prima")),
   (15, trad("15 minuti prima")), (30, trad("Mezz'ora prima")), (60, trad("Un'ora prima"))])
group(trad("Sistema"))
B("wid.system.consigli", trad("Suggerimenti: memoria piena, disco pieno, processore caldo"), True)
N("wid.system.soglia", trad("Avvisa quando la memoria supera"), 85, 60, 98, 1, "%")
N("wid.system.temperatura", trad("Avvisa quando il processore supera"), 88, 70, 100, 1, "°C")
group(trad("Tempo d'uso"))
B("wid.screentime.consigli", trad("Suggerimenti: pause e confronto con ieri"), True)
CH("wid.screentime.pausa", trad("Ricorda una pausa dopo"), 90, [(0, trad("Mai")), (45, trad("45 minuti di fila")), (60, trad("Un'ora di fila")),
   (90, trad("Un'ora e mezza di fila")), (120, trad("Due ore di fila"))])
N("wid.screentime.obiettivo", trad("Limite di ore al giorno (0 = nessuno)"), 0, 0, 16, 1, "h")
group(trad("Batterie"))
B("wid.battery.consigli", trad("Suggerimenti: dispositivo da mettere in carica"), True)
N("wid.battery.soglia", trad("Avvisa sotto il"), 20, 5, 50, 1, "%")
group(trad("Foto"))
B("wid.photos.consigli", trad("Ricordi: foto di questo giorno negli anni passati"), True)
CH("wid.photos.cartella", trad("Foto da mostrare"), "", _cartelle_foto())
N("wid.photos.intervallo", trad("Cambia foto ogni"), 20, 5, 300, 5, "s")
group(trad("Concentrazione"))
B("wid.focus.consigli", trad("Suggerimenti: proponi una sessione quando la giornata è libera"), True)
CH("wid.focus.minuti", trad("Durata della sessione"), 25, [(15, trad("15 minuti")), (25, trad("25 minuti")), (45, trad("45 minuti")),
   (60, trad("Un'ora")), (90, trad("Un'ora e mezza"))])
group(trad("Giochi recenti"))
B("wid.games.consigli", trad("Suggerimenti: proponi di riprendere un gioco lasciato"), True)
group(trad("Note veloci"))
B("wid.notes.consigli", trad("Suggerimenti: una nota con una data diventa un promemoria"), True)
group(trad("Promemoria"))
B("wid.reminders.consigli", trad("Suggerimenti: sposta a domani quelli in ritardo"), True)
group(trad("Musica"))
B("wid.music.consigli", trad("Suggerimenti: volume troppo alto, colore che segue la copertina"), True)
group(trad("Rete"))
B("wid.net.consigli", trad("Suggerimenti: senza connessione, Wi-Fi debole"), True)
group(trad("Conto alla rovescia"))
B("wid.countdown.consigli", trad("Suggerimenti: il giorno prima e il giorno stesso di una tua data"), True)
B("wid.countdown.feste", trad("Conta anche le feste (Natale, Pasqua, Ferragosto…)"), True)


section("Isola", "isola")
group(trad("Schede dell'isola aperta (clic sull'isola)"))
B("isola.schede.calendario", trad("Calendario e impegni"), True)
B("isola.schede.meteo", trad("Meteo (ore e prossimi giorni)"), True)
B("isola.schede.media", trad("Media (musica e video in riproduzione)"), True)
B("isola.schede.scorciatoie", trad("Scorciatoie (copia, incolla, appunti, converti, testo dallo schermo…)"), True)
B("isola.schede.comandi", trad("Comandi rapidi (non disturbare, luminosità, volume, timer… e scrivi un comando)"), True)
group(trad("Cosa mostrare"))
B("isola.show.notifiche", trad("Notifiche"), True)
B("isola.show.musica", trad("Musica in riproduzione"), True)
B("isola.show.musicaPausa", trad("Musica in pausa (aprendo l'isola)"), True)
B("isola.show.timer", trad("Timer"), True)
B("isola.show.download", trad("Download"), True)
B("isola.show.privacy", trad("Microfono, webcam e condivisione schermo"), True)
B("isola.show.volume", trad("Volume"), True)
B("isola.show.appunti", trad("Testo copiato (azioni rapide)"), True)
B("isola.show.spegnimento", trad("Spegnimento programmato"), True)
group(trad("A riposo"))
CH("isola.idle.stile", trad("Cosa mostra"), "oragiorno", [("oragiorno", trad("Ora e giorno (21:00 · mer 16)")),
   ("oradata", trad("Ora e data (21:00 · 16 dic)")), ("ora", trad("Solo l'ora")), ("punto", trad("Solo un puntino"))])
B("isola.idle.secondi", trad("Secondi"), False)
B("isola.idle.meteo", trad("Meteo (icona e temperatura)"), False)
B("isola.idle.impegno", trad("Prossimo impegno di oggi"), False)
B("isola.idle.modalita", trad("Modalità attiva (Gioco, Concentrazione…)"), False)
group(trad("Aspetto dell'isola"))
N("isola.look.opacita", trad("Opacità"), 0.97, 0.5, 1.0, 0.01)
CH("isola.look.bordo", trad("Bordo"), "accento", [("accento", trad("Colore d'accento")), ("chiaro", trad("Chiaro")), ("nessuno", trad("Nessuno"))])
B("isola.look.apriPassando", trad("Si apre passandoci sopra col mouse"), True)


section("Icone", "icone")
group(trad("Icone delle app"))
CH("icone.adatta", trad("Quali icone adattare"), "mancanti", [("mancanti", trad("Solo quelle senza un'icona fatta apposta (prendono il loro colore come tessera)")),
   ("tutte", trad("Tutte le app, nella stessa forma"))])
# le stesse di mochaglass-accent/forme.py (più «originale»)
CH("icone.forma", trad("Forma della tessera"), "squircle", [("squircle", trad("Morbida")), ("quadrato", trad("Quadrato")),
   ("cerchio", trad("Cerchio")), ("biscotto", trad("Biscotto")), ("quadrifoglio", trad("Quadrifoglio")), ("esagono", trad("Esagono")), ("foglia", trad("Foglia")),
   ("goccia", trad("Goccia")), ("arco", trad("Arco")), ("gemma", trad("Gemma")), ("originale", trad("Originale (le icone da adattare usano la forma morbida)"))])
N("icone.raggio", trad("Arrotondamento (solo «Quadrato»)"), 24, 0, 50, 1, "%")


section("Orologio della scrivania", "clock")
group(trad("Modello"))        # gli stessi id di mochaglass-widgets/org.cristiano.mgclock/contents/ui/modelli.js
CH("clock.tipo", trad("Tipo"), "digitale", [("digitale", trad("Digitale")), ("analogico", trad("Analogico"))])
CH("clock.digitale", trad("Modello digitale"), "classico", [("classico", trad("Classico")), ("torre", trad("Torre")), ("schede", trad("Schede")),
   ("capsule", trad("Capsule")), ("riga", trad("Riga")), ("parole", trad("Parole"))])
CH("clock.analogico", trad("Modello analogico"), "vetro", [("vetro", trad("Vetro")), ("numeri", trad("Numeri")), ("anello", trad("Anello")),
   ("petalo", trad("Petalo")), ("punti", trad("Punti")), ("quadrato", trad("Quadrato"))])
B("clock.anima", trad("Anima il cambio dell'ora"), True)
group(trad("Ora"))
F("clock.font", trad("Carattere"), "Inter Display")
CH("clock.weight", trad("Spessore"), 700, WEIGHTS)
N("clock.size", trad("Dimensione (rispetto al widget)"), 1.0, 0.4, 1.6, 0.05, "×")
N("clock.spacing", trad("Spaziatura lettere"), -2.7, -10, 10, 0.1, "%")
CH("clock.format", trad("Formato"), "24", [("24", trad("24 ore")), ("12", trad("12 ore")), ("12ap", trad("12 ore con AM/PM"))])
B("clock.seconds", trad("Secondi"), False)
B("clock.stacked", trad("Ore e minuti uno sopra l'altro"), False)
CH("clock.colorMode", trad("Colore delle ore"), "white", [("white", trad("Bianco")), ("accent", trad("Accento")), ("custom", trad("Scelto"))])
C("clock.color", trad("Colore scelto"), "#ffffff")
CH("clock.minutesMode", trad("Colore dei minuti"), "same", [("same", trad("Come le ore")), ("accent", trad("Accento")), ("custom", trad("Scelto"))])
C("clock.minutesColor", trad("Colore minuti scelto"), "#b4befe")
N("clock.opacity", trad("Opacità"), 1.0, 0.2, 1.0, 0.05)
group(trad("Data"))
B("clock.date.visible", trad("Mostra la data"), True)
CH("clock.date.position", trad("Posizione"), "below", [("below", trad("Sotto l'ora")), ("above", trad("Sopra l'ora"))])
CH("clock.date.format", trad("Formato"), "dddd d MMMM", [("dddd d MMMM", trad("Mercoledì 16 dicembre")), ("ddd d MMM", trad("Mer 16 dic")),
   ("dddd d MMMM yyyy", trad("Mercoledì 16 dicembre 2026")), ("d/M/yyyy", "16/12/2026"), ("dddd", trad("Mercoledì"))])
CH("clock.date.case", trad("Maiuscole"), "capital", [("capital", trad("Iniziale maiuscola")), ("upper", trad("TUTTO MAIUSCOLO")), ("normal", trad("minuscolo"))])
F("clock.date.font", trad("Carattere"), "Inter")
N("clock.date.size", trad("Dimensione (rispetto all'ora)"), 0.19, 0.08, 0.5, 0.01, "×")
CH("clock.date.colorMode", trad("Colore"), "white", [("white", trad("Bianco attenuato")), ("accent", trad("Accento")), ("custom", trad("Scelto"))])
C("clock.date.color", trad("Colore scelto"), "#cdd6f4")
group(trad("Disposizione"))
CH("clock.align", trad("Allineamento"), "left", ALIGN)
group(trad("Effetti"))
B("clock.shadow", trad("Ombra"), True)
N("clock.shadowStrength", trad("Intensità ombra"), 0.45, 0.0, 1.0, 0.05)
B("clock.glow", trad("Bagliore nel colore d'accento"), False)
B("clock.pill", trad("Sfondo di vetro"), False)


# =====================================================================================
def build():
    from essenziali import avanzata
    seen = set()
    for p in PARAMS:
        assert p["id"] not in seen, trad("id doppio: ") + p["id"]
        seen.add(p["id"])
        p["adv"] = avanzata(p["id"])
    return PARAMS


if __name__ == "__main__":
    import json, sys
    json.dump({"params": build()}, sys.stdout, ensure_ascii=False, indent=1)
