"use strict";
// Manda a mochaglass-auto l'app in primo piano: l'id .desktop se c'e', altrimenti la classe.
function report(w) {
    let app = "";
    if (w && w.normalWindow && !w.specialWindow) {
        app = w.desktopFileName || w.resourceClass || "";
    }
    callDBus("org.cristiano.MochaAuto", "/org/cristiano/MochaAuto", "org.cristiano.MochaAuto", "Active", app);
}
workspace.windowActivated.connect(report);
report(workspace.activeWindow);
