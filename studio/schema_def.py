import os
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


WEIGHTS = [(100, "Sottile"), (200, "Extra leggero"), (300, "Leggero"), (400, "Normale"), (500, "Medio"),
           (600, "Semi grassetto"), (700, "Grassetto"), (800, "Extra grassetto"), (900, "Nero")]
ALIGN = [("left", "Sinistra"), ("center", "Centro"), ("right", "Destra")]
HIDING = [("none", "Sempre visibile"), ("autohide", "Nascondi automaticamente"),
          ("dodgewindows", "Evita le finestre"), ("windowsgobelow", "Le finestre vanno sotto")]
GRAD_DIR = [("down", "Dall'alto in basso"), ("up", "Dal basso in alto"), ("right", "Da sinistra a destra"),
            ("left", "Da destra a sinistra"), ("diag", "Diagonale")]

# =====================================================================================
section("Generale", "accent")
group("Accento")
CH("accent.mode", "Origine dell'accento", "auto", [("auto", "Automatico dagli sfondi"),
   ("tuned", "Automatico, corretto a mano"), ("fixed", "Colore fisso")])
C("accent.color", "Colore fisso", "#80d7f0")
N("accent.hue", "Spostamento tonalità (corretto)", 0, -180, 180, 1, "°")
N("accent.saturation", "Saturazione (corretto)", 1.0, 0.3, 1.6, 0.05, "×")
N("accent.lightness", "Luminosità", 0.72, 0.45, 0.88, 0.01)
B("accent.icons", "Cartelle color accento", True)
B("accent.cursor", "Cursore color accento", True)
B("accent.apps", "Konsole e Firefox seguono l'accento", True)

section("Generale", "palette")
group("Palette (colori di base)")
C("palette.base", "Sfondo viste", "#1e1e2e")
C("palette.mantle", "Sfondo alternato", "#181825")
C("palette.window", "Sfondo finestre", "#181825")
C("palette.crust", "Sfondo più scuro", "#11111b")
C("palette.header", "Intestazioni", "#181825")
C("palette.button", "Pulsanti", "#313244")
C("palette.tooltip", "Suggerimenti", "#1e1e2e")
C("palette.text", "Testo", "#cdd6f4")
C("palette.subtext", "Testo secondario", "#a6adc8")
C("palette.link", "Collegamenti", "#b4befe")
C("palette.negative", "Errori", "#f38ba8")
C("palette.positive", "Conferme", "#a6e3a1")
C("palette.neutral", "Avvisi", "#f9e2af")

section("Generale", "wall")
group("Sfondi")
B("wall.rotate", "Sfondi a rotazione", True)
N("wall.minutes", "Cambia ogni", 60, 1, 1440, 1, "min")
T("wall.folder", "Cartella degli sfondi", "~/Immagini/Sfondi")

# =====================================================================================
section("Schermata di blocco", "lock")
group("Orologio")
B("lock.clock.visible", "Mostra l'orologio", True)
F("lock.clock.font", "Carattere", "Inter Display")
CH("lock.clock.weight", "Spessore", 800, WEIGHTS)
N("lock.clock.size", "Dimensione", 196, 60, 360, 1, "px")
N("lock.clock.spacing", "Spaziatura lettere", -7, -20, 30, 1, "px")
B("lock.clock.tabular", "Cifre a larghezza fissa", True)
CH("lock.clock.format", "Formato", "24", [("24", "24 ore"), ("12", "12 ore"), ("12ap", "12 ore con AM/PM")])
B("lock.clock.italic", "Corsivo", False)
C("lock.clock.hoursColor", "Colore ore", "#cdd6f4")
CH("lock.clock.minutesMode", "Colore minuti", "gradient", [("same", "Come le ore"), ("accent", "Accento"),
   ("custom", "Colore scelto"), ("gradient", "Sfumatura")])
C("lock.clock.minutesColor", "Colore minuti scelto", "#cdd6f4")
B("lock.clock.gradientHours", "Sfumatura anche sulle ore", False)
CH("lock.clock.gradientDir", "Direzione sfumatura", "down", GRAD_DIR)
C("lock.clock.gradientFrom", "Sfumatura: colore iniziale", "#cdd6f4")
CH("lock.clock.gradientToMode", "Sfumatura: colore finale", "accent", [("accent", "Accento"), ("custom", "Scelto")])
C("lock.clock.gradientTo", "Sfumatura: colore finale scelto", "#80d7f0")
N("lock.clock.gradientStart", "Sfumatura: inizio", 0.15, 0.0, 1.0, 0.05)
N("lock.clock.gradientEnd", "Sfumatura: fine", 0.9, 0.0, 1.0, 0.05)
N("lock.clock.opacity", "Opacità", 1.0, 0.1, 1.0, 0.05)

group("Separatore dell'orologio")
CH("lock.sep.style", "Stile", "dots", [("dots", "Pallini"), ("colon", "Due punti"), ("bar", "Barretta"),
   ("dot", "Punto singolo"), ("none", "Nessuno")])
CH("lock.sep.colorMode", "Colore", "accent", [("accent", "Accento"), ("hours", "Come le ore"), ("custom", "Scelto")])
C("lock.sep.color", "Colore scelto", "#80d7f0")
N("lock.sep.size", "Dimensione pallini", 20, 4, 60, 1, "px")
N("lock.sep.gap", "Distanza tra i pallini", 40, 0, 120, 1, "px")
N("lock.sep.margin", "Spazio ai lati", 12, 0, 80, 1, "px")
N("lock.sep.offset", "Spostamento verticale", 6, -60, 60, 1, "px")
CH("lock.sep.blink", "Animazione", "pulse", [("pulse", "Pulsa ogni secondo"), ("blink", "Lampeggia"),
   ("breathe", "Respiro lento"), ("none", "Ferma")])
N("lock.sep.dim", "Opacità minima", 0.55, 0.0, 1.0, 0.05)

group("Effetti dell'orologio")
B("lock.clock.shadow", "Ombra", True)
C("lock.clock.shadowColor", "Colore ombra", "#b3000000")
N("lock.clock.shadowRadius", "Morbidezza ombra", 7, 0, 40, 1, "px")
N("lock.clock.shadowY", "Spostamento ombra", 1, -20, 20, 1, "px")
B("lock.clock.glow", "Bagliore", False)
CH("lock.clock.glowColorMode", "Colore bagliore", "accent", [("accent", "Accento"), ("custom", "Scelto")])
C("lock.clock.glowColor", "Colore bagliore scelto", "#80d7f0")
N("lock.clock.glowRadius", "Ampiezza bagliore", 24, 2, 64, 1, "px")
N("lock.clock.glowStrength", "Intensità bagliore", 0.5, 0.05, 1.0, 0.05)
CH("lock.clock.anim", "Animazione dell'orologio", "none", [("none", "Nessuna"), ("breathe", "Respiro"),
   ("float", "Galleggia")])
CH("lock.clock.enterFx", "Entrata dell'orologio", "none", [("none", "Nessuna"), ("fade", "Dissolvenza"),
   ("slide", "Scivola dal basso"), ("zoom", "Zoom"), ("blur", "Dal sfocato")])

group("Posizione dell'orologio")
CH("lock.clock.anchor", "Posizione", "auto", [("auto", "Sopra l'utente (standard)"), ("top", "In alto"),
   ("center", "Al centro"), ("bottom", "In basso")])
CH("lock.clock.align", "Allineamento", "center", ALIGN)
N("lock.clock.offsetX", "Spostamento orizzontale", 0, -1200, 1200, 1, "px")
N("lock.clock.offsetY", "Spostamento verticale", 0, -700, 700, 1, "px")
N("lock.clock.margin", "Margine dai bordi", 80, 0, 400, 1, "px")
N("lock.clock.awakeScale", "Scala al risveglio", 1.0, 0.5, 1.2, 0.05, "×")

group("Data")
B("lock.date.visible", "Mostra la data", True)
CH("lock.date.position", "Posizione", "above", [("above", "Sopra l'ora"), ("below", "Sotto l'ora")])
CH("lock.date.format", "Formato", "dddd d MMMM", [("dddd d MMMM", "domenica 6 dicembre"),
   ("ddd d MMM", "dom 6 dic"), ("dddd d MMMM yyyy", "domenica 6 dicembre 2026"), ("d/M/yyyy", "6/12/2026"),
   ("dddd", "domenica"), ("d MMMM", "6 dicembre")])
CH("lock.date.case", "Maiuscole", "upper", [("upper", "TUTTO MAIUSCOLO"), ("normal", "Normale"),
   ("capital", "Iniziale maiuscola")])
F("lock.date.font", "Carattere", "Inter")
CH("lock.date.weight", "Spessore", 600, WEIGHTS)
N("lock.date.size", "Dimensione", 15, 8, 60, 1, "px")
N("lock.date.spacing", "Spaziatura lettere", 4, -2, 20, 0.5, "px")
CH("lock.date.colorMode", "Colore", "accent", [("accent", "Accento"), ("text", "Come le ore"), ("custom", "Scelto")])
C("lock.date.color", "Colore scelto", "#b4befe")
N("lock.date.gap", "Distanza dall'ora", -4, -60, 80, 1, "px")
B("lock.date.pill", "Pillola di vetro", True)
C("lock.date.pillColor", "Colore pillola", "#6b12121c")
N("lock.date.pillRadius", "Arrotondamento pillola", 19, 0, 30, 1, "px")
N("lock.date.pillPadX", "Imbottitura orizzontale", 20, 0, 60, 1, "px")
N("lock.date.pillHeight", "Altezza pillola", 38, 20, 80, 1, "px")
N("lock.date.pillBorder", "Bordo pillola", 1, 0, 4, 1, "px")
C("lock.date.pillBorderColor", "Colore bordo", "#1affffff")
B("lock.date.underline", "Filo d'accento sotto", True)
N("lock.date.underlineWidth", "Lunghezza filo", 0.32, 0.05, 1.0, 0.01, "×")

group("Barra dei secondi")
CH("lock.sec.style", "Stile", "bar", [("bar", "Barra"), ("dots", "Puntini (12)"),
   ("text", "Numero"), ("none", "Nascosti")])
N("lock.sec.width", "Lunghezza", 260, 40, 900, 1, "px")
N("lock.sec.thickness", "Spessore", 4, 1, 16, 1, "px")
N("lock.sec.gap", "Distanza dall'ora", -10, -60, 80, 1, "px")
CH("lock.sec.colorMode", "Colore", "accent", [("accent", "Accento"), ("text", "Testo"), ("custom", "Scelto")])
C("lock.sec.color", "Colore scelto", "#80d7f0")
N("lock.sec.track", "Opacità binario", 0.12, 0.0, 0.6, 0.01)
B("lock.sec.smooth", "Movimento fluido", True)

group("Avatar e nome")
B("lock.avatar.visible", "Mostra avatar e nome", True)
N("lock.avatar.size", "Dimensione avatar", 112, 48, 260, 1, "px")
N("lock.avatar.nameSize", "Dimensione nome (0 = automatica)", 0, 0, 40, 1, "pt")

group("Campo password")
N("lock.pw.width", "Larghezza minima (0 = automatica)", 0, 0, 800, 10, "px")
N("lock.pw.height", "Altezza", 48, 30, 80, 1, "px")
N("lock.pw.radius", "Arrotondamento", 24, 0, 40, 1, "px")
C("lock.pw.bg", "Colore vetro", "#7a12121c")
C("lock.pw.bgFocus", "Colore vetro attivo", "#9e12121c")
N("lock.pw.border", "Bordo", 1, 0, 4, 1, "px")
C("lock.pw.borderColor", "Colore bordo", "#1fffffff")
N("lock.pw.focusBorder", "Bordo attivo", 2, 0, 5, 1, "px")
CH("lock.pw.focusMode", "Colore bordo attivo", "accent", [("accent", "Accento"), ("custom", "Scelto")])
C("lock.pw.focusColor", "Colore bordo attivo scelto", "#80d7f0")
C("lock.pw.text", "Colore testo", "#cdd6f4")
N("lock.pw.textSize", "Dimensione testo (0 = automatica)", 0, 0, 30, 1, "pt")
N("lock.pw.padX", "Imbottitura", 22, 4, 60, 1, "px")
T("lock.pw.placeholder", "Testo segnaposto", "Password")

group("Pulsante di sblocco")
B("lock.btn.visible", "Mostra il pulsante", True)
CH("lock.btn.shape", "Forma", "circle", [("circle", "Cerchio"), ("rounded", "Quadrato arrotondato"), ("square", "Quadrato")])
CH("lock.btn.colorMode", "Colore", "accent", [("accent", "Accento"), ("glass", "Vetro"), ("custom", "Scelto")])
C("lock.btn.color", "Colore scelto", "#80d7f0")
C("lock.btn.icon", "Colore icona", "#11111b")
N("lock.btn.iconSize", "Dimensione icona", 22, 12, 40, 1, "px")
N("lock.btn.gap", "Distanza dal campo", 10, 0, 40, 1, "px")

group("Azioni e barra in basso")
B("lock.actions.visible", "Sospendi / Cambia utente", True)
B("lock.footer.visible", "Barra in basso (tastiera, batteria)", True)

group("Sfondo e aurora")
B("lock.aurora.visible", "Sfondo animato", True)
CH("lock.aurora.style", "Tipo di sfondo animato", "aurora", [("aurora", "Aurora"), ("bokeh", "Bokeh (luci sfocate)"),
   ("stars", "Stelle cadenti"), ("waves", "Onde di luce")])
N("lock.aurora.idle", "Intensità a riposo", 1.0, 0.0, 1.0, 0.05)
N("lock.aurora.awake", "Intensità al risveglio", 0.85, 0.0, 1.0, 0.05)
N("lock.aurora.blob", "Intensità aloni", 0.30, 0.0, 0.8, 0.01)
N("lock.aurora.size", "Grandezza aloni", 1.0, 0.4, 2.0, 0.05, "×")
N("lock.aurora.speed", "Velocità", 1.0, 0.1, 4.0, 0.1, "×")
N("lock.aurora.tint", "Velo scuro", 0.35, 0.0, 0.9, 0.01)
C("lock.aurora.c1", "Colore 1", "#cba6f7")
C("lock.aurora.c2", "Colore 2", "#89b4fa")
C("lock.aurora.c3", "Colore 3", "#94e2d5")
C("lock.aurora.c4", "Colore 4", "#f5c2e7")
C("lock.aurora.c5", "Colore 5", "#b4befe")
B("lock.aurora.useAccent", "Usa l'accento come colore 1", False)
B("lock.particles.visible", "Particelle", True)
N("lock.particles.count", "Numero particelle", 60, 0, 300, 1)
N("lock.particles.size", "Dimensione particelle", 1.0, 0.3, 4.0, 0.1, "×")
N("lock.particles.opacity", "Luminosità particelle", 0.75, 0.05, 1.0, 0.05)
N("lock.particles.speed", "Velocità particelle", 1.0, 0.2, 4.0, 0.1, "×")
N("lock.bg.dim", "Oscura lo sfondo", 0.0, 0.0, 0.9, 0.01)

group("Schermata Spegni / Riavvia")
B("logout.useLockClock", "Orologio uguale alla schermata di blocco", False)
N("logout.clockSize", "Dimensione orologio", 112, 40, 260, 1, "px")
CH("logout.clockWeight", "Spessore orologio", 100, WEIGHTS)
N("logout.aurora", "Intensità aurora", 0.6, 0.0, 1.0, 0.05)
N("logout.dim", "Velo scuro", 0.42, 0.0, 0.9, 0.01)
N("logout.avatar", "Dimensione avatar", 40, 0, 120, 1, "px")

# =====================================================================================
section("Pannelli e dock", "panels")
group("Pannelli in alto")
N("top.height", "Altezza", 36, 20, 80, 1, "px")
B("top.floating", "Flottanti", True)
CH("top.hiding", "Visibilità", "dodgewindows", HIDING)
group("Vetro dei pannelli in alto")
CH("top.bgMode", "Riempimento", "custom", [("system", "Colore del tema"), ("custom", "Colore scelto"),
   ("gradient", "Sfumatura"), ("accent", "Accento"), ("none", "Trasparente")])
C("top.bgColor", "Colore scelto", "#06060a")
N("top.bgAlpha", "Opacità del vetro", 0.42, 0.0, 1.0, 0.01)
C("top.gradFrom", "Sfumatura: colore 1", "#1e1e2e")
C("top.gradTo", "Sfumatura: colore 2", "#313244")
CH("top.gradDir", "Sfumatura: direzione", 0, [(0, "Orizzontale"), (1, "Verticale")])
B("top.blur", "Sfocatura dietro", False)
N("top.radius", "Arrotondamento", 18, 0, 40, 1, "px")
N("top.border", "Bordo", 1, 0, 6, 1, "px")
CH("top.borderMode", "Colore bordo", "accent", [("custom", "Scelto"), ("accent", "Accento")])
C("top.borderColor", "Colore bordo scelto", "#ffffff")
N("top.borderAlpha", "Opacità bordo", 0.35, 0.0, 1.0, 0.01)
B("top.shadow", "Ombra", False)
C("top.shadowColor", "Colore ombra", "#000000")
N("top.shadowSize", "Ampiezza ombra", 8, 0, 40, 1, "px")
N("top.shadowY", "Spostamento ombra", 2, -20, 20, 1, "px")
B("top.glow", "Bagliore colorato attorno", False)
CH("top.glowMode", "Colore del bagliore", "accent", [("accent", "Accento"), ("custom", "Scelto")])
C("top.glowColor", "Colore del bagliore scelto", "#cba6f7")
N("top.glowSize", "Ampiezza bagliore", 12, 2, 40, 1, "px")
N("top.glowAlpha", "Intensità bagliore", 0.6, 0.1, 1.0, 0.05)
B("top.islands", "Isole: sfondo separato per ogni widget", False)
N("top.islandRadius", "Arrotondamento isole", 10, 0, 30, 1, "px")
N("top.islandAlpha", "Opacità isole", 0.08, 0.02, 0.5, 0.01)
N("top.margin", "Margine esterno", 0, 0, 30, 1, "px")
N("top.paddingX", "Spazio interno ai lati", 0, 0, 40, 1, "px")
N("top.paddingY", "Spazio interno sopra e sotto", 0, 0, 30, 1, "px")
B("top.fgCustom", "Colore testo e icone personalizzato", False)
CH("top.fgMode", "Colore testo e icone", "accent", [("accent", "Accento"), ("custom", "Scelto")])
C("top.fgColor", "Colore testo scelto", "#cdd6f4")

group("Dock")
N("dock.height", "Altezza", 76, 32, 140, 1, "px")
B("dock.floating", "Flottante", True)
CH("dock.hiding", "Visibilità", "dodgewindows", HIDING)
CH("dock.align", "Allineamento", "center", ALIGN)
group("Vetro del dock")
CH("dock.bgMode", "Riempimento", "system", [("system", "Colore del tema"), ("custom", "Colore scelto"),
   ("gradient", "Sfumatura"), ("accent", "Accento"), ("none", "Trasparente")])
C("dock.bgColor", "Colore scelto", "#1e1e2e")
N("dock.bgAlpha", "Opacità del vetro", 0.42, 0.0, 1.0, 0.01)
C("dock.gradFrom", "Sfumatura: colore 1", "#1e1e2e")
C("dock.gradTo", "Sfumatura: colore 2", "#313244")
CH("dock.gradDir", "Sfumatura: direzione", 0, [(0, "Orizzontale"), (1, "Verticale")])
B("dock.blur", "Sfocatura dietro", True)
N("dock.radius", "Arrotondamento", 23, 0, 60, 1, "px")
N("dock.border", "Bordo", 1, 0, 6, 1, "px")
CH("dock.borderMode", "Colore bordo", "custom", [("custom", "Scelto"), ("accent", "Accento")])
C("dock.borderColor", "Colore bordo scelto", "#ffffff")
N("dock.borderAlpha", "Opacità bordo", 0.1, 0.0, 1.0, 0.01)
B("dock.shadow", "Ombra", False)
C("dock.shadowColor", "Colore ombra", "#000000")
N("dock.shadowSize", "Ampiezza ombra", 8, 0, 40, 1, "px")
N("dock.shadowY", "Spostamento ombra", 2, -20, 20, 1, "px")
B("dock.glow", "Bagliore colorato attorno", False)
CH("dock.glowMode", "Colore del bagliore", "accent", [("accent", "Accento"), ("custom", "Scelto")])
C("dock.glowColor", "Colore del bagliore scelto", "#cba6f7")
N("dock.glowSize", "Ampiezza bagliore", 12, 2, 40, 1, "px")
N("dock.glowAlpha", "Intensità bagliore", 0.6, 0.1, 1.0, 0.05)
N("dock.margin", "Margine esterno", 0, 0, 30, 1, "px")
N("dock.paddingX", "Spazio interno ai lati", 8, 0, 40, 1, "px")
N("dock.paddingY", "Spazio interno sopra e sotto", 0, 0, 30, 1, "px")

section("Pannelli e dock", "dock")
group("Icone del dock")
N("dock.iconSizePx", "Dimensione icone", 56, 16, 128, 1, "px")
N("dock.iconSpacing", "Spaziatura icone", 1, 0, 10, 1)
N("dock.taskSpacingSize", "Spazio tra le app", 0, 0, 20, 1)
B("dock.taskHoverEffect", "Effetto al passaggio", True)
CH("dock.taskHoverEffectStyle", "Stile effetto", 0, [(0, "Semplice"), (1, "Parabolico")])
N("dock.iconZoomFactor", "Ingrandimento", 18, 0, 64, 1, "px")
N("dock.iconZoomDuration", "Durata ingrandimento", 160, 0, 800, 10, "ms")
B("dock.clipIconToShape", "Ritaglia le icone", False)
N("dock.iconClipRadius", "Arrotondamento ritaglio", 50, 0, 50, 1, "%")
B("dock.clipIconBackgroundEnabled", "Sfondo dietro le icone", False)
C("dock.clipIconBackgroundColor", "Colore sfondo icone", "#000000")
N("dock.clipIconBackgroundOpacity", "Opacità sfondo icone", 20, 0, 100, 1, "%")
B("dock.cursorGlow", "Bagliore che segue il cursore", False)
B("dock.smokeExplosionOnClose", "Fumo alla chiusura", False)
group("Indicatori del dock")
B("dock.indicatorsEnabled", "Mostra indicatori", True)
CH("dock.indicatorLook", "Stile indicatori", "custom", [("custom", "Come regolato qui sotto"), ("dots", "Puntini"),
   ("dash", "Trattini"), ("pill", "Pillole larghe"), ("line", "Linea sottile")])
B("dock.indicatorDesaturate", "App ridotte a icona: indicatore grigio", False)
CH("dock.indicatorStyle", "Stile", 1, [(0, "Linea"), (1, "Trattini")])
CH("dock.indicatorColor", "Colore", "accent", [("accent", "Accento"), ("dominant", "Colore dell'icona"), ("custom", "Scelto")])
C("dock.indicatorCustomColor", "Colore scelto", "#ffffff")
N("dock.indicatorSize", "Spessore", 5, 1, 20, 1, "px")
N("dock.indicatorLength", "Lunghezza", 5, 1, 60, 1, "px")
N("dock.indicatorActiveSize", "Spessore app attiva", 5, 1, 20, 1, "px")
N("dock.indicatorActiveLength", "Lunghezza app attiva", 20, 1, 80, 1, "px")
N("dock.indicatorHoverSize", "Spessore al passaggio", 5, 1, 20, 1, "px")
N("dock.indicatorHoverLength", "Lunghezza al passaggio", 12, 1, 80, 1, "px")
N("dock.indicatorRadius", "Arrotondamento", 100, 0, 100, 1, "%")
N("dock.indicatorEdgeOffset", "Distanza dal bordo", 2, 0, 20, 1, "px")
N("dock.indicatorMaxLimit", "Massimo per gruppo", 3, 1, 10, 1)
B("dock.indicatorsAnimated", "Animati", True)
B("dock.indicatorDimInactive", "Attenua inattivi", False)
N("dock.indicatorInactiveOpacity", "Opacità inattivi", 90, 0, 100, 1, "%")
B("dock.indicatorShowPlus", "Mostra + per i gruppi", False)
CH("dock.indicatorLocation", "Lato", 0, [(0, "In basso"), (1, "A sinistra"), (2, "A destra"), (3, "In alto")])
group("Badge e anteprime del dock")
B("dock.showBadges", "Badge di notifica", True)
CH("dock.badgeColorMode", "Colore badge", 0, [(0, "Automatico"), (1, "Accento"), (2, "Scelto")])
C("dock.badgeCustomColor", "Colore badge scelto", "#ff3b30")
B("dock.showToolTips", "Anteprime delle finestre", True)
B("dock.showLivePreview", "Anteprime dal vivo", True)
N("dock.previewSize", "Dimensione anteprime", 48, 16, 96, 1)
B("dock.indicateAudioStreams", "Indica le app che suonano", True)

# =====================================================================================
section("Impostazioni rapide", "qt")
group("Pannello")
N("qt.width", "Larghezza", 420, 300, 640, 2, "px")
N("qt.margin", "Margine interno", 16, 4, 40, 1, "px")
N("qt.spacing", "Spazio tra le sezioni", 14, 2, 40, 1, "px")
N("qt.titleScale", "Dimensione dell'ora", 1.15, 0.8, 2.0, 0.05, "×")
B("qt.showTitle", "Mostra ora e data", True)
N("qt.anim", "Durata animazioni", 160, 0, 600, 10, "ms")
group("Riquadri")
N("qt.columns", "Colonne", 2, 1, 4, 1)
N("qt.tileHeight", "Altezza riquadri", 68, 40, 110, 1, "px")
N("qt.tileGap", "Spazio tra i riquadri", 10, 0, 30, 1, "px")
N("qt.tileRadius", "Arrotondamento riquadri", 22, 0, 40, 1, "px")
N("qt.iconCircle", "Riquadro dell'icona", 40, 0, 60, 1, "px")
N("qt.iconSize", "Dimensione icone", 20, 12, 36, 1, "px")
N("qt.glass", "Opacità vetro", 0.07, 0.0, 0.5, 0.01)
N("qt.hover", "Opacità al passaggio", 0.13, 0.0, 0.6, 0.01)
N("qt.border", "Opacità bordo", 0.08, 0.0, 0.6, 0.01)
N("qt.subtitle", "Opacità sottotitolo", 0.72, 0.2, 1.0, 0.02)
B("qt.showSubtitle", "Mostra il sottotitolo", True)
group("Colori")
B("qt.useSystemAccent", "Usa l'accento di sistema", True)
C("qt.accentColor", "Accento personale", "#80d7f0")
C("qt.accentFg", "Testo sui riquadri accesi", "#1e1e2e")
CH("qt.activeStyle", "Riquadri accesi", "fill", [("fill", "Pieni d'accento"), ("tint", "Velati d'accento"),
   ("outline", "Solo bordo d'accento"), ("gradient", "Sfumatura d'accento"), ("glow", "Bagliore d'accento")])
group("Effetti")
CH("qt.openFx", "Apertura del pannello", "isola", [('isola', "Come l'isola"), ('none', 'Standard di Plasma'), ('fade', 'Dissolvenza'), ('zoom', 'Zoom'), ('slide', "Scivola dall'alto"), ('bounce', 'Zoom con rimbalzo')])
CH("qt.hoverFx", "Passaggio del mouse", "lighten", [('none', 'Nessuno'), ('lighten', 'Schiarisci'), ('lift', 'Solleva'), ('grow', 'Ingrandisci'), ('glow', "Bagliore d'accento")])
CH("qt.clickFx", "Clic", "none", [('none', 'Nessuno'), ('pulse', 'Pulsazione'), ('ripple', 'Onda')])
group("Schede e pulsanti")
N("qt.cardRadius", "Arrotondamento schede", 24, 0, 40, 1, "px")
N("qt.cardGlass", "Opacità schede", 0.05, 0.0, 0.5, 0.01)
N("qt.sliderHeight", "Altezza dei cursori", 46, 32, 64, 1, "px")
N("qt.actionSize", "Pulsanti in basso", 48, 28, 64, 1, "px")
N("qt.actionRadius", "Arrotondamento pulsanti", 16, 0, 32, 1, "px")
N("qt.compactSpacing", "Spazio icone nel pannello", 8, 0, 40, 1, "px")
group("Elementi visibili")
B("qt.showWifi", "Wi‑Fi", True)
B("qt.showBluetooth", "Bluetooth", True)
B("qt.showDnd", "Non disturbare", True)
B("qt.showNight", "Luce notturna", True)
B("qt.showDay", "Giornata (vetro e luminosità)", True)
B("qt.showModes", "Modalità", True)
B("qt.showVpn", "VPN", True)
B("qt.showProfile", "Profilo energetico", True)
B("qt.showCaffeine", "Caffeina", True)
B("qt.showMic", "Microfono", True)
B("qt.showPause", "Acqua e pause", True)
B("qt.showVolume", "Volume", True)
B("qt.showBrightness", "Luminosità", True)
B("qt.showPhone", "Telefono", True)
B("qt.showActions", "Pulsanti azione", True)

section("Menu e Hover", "menu")
group("Menu applicazioni")
N("menu.width", "Larghezza", 640, 420, 1000, 10, "px")
N("menu.height", "Altezza", 700, 420, 1100, 10, "px")
N("menu.columns", "Colonne", 6, 3, 10, 1)
N("menu.cellHeight", "Altezza celle", 108, 72, 160, 1, "px")
N("menu.iconSize", "Dimensione icone", 48, 24, 96, 1, "px")
N("menu.tileRadius", "Arrotondamento celle", 16, 0, 40, 1, "px")
N("menu.hover", "Opacità al passaggio", 0.09, 0.0, 0.4, 0.01)
N("menu.searchHeight", "Altezza ricerca", 48, 32, 72, 1, "px")
N("menu.searchRadius", "Arrotondamento ricerca", 24, 0, 36, 1, "px")
N("menu.glass", "Opacità vetro dei campi", 0.07, 0.0, 0.4, 0.01)
N("menu.anim", "Durata animazioni", 220, 0, 800, 10, "ms")
N("menu.buttonSize", "Pulsanti accensione", 38, 26, 60, 1, "px")
group("Effetti del menu")
CH("menu.openFx", "Apertura", "isola", [('isola', "Come l'isola"), ('none', 'Nessuna'), ('fade', 'Dissolvenza'), ('zoom', 'Zoom'), ('slide', "Scivola dall'alto"), ('bounce', 'Zoom con rimbalzo')])
CH("menu.hoverFx", "Passaggio del mouse", "lighten", [('none', 'Nessuno'), ('lighten', 'Schiarisci'), ('lift', 'Solleva'), ('grow', 'Ingrandisci'), ('glow', "Bagliore d'accento")])
CH("menu.clickFx", "Clic", "none", [('none', 'Nessuno'), ('pulse', 'Pulsazione'), ('ripple', 'Onda')])
CH("menu.selStyle", "Elemento evidenziato", "fill", [('fill', 'Riempimento'), ('outline', "Contorno d'accento"), ('glow', "Bagliore d'accento"), ('bar', "Barra laterale d'accento")])
section("Menu e Hover", "spot")
group("Hover")
N("spot.width", "Larghezza", 680, 400, 1200, 10, "px")
N("spot.fieldHeight", "Altezza campo", 64, 40, 100, 1, "px")
N("spot.fontSize", "Dimensione testo", 20, 10, 36, 1, "pt")
N("spot.rowHeight", "Altezza risultati (0 = automatica)", 0, 0, 100, 1, "px")
N("spot.iconSize", "Icone risultati", 38, 16, 64, 1, "px")
N("spot.radius", "Arrotondamento selezione", 16, 0, 32, 1, "px")
N("spot.selAlpha", "Opacità selezione", 0.2, 0.0, 0.8, 0.01)
N("spot.anim", "Durata animazione", 260, 0, 800, 10, "ms")
group("Effetti di Hover")
CH("spot.openFx", "Apertura", "bounce", [('none', 'Nessuna'), ('fade', 'Dissolvenza'), ('zoom', 'Zoom'), ('slide', "Scivola dall'alto"), ('bounce', 'Zoom con rimbalzo')])
CH("spot.selStyle", "Risultato scelto", "fill", [('fill', 'Riempimento'), ('outline', "Contorno d'accento"), ('glow', "Bagliore d'accento"), ('bar', "Barra laterale d'accento")])

# =====================================================================================
section("Tema e finestre", "theme")
group("Popup e menu di Plasma")
N("theme.dialogRadius", "Arrotondamento popup", 14, 0, 32, 1, "px")
N("theme.dialogOpacity", "Opacità popup", 0.8, 0.2, 1.0, 0.01)
N("theme.dialogBorder", "Opacità bordo popup", 0.1, 0.0, 0.6, 0.01)
N("theme.shadow", "Intensità ombra popup", 0.38, 0.0, 0.9, 0.01)
N("theme.widgetOpacity", "Opacità sfondo widget", 0.72, 0.2, 1.0, 0.01)
N("theme.tooltipOpacity", "Opacità suggerimenti", 0.88, 0.2, 1.0, 0.01)
N("theme.fieldRadius", "Arrotondamento campi", 14, 0, 24, 1, "px")
N("theme.fieldOpacity", "Opacità campi", 0.07, 0.0, 0.5, 0.01)
N("theme.selRadius", "Arrotondamento selezioni", 12, 0, 24, 1, "px")
N("theme.selOpacity", "Opacità selezioni", 0.38, 0.05, 1.0, 0.01)
N("theme.sliderThickness", "Spessore barre e cursori", 5, 2, 12, 1, "px")
N("theme.contrast", "Saturazione dietro i popup", 1.2, 0.5, 2.5, 0.05)

section("Tema e finestre", "kwin")
group("Sfocatura ed effetti")
B("kwin.blur", "Sfocatura", True)
N("kwin.blurStrength", "Forza sfocatura", 12, 1, 15, 1)
N("kwin.noise", "Grana del vetro", 5, 0, 14, 1)
N("kwin.blurSaturation", "Saturazione del vetro", 120, 50, 200, 5, "%")
B("kwin.contrast", "Contrasto dietro i pannelli", True)
N("kwin.animSpeed", "Lentezza animazioni (0 = nessuna)", 1.25, 0.0, 4.0, 0.05, "×")
CH("kwin.openEffect", "Apertura finestre", "scale", [("scale", "Dal punto del clic (Mocha OS)"), ("glide", "Planata"),
   ("fade", "Dissolvenza"), ("none", "Nessuno")])
CH("kwin.minimizeEffect", "Riduzione a icona", "magiclamp", [("magiclamp", "Lampada magica"),
   ("squash", "Schiaccia"), ("none", "Nessuno")])
CH("kwin.desktopEffect", "Cambio desktop", "slide", [("slide", "Scorrimento"), ("fadedesktop", "Dissolvenza"),
   ("cube", "Cubo"), ("none", "Nessuno")])
B("kwin.wobbly", "Finestre gommose", False)
CH("kwin.closeFx", "Chiusura finestre", "same", [("same", "Come l'apertura"), ("fallapart", "A pezzi")])
B("kwin.moveTranslucency", "Finestre trasparenti mentre le sposti", False)
N("kwin.moveOpacity", "Opacità durante lo spostamento", 75, 20, 100, 5, "%")
B("kwin.dimInactive", "Oscura finestre inattive", False)
N("kwin.dimStrength", "Quanto oscurare", 20, 5, 60, 1, "%")
B("kwin.dimScreen", "Oscura per le richieste di amministratore", True)
group("Bordi delle finestre")
N("kwin.cornerRadius", "Arrotondamento angoli", 10, 0, 24, 1, "px")
CH("kwin.shadowSize", "Ombra finestre", "ShadowLarge", [("ShadowNone", "Nessuna"), ("ShadowSmall", "Piccola"),
   ("ShadowMedium", "Media"), ("ShadowLarge", "Grande"), ("ShadowVeryLarge", "Molto grande")])
N("kwin.shadowStrength", "Intensità ombra finestre", 90, 0, 255, 5)
CH("kwin.buttonSize", "Pulsanti barra del titolo", "ButtonLarge", [("ButtonTiny", "Minuscoli"), ("ButtonSmall", "Piccoli"),
   ("ButtonDefault", "Normali"), ("ButtonLarge", "Grandi"), ("ButtonVeryLarge", "Molto grandi")])
CH("kwin.titleAlign", "Titolo", "AlignCenterFullWidth", [("AlignLeft", "A sinistra"), ("AlignCenter", "Centrato"),
   ("AlignCenterFullWidth", "Centrato sulla finestra"), ("AlignRight", "A destra")])
B("kwin.blurTitle", "Barra del titolo trasparente sfocata", True)
CH("kwin.borderSize", "Bordi", "None", [("None", "Nessuno"), ("NoSides", "Senza lati"), ("Tiny", "Sottilissimi"),
   ("Normal", "Normali"), ("Large", "Grandi")])
group("Trasparenze delle app")
N("kwin.menuOpacity", "Menu", 80, 30, 100, 1, "%")
N("kwin.menuBarOpacity", "Barra dei menu", 74, 30, 100, 1, "%")
N("kwin.toolBarOpacity", "Barre degli strumenti", 74, 30, 100, 1, "%")
N("kwin.tabBarOpacity", "Schede", 74, 30, 100, 1, "%")
N("kwin.sidebarOpacity", "Barra laterale di Dolphin", 74, 30, 100, 1, "%")
B("kwin.transparentDolphin", "Vista di Dolphin trasparente", False)
group("Alt+Tab")
B("kwin.tabboxHighlight", "Evidenzia la finestra scelta", True)
group("Angoli attivi (spingi il puntatore in un angolo dello schermo)")
ANGOLO = [("none", "Niente"), ("overview", "Tutte le finestre"), ("grid", "I desktop"), ("desktop", "Mostra la scrivania"),
          ("lock", "Blocca lo schermo")]
CH("kwin.corner.tl", "In alto a sinistra", "overview", ANGOLO)
CH("kwin.corner.tr", "In alto a destra", "none", ANGOLO)
CH("kwin.corner.bl", "In basso a sinistra", "none", ANGOLO)
CH("kwin.corner.br", "In basso a destra", "desktop", ANGOLO)
group("Primo piano")
CH("kwin.focus", "Le nuove finestre possono interromperti", "low",
   [("none", "Sempre"), ("low", "Quasi sempre"), ("medium", "Solo se le hai aperte tu"), ("high", "Quasi mai")])


section("Modalità", "modes")
PROFILE_CH = [("", "Non lo cambia"), ("performance", "Prestazioni al massimo"), ("balanced", "Bilanciato"),
              ("power-saver", "Risparmio (PC silenzioso)")]
NIGHT_CH = [("", "Non la cambia"), ("true", "Accesa (luce calda)"), ("false", "Spenta")]
for _mid, _title, _d in (
        ("concentrazione", "Concentrazione", dict(dnd=True, profile="balanced")),
        ("gioco", "Gioco", dict(dnd=True, gamemode=True, inhibit=True, profile="performance")),
        ("presentazione", "Presentazione", dict(dnd=True, inhibit=True, bright=100)),
        ("relax", "Relax", dict(profile="power-saver", night="true", bright=50))):
    group(_title)
    B("mode.%s.dnd" % _mid, "Niente notifiche", _d.get("dnd", False))
    B("mode.%s.inhibit" % _mid, "Schermo sempre acceso", _d.get("inhibit", False))
    B("mode.%s.gamemode" % _mid, "GameMode (per i giochi)", _d.get("gamemode", False))
    CH("mode.%s.profile" % _mid, "Profilo energetico", _d.get("profile", ""), PROFILE_CH)
    CH("mode.%s.night" % _mid, "Luce notturna", _d.get("night", ""), NIGHT_CH)
    N("mode.%s.bright" % _mid, "Luminosità (0 = non la cambia)", _d.get("bright", 0), 0, 100, 5, "%")


section("Widget del desktop", "widgets")
group("Quali widget sul desktop")
_WID = [("weather", "Meteo"), ("music", "Musica"), ("system", "Sistema"), ("calendar", "Calendario"),
        ("clock", "Orologio grande"), ("screentime", "Tempo d'uso"), ("battery", "Batterie dei dispositivi"),
        ("photos", "Foto"), ("focus", "Concentrazione"), ("games", "Giochi recenti"), ("notes", "Note veloci"),
        ("reminders", "Promemoria"), ("net", "Rete (velocità in tempo reale)"), ("countdown", "Conto alla rovescia")]
_WID_ON = {"weather", "music", "system", "calendar", "clock", "screentime", "battery", "photos"}
for _k, _n in _WID:
    B("wid.show." + _k, _n, _k in _WID_ON)
group("Stile dei widget")
_STILI = [("vetro", "Vetro scuro"), ("fumo", "Vetro chiaro"), ("colore", "Colorato con l'accento"),
          ("pieno", "Pieno, senza trasparenza"), ("nudo", "Senza sfondo")]
CH("wid.stile", "Stile", "vetro", _STILI)
N("wid.trasparenza", "Trasparenza", 13, 0, 80, 1, "%")
N("wid.angoli", "Angoli", 26, 0, 48, 1, "px")
B("wid.ombra", "Ombra", True)
group("Un widget diverso dagli altri (anche dal clic destro › Personalizza)")
for _k, _n in _WID:
    if _k != "clock":                # l'orologio ha la sua pagina («Orologio della scrivania»)
        CH("wid.%s.stile" % _k, _n, "tutti", [("tutti", "Come gli altri")] + _STILI)
group("Disposizione")
B("wid.grid", "Griglia magnetica in modalità modifica", True)

def _app_musicali():
    """App per musica e video installate (per il widget Musica)."""
    import json, subprocess
    try:
        r = subprocess.run(["python3", os.path.expanduser("~/.local/share/mochaglass-widgets/code/musica_app.py"), "elenco"],
                           capture_output=True, text=True, timeout=10)
        apps = json.loads(r.stdout or "[]")
    except Exception:
        apps = []
    return [("auto", "Automatica (la prima che trova)"), ("", "Nessuna (solo controllo)")] + [(a["id"], a["name"]) for a in apps]


_MUSICA = _app_musicali()
group("Musica")
CH("wid.music.app", "App musicale (▶ la avvia in sottofondo)", "auto", _MUSICA)

group("Meteo")
CH("wid.locMode", "Posizione", "city", [("city", "Città scelta"), ("auto", "Automatica (dove si trova il PC)")])
_add("wid.city", "Città (vuoto = quella del fuso orario)", "place", "")
CH("wid.units", "Temperatura", "celsius", [("celsius", "Gradi Celsius (°C)"), ("fahrenheit", "Gradi Fahrenheit (°F)")])


def _cartelle_foto():
    """Immagini e le sue sottocartelle (per il widget Foto)."""
    base = os.path.expanduser("~/Immagini")
    out = [("", "Immagini (tutte le foto)")]
    try:
        for d in sorted(os.listdir(base)):
            if not d.startswith(".") and os.path.isdir(os.path.join(base, d)) and d.lower() not in ("schermate", "sfondi", "screenshots"):
                out.append((os.path.join(base, d), "Immagini › " + d))
    except OSError:
        pass
    return out


# ogni widget: un interruttore per i suggerimenti intelligenti e le sue due o tre regolazioni
group("Calendario")
B("wid.calendar.consigli", "Suggerimenti: impegno in arrivo, programma di domani", True)
CH("wid.calendar.avviso", "Avvisa prima di un impegno", 15, [(0, "Mai"), (5, "5 minuti prima"), (10, "10 minuti prima"),
   (15, "15 minuti prima"), (30, "Mezz'ora prima"), (60, "Un'ora prima")])
group("Sistema")
B("wid.system.consigli", "Suggerimenti: memoria piena, disco pieno, processore caldo", True)
N("wid.system.soglia", "Avvisa quando la memoria supera", 85, 60, 98, 1, "%")
N("wid.system.temperatura", "Avvisa quando il processore supera", 88, 70, 100, 1, "°C")
group("Tempo d'uso")
B("wid.screentime.consigli", "Suggerimenti: pause e confronto con ieri", True)
CH("wid.screentime.pausa", "Ricorda una pausa dopo", 90, [(0, "Mai"), (45, "45 minuti di fila"), (60, "Un'ora di fila"),
   (90, "Un'ora e mezza di fila"), (120, "Due ore di fila")])
N("wid.screentime.obiettivo", "Limite di ore al giorno (0 = nessuno)", 0, 0, 16, 1, "h")
group("Batterie")
B("wid.battery.consigli", "Suggerimenti: dispositivo da mettere in carica", True)
N("wid.battery.soglia", "Avvisa sotto il", 20, 5, 50, 1, "%")
group("Foto")
B("wid.photos.consigli", "Ricordi: foto di questo giorno negli anni passati", True)
CH("wid.photos.cartella", "Foto da mostrare", "", _cartelle_foto())
N("wid.photos.intervallo", "Cambia foto ogni", 20, 5, 300, 5, "s")
group("Concentrazione")
B("wid.focus.consigli", "Suggerimenti: proponi una sessione quando la giornata è libera", True)
CH("wid.focus.minuti", "Durata della sessione", 25, [(15, "15 minuti"), (25, "25 minuti"), (45, "45 minuti"),
   (60, "Un'ora"), (90, "Un'ora e mezza")])
group("Giochi recenti")
B("wid.games.consigli", "Suggerimenti: proponi di riprendere un gioco lasciato", True)
group("Note veloci")
B("wid.notes.consigli", "Suggerimenti: una nota con una data diventa un promemoria", True)
group("Promemoria")
B("wid.reminders.consigli", "Suggerimenti: sposta a domani quelli in ritardo", True)
group("Musica")
B("wid.music.consigli", "Suggerimenti: volume troppo alto, colore che segue la copertina", True)
group("Rete")
B("wid.net.consigli", "Suggerimenti: senza connessione, Wi-Fi debole", True)
group("Conto alla rovescia")
B("wid.countdown.consigli", "Suggerimenti: il giorno prima e il giorno stesso di una tua data", True)
B("wid.countdown.feste", "Conta anche le feste (Natale, Pasqua, Ferragosto…)", True)


section("Isola", "isola")
group("Schede dell'isola aperta (clic sull'isola)")
B("isola.schede.calendario", "Calendario e impegni", True)
B("isola.schede.meteo", "Meteo (ore e prossimi giorni)", True)
B("isola.schede.media", "Media (musica e video in riproduzione)", True)
B("isola.schede.scorciatoie", "Scorciatoie (copia, incolla, appunti, converti, testo dallo schermo…)", True)
B("isola.schede.comandi", "Comandi rapidi (non disturbare, luminosità, volume, timer… e scrivi un comando)", True)
group("Cosa mostrare")
B("isola.show.notifiche", "Notifiche", True)
B("isola.show.musica", "Musica in riproduzione", True)
B("isola.show.musicaPausa", "Musica in pausa (aprendo l'isola)", True)
B("isola.show.timer", "Timer", True)
B("isola.show.download", "Download", True)
B("isola.show.privacy", "Microfono, webcam e condivisione schermo", True)
B("isola.show.volume", "Volume", True)
B("isola.show.appunti", "Testo copiato (azioni rapide)", True)
B("isola.show.spegnimento", "Spegnimento programmato", True)
group("A riposo")
CH("isola.idle.stile", "Cosa mostra", "oragiorno", [("oragiorno", "Ora e giorno (21:00 · mer 16)"),
   ("oradata", "Ora e data (21:00 · 16 dic)"), ("ora", "Solo l'ora"), ("punto", "Solo un puntino")])
B("isola.idle.secondi", "Secondi", False)
B("isola.idle.meteo", "Meteo (icona e temperatura)", False)
B("isola.idle.impegno", "Prossimo impegno di oggi", False)
B("isola.idle.modalita", "Modalità attiva (Gioco, Concentrazione…)", False)
group("Aspetto dell'isola")
N("isola.look.opacita", "Opacità", 0.97, 0.5, 1.0, 0.01)
CH("isola.look.bordo", "Bordo", "accento", [("accento", "Colore d'accento"), ("chiaro", "Chiaro"), ("nessuno", "Nessuno")])
B("isola.look.apriPassando", "Si apre passandoci sopra col mouse", True)


section("Icone", "icone")
group("Icone delle app")
CH("icone.adatta", "Quali icone adattare", "mancanti", [("mancanti", "Solo quelle senza un'icona fatta apposta (prendono il loro colore come tessera)"),
   ("tutte", "Tutte le app, nella stessa forma")])
# le stesse di mochaglass-accent/forme.py (più «originale»)
CH("icone.forma", "Forma della tessera", "squircle", [("squircle", "Morbida"), ("quadrato", "Quadrato"),
   ("cerchio", "Cerchio"), ("biscotto", "Biscotto"), ("quadrifoglio", "Quadrifoglio"), ("esagono", "Esagono"), ("foglia", "Foglia"),
   ("goccia", "Goccia"), ("arco", "Arco"), ("gemma", "Gemma"), ("originale", "Originale (le icone da adattare usano la forma morbida)")])
N("icone.raggio", "Arrotondamento (solo «Quadrato»)", 24, 0, 50, 1, "%")


section("Orologio della scrivania", "clock")
group("Modello")        # gli stessi id di mochaglass-widgets/org.cristiano.mgclock/contents/ui/modelli.js
CH("clock.tipo", "Tipo", "digitale", [("digitale", "Digitale"), ("analogico", "Analogico")])
CH("clock.digitale", "Modello digitale", "classico", [("classico", "Classico"), ("torre", "Torre"), ("schede", "Schede"),
   ("capsule", "Capsule"), ("riga", "Riga"), ("parole", "Parole")])
CH("clock.analogico", "Modello analogico", "vetro", [("vetro", "Vetro"), ("numeri", "Numeri"), ("anello", "Anello"),
   ("petalo", "Petalo"), ("punti", "Punti"), ("quadrato", "Quadrato")])
B("clock.anima", "Anima il cambio dell'ora", True)
group("Ora")
F("clock.font", "Carattere", "Inter Display")
CH("clock.weight", "Spessore", 700, WEIGHTS)
N("clock.size", "Dimensione (rispetto al widget)", 1.0, 0.4, 1.6, 0.05, "×")
N("clock.spacing", "Spaziatura lettere", -2.7, -10, 10, 0.1, "%")
CH("clock.format", "Formato", "24", [("24", "24 ore"), ("12", "12 ore"), ("12ap", "12 ore con AM/PM")])
B("clock.seconds", "Secondi", False)
B("clock.stacked", "Ore e minuti uno sopra l'altro", False)
CH("clock.colorMode", "Colore delle ore", "white", [("white", "Bianco"), ("accent", "Accento"), ("custom", "Scelto")])
C("clock.color", "Colore scelto", "#ffffff")
CH("clock.minutesMode", "Colore dei minuti", "same", [("same", "Come le ore"), ("accent", "Accento"), ("custom", "Scelto")])
C("clock.minutesColor", "Colore minuti scelto", "#b4befe")
N("clock.opacity", "Opacità", 1.0, 0.2, 1.0, 0.05)
group("Data")
B("clock.date.visible", "Mostra la data", True)
CH("clock.date.position", "Posizione", "below", [("below", "Sotto l'ora"), ("above", "Sopra l'ora")])
CH("clock.date.format", "Formato", "dddd d MMMM", [("dddd d MMMM", "Mercoledì 16 dicembre"), ("ddd d MMM", "Mer 16 dic"),
   ("dddd d MMMM yyyy", "Mercoledì 16 dicembre 2026"), ("d/M/yyyy", "16/12/2026"), ("dddd", "Mercoledì")])
CH("clock.date.case", "Maiuscole", "capital", [("capital", "Iniziale maiuscola"), ("upper", "TUTTO MAIUSCOLO"), ("normal", "minuscolo")])
F("clock.date.font", "Carattere", "Inter")
N("clock.date.size", "Dimensione (rispetto all'ora)", 0.19, 0.08, 0.5, 0.01, "×")
CH("clock.date.colorMode", "Colore", "white", [("white", "Bianco attenuato"), ("accent", "Accento"), ("custom", "Scelto")])
C("clock.date.color", "Colore scelto", "#cdd6f4")
group("Disposizione")
CH("clock.align", "Allineamento", "left", ALIGN)
group("Effetti")
B("clock.shadow", "Ombra", True)
N("clock.shadowStrength", "Intensità ombra", 0.45, 0.0, 1.0, 0.05)
B("clock.glow", "Bagliore nel colore d'accento", False)
B("clock.pill", "Sfondo di vetro", False)


# =====================================================================================
def build():
    from essenziali import avanzata
    seen = set()
    for p in PARAMS:
        assert p["id"] not in seen, "id doppio: " + p["id"]
        seen.add(p["id"])
        p["adv"] = avanzata(p["id"])
    return PARAMS


if __name__ == "__main__":
    import json, sys
    json.dump({"params": build()}, sys.stdout, ensure_ascii=False, indent=1)
