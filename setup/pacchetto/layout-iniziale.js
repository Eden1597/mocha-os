// Mocha OS: scrivania del primo avvio (e di «Ripristina › Torna all'inizio»).
// Barra a isola in alto (menu e Hover a sinistra, controlli a destra), dock in basso, sfondo «Notte di luna»
// e tre widget: orologio, meteo, musica. Generato da predefiniti.py: @SEGNAPOSTI@ sostituiti lì.
var CASA = userDataPath();
var SFONDO = "file://" + CASA + "/.local/share/mochaglass-sfondi/@SFONDO@";
// una riga sola: la rilegge anche mochaos-aggiorna, che al primo accesso rimette ciò che Plasma ha perso per strada
var IMPOSTAZIONI = @IMPOSTAZIONI@;

function scrivi(w, gruppo, valori) {
    w.currentConfigGroup = gruppo;
    for (var k in valori) w.writeConfig(k, valori[k]);
}
function metti_in(p, id, lato) {
    var w = p.addWidget(id);
    if (w) scrivi(w, ["General"], IMPOSTAZIONI[id + (lato || "")] || {});
    return w;
}
function pannello(dove, lato, alto, nascondi) {
    var p = new Panel;
    p.location = dove; p.alignment = lato; p.height = alto;
    p.lengthMode = "fit"; p.floating = true; p.opacity = "translucent"; p.hiding = nascondi;
    return p;
}

// ---- barra, a sinistra
var s = pannello("top", "left", 46, "none");
metti_in(s, "luisbocanegra.panel.colorizer", "@top");
var hover = metti_in(s, "org.cristiano.mochahover");
hover.globalShortcut = "Alt+Space";
var menu = metti_in(s, "org.cristiano.mochamenu");
menu.globalShortcut = "Alt+F1";
var tasti = s.addWidget("org.cristiano.mgkeys");
tasti.globalShortcut = "Meta+/";

// ---- barra, a destra
var d = pannello("top", "right", 46, "none");
metti_in(d, "org.kde.plasma.systemtray");
metti_in(d, "luisbocanegra.panel.colorizer", "@top");
metti_in(d, "org.cristiano.quicktoggles");
d.addWidget("org.cristiano.mochaupdates");

// ---- dock
// misure della presentazione (schermo largo 1920 o più): sui più piccoli dock e icone si riducono insieme
var scala = Math.min(1, screenGeometry(0).width / 1920), stileDock = IMPOSTAZIONI["io.github.daydve.fancytasksng"];
stileDock.iconSizePx = Math.round(84 * scala);
var k = pannello("bottom", "center", Math.round(112 * scala), "dodgewindows");
metti_in(k, "luisbocanegra.panel.colorizer", "@bottom");
metti_in(k, "io.github.daydve.fancytasksng");

// ---- scrivania: stesso sfondo su ogni monitor, widget solo sul principale
var tutte = desktopsForActivity(currentActivity());
for (var i = 0; i < tutte.length; i++) {
    var sc = tutte[i];
    sc.wallpaperPlugin = "org.cristiano.mochavivo";
    scrivi(sc, ["Wallpaper", "org.kde.image", "General"], { Image: SFONDO, FillMode: 2 });
    scrivi(sc, ["Wallpaper", "org.cristiano.mochavivo", "General"], { Image: SFONDO });
    if (sc.screen !== 0) continue;
    var g = screenGeometry(sc.screen), C = 64;                     // la griglia della scrivania è di 64 px
    var cella = function (v) { return Math.round(v / C) * C; };
    var posti = [];
    var metti = function (id, x, y, w, h) {
        var a = sc.addWidget(id, x, y, w, h);
        if (a) posti.push("Applet-" + a.id + ":" + x + "," + y + "," + w + "," + h + ",0;");
    };
    var largo = g.width >= 1600;
    metti("org.cristiano.mgclock", cella((g.width - 640) / 2), cella(g.height * (largo ? 0.30 : 0.42)), 640, 384);
    metti("org.cristiano.mgweather", C, C, 384, largo ? 256 : 192);
    metti("org.cristiano.mgmusic", Math.max(C, cella(g.width - 384 - C - C / 2)), C, 384, 192);
    sc.currentConfigGroup = [];
    sc.writeConfig("ItemGeometries-" + g.width + "x" + g.height, posti.join(""));
    sc.writeConfig("ItemGeometriesHorizontal", posti.join(""));
}
