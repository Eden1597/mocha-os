"""Mocha Studio: applica i valori alle destinazioni."""
from targets import lockscreen, plasmoids, panels, dock, accent, palette, theme, kwin, wall, modes, widgets, isola, clock, icone
import os
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

APPLY = {
    "lock": lockscreen.apply, "qt": plasmoids.apply_qt, "menu": plasmoids.apply_menu,
    "spot": plasmoids.apply_spot, "panels": panels.apply, "dock": dock.apply,
    "accent": accent.apply, "palette": palette.apply, "theme": theme.apply, "kwin": kwin.apply,
    "wall": wall.apply, "modes": modes.apply, "widgets": widgets.apply,
    "isola": isola.apply, "clock": clock.apply, "icone": icone.apply,
}
LABELS = {"lock": trad("Schermata di blocco"), "qt": trad("Impostazioni rapide"), "menu": trad("Menu"), "spot": "Hover",
          "panels": trad("Pannelli"), "dock": "Dock", "accent": trad("Accento"), "palette": trad("Palette"),
          "theme": trad("Tema Plasma"), "kwin": trad("Finestre ed effetti"), "wall": trad("Sfondi"),
          "modes": trad("Modalità"), "widgets": trad("Widget del desktop"),
          "isola": trad("Isola"), "clock": trad("Orologio della scrivania"), "icone": trad("Icone")}
ORDER = ["palette", "accent", "theme", "kwin", "panels", "dock", "qt", "menu", "spot", "lock", "wall", "modes", "widgets", "isola", "clock", "icone"]


def fallito(esito):
    """Vero se l'esito di una destinazione è un errore («errore: …», nella lingua dell'utente)."""
    return esito.lower().startswith(("errore", trad("errore: ").split(":")[0].strip().lower()))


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
            res[t] = trad("errore: %s") % e
    return res
