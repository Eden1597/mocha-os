"""Mocha Studio: applica i valori alle destinazioni."""
from targets import lockscreen, plasmoids, panels, dock, accent, palette, theme, kwin, wall, modes, widgets, isola, clock, icone

APPLY = {
    "lock": lockscreen.apply, "qt": plasmoids.apply_qt, "menu": plasmoids.apply_menu,
    "spot": plasmoids.apply_spot, "panels": panels.apply, "dock": dock.apply,
    "accent": accent.apply, "palette": palette.apply, "theme": theme.apply, "kwin": kwin.apply,
    "wall": wall.apply, "modes": modes.apply, "widgets": widgets.apply,
    "isola": isola.apply, "clock": clock.apply, "icone": icone.apply,
}
LABELS = {"lock": "Schermata di blocco", "qt": "Impostazioni rapide", "menu": "Menu", "spot": "Hover",
          "panels": "Pannelli", "dock": "Dock", "accent": "Accento", "palette": "Palette",
          "theme": "Tema Plasma", "kwin": "Finestre ed effetti", "wall": "Sfondi",
          "modes": "Modalità", "widgets": "Widget del desktop",
          "isola": "Isola", "clock": "Orologio della scrivania", "icone": "Icone"}
ORDER = ["palette", "accent", "theme", "kwin", "panels", "dock", "qt", "menu", "spot", "lock", "wall", "modes", "widgets", "isola", "clock", "icone"]


def targets_for(schema, ids):
    return {schema.params[i]["target"] for i in ids if i in schema.params}


def apply(values, targets=None):
    """Applica le destinazioni indicate (tutte se None). Restituisce {destinazione: esito}."""
    res = {}
    for t in ORDER:
        if targets is not None and t not in targets:
            continue
        try:
            res[t] = APPLY[t](values)
        except Exception as e:  # una destinazione rotta non ferma le altre
            res[t] = "errore: %s" % e
    return res
